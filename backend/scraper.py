#!/usr/bin/env python3

import logging
import time
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    WebDriverException, TimeoutException, NoSuchElementException,
    ElementNotInteractableException, StaleElementReferenceException
)
from webdriver_manager.chrome import ChromeDriverManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ActuaryListScraper:
    
    def __init__(self, headless: bool = True, timeout: int = 15):
        self.base_url = "https://www.actuarylist.com"
        self.jobs_url = f"{self.base_url}/jobs"
        self.headless = headless
        self.timeout = timeout
        self.driver = None
        
    def _setup_driver(self) -> None:
        try:
            options = Options()
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--window-size=1920,1080')
            
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
            
            options.add_argument('--disable-web-security')
            options.add_argument('--allow-running-insecure-content')
            
            if self.headless:
                options.add_argument('--headless')
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
            
            self.driver.implicitly_wait(5)
            self.driver.set_page_load_timeout(30)
            
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            logger.info("Chrome WebDriver initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to setup Chrome WebDriver: {str(e)}")
            raise WebDriverException(f"Driver setup failed: {str(e)}")

    def _clean_text(self, text: str) -> str:
        if not text:
            return ""
        
        text = re.sub(r'\s+', ' ', text.strip())
        text = re.sub(r'[^\w\s\-.,()&@#$%^*+=<>?/\\|"\':;!]', '', text)
        
        return text.strip()

    def _parse_date(self, date_text: str) -> Optional[datetime]:
        if not date_text:
            return None
        
        date_text = self._clean_text(date_text).lower()
        current_date = datetime.now()
        
        try:
            relative_patterns = [
                (r'(\d+)\s*days?\s*ago', lambda m: current_date - timedelta(days=int(m.group(1)))),
                (r'(\d+)\s*weeks?\s*ago', lambda m: current_date - timedelta(weeks=int(m.group(1)))),
                (r'(\d+)\s*months?\s*ago', lambda m: current_date - timedelta(days=int(m.group(1)) * 30)),
                (r'yesterday', lambda m: current_date - timedelta(days=1)),
                (r'today', lambda m: current_date),
                (r'(\d+)\s*hours?\s*ago', lambda m: current_date - timedelta(hours=int(m.group(1)))),
                (r'(\d+)\s*minutes?\s*ago', lambda m: current_date - timedelta(minutes=int(m.group(1)))),
                (r'just\s*now', lambda m: current_date),
                (r'a\s*day\s*ago', lambda m: current_date - timedelta(days=1)),
                (r'a\s*week\s*ago', lambda m: current_date - timedelta(weeks=1)),
                (r'a\s*month\s*ago', lambda m: current_date - timedelta(days=30)),
            ]
            
            for pattern, date_func in relative_patterns:
                match = re.search(pattern, date_text)
                if match:
                    return date_func(match)
            
            absolute_formats = [
                '%Y-%m-%d',
                '%m/%d/%Y',
                '%d/%m/%Y',
                '%B %d, %Y',
                '%b %d, %Y',
                '%Y-%m-%d %H:%M:%S',
                '%m/%d/%Y %H:%M',
                '%d %B %Y',
                '%d %b %Y'
            ]
            
            for fmt in absolute_formats:
                try:
                    return datetime.strptime(date_text, fmt)
                except ValueError:
                    continue
                    
        except Exception as e:
            logger.debug(f"Date parsing error for '{date_text}': {str(e)}")
        
        return current_date
        
    def _extract_job_details(self, job_element) -> Optional[Dict[str, any]]:
        try:
            job_data = {
                'title': None,
                'company': None,
                'location': None,
                'description': None,
                'link': None,
                'date_posted': None
            }
            
            title_selectors = [
                '.job-title',
                'h2 a',
                'h3 a',
                '.title a',
                'a[href*="/job/"]',
                '.job-link'
            ]
            
            for selector in title_selectors:
                try:
                    title_elem = job_element.find_element(By.CSS_SELECTOR, selector)
                    job_data['title'] = self._clean_text(title_elem.text)
                    try:
                        job_data['link'] = title_elem.get_attribute('href')
                        if job_data['link'] and not job_data['link'].startswith('http'):
                            job_data['link'] = urljoin(self.base_url, job_data['link'])
                    except:
                        pass
                    break
                except:
                    continue
            
            company_selectors = [
                '.company',
                '.job-company',
                '.employer',
                '.company-name',
                '.org',
                'a[href*="/company/"]'
            ]
            
            for selector in company_selectors:
                try:
                    company_elem = job_element.find_element(By.CSS_SELECTOR, selector)
                    job_data['company'] = self._clean_text(company_elem.text)
                    if job_data['company']:
                        break
                except:
                    continue
            
            if not job_data['company']:
                try:
                    all_text = self._clean_text(job_element.text)
                    company_patterns = [
                        r'at\s+([A-Za-z0-9\s&,.-]+?)(?:\s+in\s+|\s+$|\s+\|)',
                        r'Company:\s*([A-Za-z0-9\s&,.-]+?)(?:\s+|$)',
                        r'Employer:\s*([A-Za-z0-9\s&,.-]+?)(?:\s+|$)'
                    ]
                    
                    for pattern in company_patterns:
                        match = re.search(pattern, all_text, re.IGNORECASE)
                        if match:
                            job_data['company'] = self._clean_text(match.group(1))
                            break
                except:
                    pass
            
            location_selectors = [
                '.location',
                '.job-location',
                '.city',
                '.address',
                '.geo'
            ]
            
            for selector in location_selectors:
                try:
                    location_elem = job_element.find_element(By.CSS_SELECTOR, selector)
                    location_text = self._clean_text(location_elem.text)
                    if location_text and location_text.lower() not in ['remote', 'n/a', 'tbd']:
                        job_data['location'] = location_text
                        break
                except:
                    continue
            
            desc_selectors = [
                '.description',
                '.job-description',
                '.summary',
                '.job-summary',
                '.excerpt',
                'p'
            ]
            
            description_parts = []
            for selector in desc_selectors:
                try:
                    desc_elems = job_element.find_elements(By.CSS_SELECTOR, selector)
                    for elem in desc_elems:
                        text = self._clean_text(elem.text)
                        if text and len(text) > 20:
                            description_parts.append(text)
                except:
                    continue
            
            if description_parts:
                job_data['description'] = ' '.join(description_parts[:3])
            else:
                if job_data['title'] and job_data['company']:
                    job_data['description'] = f"{job_data['title']} position at {job_data['company']}"
            
            date_selectors = [
                '.date',
                '.posted-date',
                '.job-date',
                '.created',
                '.updated',
                'time'
            ]
            
            for selector in date_selectors:
                try:
                    date_elem = job_element.find_element(By.CSS_SELECTOR, selector)
                    date_text = self._clean_text(date_elem.text)
                    if not date_text:
                        date_text = date_elem.get_attribute('datetime') or date_elem.get_attribute('title')
                    
                    if date_text:
                        parsed_date = self._parse_date(date_text)
                        if parsed_date:
                            job_data['date_posted'] = parsed_date
                            break
                except:
                    continue
            
            if not job_data['title'] or not job_data['company']:
                logger.debug(f"Skipping job with missing required fields: title='{job_data['title']}', company='{job_data['company']}'")
                return None
            
            if not job_data['description']:
                job_data['description'] = f"Job opportunity at {job_data['company']}"
            
            if not job_data['date_posted']:
                job_data['date_posted'] = datetime.now()
            
            logger.debug(f"Extracted job: {job_data['title']} at {job_data['company']}")
            return job_data
            
        except Exception as e:
            logger.error(f"Error extracting job details: {str(e)}")
            return None

    def _scrape_page(self, page_url: str, page_num: int = 1) -> List[Dict[str, any]]:
        jobs = []
        
        try:
            logger.info(f"Scraping page {page_num}: {page_url}")
            
            self.driver.get(page_url)
            
            time.sleep(2)
            
            time.sleep(1)
            
            job_selectors = [
                '.job-listing',
                '.job-item',
                '.job',
                '.posting',
                'article',
                '.result',
                '[class*="job"]'
            ]
            
            job_elements = []
            for selector in job_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        job_elements = elements
                        logger.info(f"Found {len(job_elements)} job elements using selector: {selector}")
                        break
                except:
                    continue
            
            if not job_elements:
                try:
                    job_keywords = ['job', 'position', 'career', 'opportunity', 'opening']
                    all_elements = self.driver.find_elements(By.XPATH, "//*[contains(@class, 'job') or contains(@class, 'position') or contains(@class, 'career')]")
                    if all_elements:
                        job_elements = all_elements[:20]
                        logger.info(f"Fallback: Found {len(job_elements)} potential job elements")
                except:
                    logger.warning(f"No job elements found on page {page_num}")
                    return jobs
            
            for i, job_element in enumerate(job_elements):
                try:
                    job_data = self._extract_job_details(job_element)
                    if job_data:
                        jobs.append(job_data)
                        logger.debug(f"Successfully extracted job {i+1}: {job_data['title']}")
                    else:
                        logger.debug(f"Failed to extract job data from element {i+1}")
                        
                except Exception as e:
                    logger.warning(f"Error processing job element {i+1}: {str(e)}")
                    continue
            
            logger.info(f"Page {page_num}: Successfully extracted {len(jobs)} jobs")
            
        except Exception as e:
            logger.error(f"Error scraping page {page_num}: {str(e)}")
        
        return jobs

    def scrape(self, max_pages: int = 3) -> List[Dict[str, any]]:
        all_jobs = []
        
        try:
            self._setup_driver()
            logger.info(f"Starting scrape of ActuaryList.com (max {max_pages} pages)")
            
            for page in range(1, max_pages + 1):
                try:
                    if page == 1:
                        page_url = self.jobs_url
                    else:
                        page_url = f"{self.jobs_url}?page={page}"
                    
                    page_jobs = self._scrape_page(page_url, page)
                    all_jobs.extend(page_jobs)
                    
                    if not page_jobs:
                        logger.info(f"No jobs found on page {page}, stopping pagination")
                        break
                    
                    if page < max_pages:
                        time.sleep(2)
                        
                except Exception as e:
                    logger.error(f"Error scraping page {page}: {str(e)}")
                    continue
            
            logger.info(f"Scraping completed: {len(all_jobs)} total jobs found")
            
        except Exception as e:
            logger.error(f"Critical scraping error: {str(e)}")
        
        finally:
            if self.driver:
                try:
                    self.driver.quit()
                    logger.info("WebDriver closed successfully")
                except:
                    pass
        
        return all_jobs


def scrape_jobs(max_pages: int = 3, headless: bool = True) -> List[Dict[str, any]]:
    scraper = ActuaryListScraper(headless=headless)
    return scraper.scrape(max_pages=max_pages)


if __name__ == "__main__":
    jobs = scrape_jobs(max_pages=2, headless=False)
    print(f"Scraped {len(jobs)} jobs")
    
    for i, job in enumerate(jobs[:3], 1):
        print(f"\nJob {i}:")
        print(f"Title: {job['title']}")
        print(f"Company: {job['company']}")
        print(f"Location: {job.get('location', 'N/A')}")
        print(f"Description: {job['description'][:100]}...")