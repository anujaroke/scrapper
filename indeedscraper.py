from bs4 import BeautifulSoup
import pandas as pd
import random
import re
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By


class IndeedScraper:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "http://api.scraperapi.com?api_key={api_key}&url=https://in.indeed.com/jobs?q={query}&l={location}&start={page}"
        self.results = []

        options = webdriver.ChromeOptions()
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument('--headless')

        chrome_driver_path = r"C:\\Users\\anuja\\.cache\\selenium\\chromedriver\\win64\\132.0.6834.159\\chromedriver.exe"
        self.driver = webdriver.Chrome(service=Service(chrome_driver_path), options=options)
        self.wait = WebDriverWait(self.driver, 10)

    def fetch_page(self, query, location, page):
        url = self.base_url.format(api_key=self.api_key, query=query, location=location, page=page * 10)

        retries = 3
        for attempt in range(retries):
            try:
                print(f"Fetching page {page} (Attempt {attempt + 1}) via ScraperAPI...")
                self.driver.get(url)

                self.wait.until(EC.presence_of_element_located((By.CLASS_NAME, "job_seen_beacon")))

                time.sleep(random.uniform(2, 5))
                return self.driver.page_source
            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {e}")
                time.sleep(5)

        print(f"Failed to fetch page {page} after {retries} retries.")
        return None

    def extract_job_details(self, soup):
        jobs = []
        job_cards = soup.find_all("div", class_="job_seen_beacon")

        for job in job_cards:
            try:
                title_tag = job.find("h2", class_="jobTitle")
                title = title_tag.text.strip() if title_tag else "No title"

                company_tag = job.find("span", {"data-testid": "company-name"})
                company = company_tag.text.strip() if company_tag else "No company"

                location_tag = job.find("div", {"data-testid": "text-location"})
                location = location_tag.text.strip() if location_tag else "No location"

                # Fetch salary based on the correct class structure
                salary_tag = job.find("div", {"data-testid": "attribute_snippet_testid"})
                salary = salary_tag.text.strip() if salary_tag else "Not specified"

                # Extracting job link
                link_tag = job.find("a", class_="jcs-JobTitle")
                link = "https://in.indeed.com" + link_tag["href"] if link_tag and link_tag.get(
                    "href") else "URL not available"

                # Extracting date posted correctly
                date_tag = job.find("span", {"data-testid": "myJobsStateDate"})
                date_posted = date_tag.text.strip() if date_tag else "Not specified"

                jobs.append({
                    "Title": title,
                    "Company": company,
                    "Location": location,
                    "Salary": salary,
                    "Date Posted": date_posted,
                    "Link": link,
                })
            except Exception as e:
                print(f"Error extracting job details: {e}")
        return jobs

    def scrape(self, query, location, pages=1):
        for page in range(pages):
            html = self.fetch_page(query, location, page)
            if not html:
                continue

            soup = BeautifulSoup(html, "html.parser")
            jobs = self.extract_job_details(soup)
            self.results.extend(jobs)

    def sort_by_date_posted(self, order="ascending"):
        def convert_relative_date(date_str):
            if "just posted" in date_str.lower():
                return datetime.now()
            match = re.search(r"(\d+) day", date_str)
            if match:
                days_ago = int(match.group(1))
                return datetime.now() - pd.Timedelta(days=days_ago)
            return datetime.now()

        self.results = sorted(
            self.results,
            key=lambda x: convert_relative_date(x["Date Posted"]),
            reverse=(order == "descending")
        )

    def save_results(self):
        df = pd.DataFrame(self.results)
        filename = "indeed_scraper.csv"

        df.to_csv(filename, index=False)
        print("Sorted results saved to indeed_scraper.csv")

    def close(self):
        self.driver.quit()


if __name__ == "__main__":
    api_key = "3f86f9c0d59d2a6fff616b2f18058da7"  # Replace with your ScraperAPI key
    scraper = IndeedScraper(api_key)
    try:
        search_query = input("Enter job title: ").replace(" ", "+")
        job_location = input("Enter location: ").replace(" ", "+")
        pages = int(input("Enter number of pages: "))

        scraper.scrape(search_query, job_location, pages)

        order = input("Sort order (ascending/descending): ").lower()
        scraper.sort_by_date_posted(order)
        scraper.save_results()
    finally:
        scraper.close()
