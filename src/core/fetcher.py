import requests
from bs4 import BeautifulSoup
import logging
import time
from urllib.parse import urljoin
import re
from typing import Dict, Any, List, Optional

class GenericFetcher:
    """Generic fetcher that works with any site using configuration."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger('doj_scraper')
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
    
    def get_case_links(self, max_cases: Optional[int] = None) -> List[Dict[str, Any]]:
        """Extract case links from the main page using configuration."""
        try:
            self.logger.info(f"Fetching case links from: {self.config['site']['source_url']}")
            
            # Fetch main page
            response = self.session.get(self.config['site']['source_url'], timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract case links using configuration selector
            case_links = self.extract_case_links(soup)
            
            # Limit if specified
            if max_cases:
                case_links = case_links[:max_cases]
            
            self.logger.info(f"Found {len(case_links)} case links")
            return case_links
            
        except Exception as e:
            self.logger.error(f"Error fetching case links: {e}")
            return []
    
    def extract_case_links(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract case links using configuration selectors."""
        case_links = []
        selector = self.config['selectors']['case_links']
        
        try:
            # Handle multiple selectors
            selectors = [s.strip() for s in selector.split(',')]
            
            for sel in selectors:
                links = soup.select(sel)
                for link in links:
                    href = link.get('href', '')
                    text = link.get_text(strip=True)
                    
                    if href and text:
                        full_url = urljoin(self.config['site']['source_url'], href)
                        
                        # Extract additional information
                        case_info = {
                            'url': full_url,
                            'title': text,
                            'docket': self.extract_docket_from_text(text),
                            'date': self.extract_date_from_text(text)
                        }
                        
                        case_links.append(case_info)
                        self.logger.debug(f"Found case link: {text} -> {full_url}")
            
            # Remove duplicates based on URL
            seen_urls = set()
            unique_links = []
            for link in case_links:
                if link['url'] not in seen_urls:
                    seen_urls.add(link['url'])
                    unique_links.append(link)
            
            return unique_links
            
        except Exception as e:
            self.logger.error(f"Error extracting case links: {e}")
            return []
    
    def extract_docket_from_text(self, text: str) -> str:
        """Extract docket number from text."""
        docket_patterns = [
            r'Docket No\. ([^,\s]+)',
            r'Docket ([^,\s]+)',
            r'Case No\. ([^,\s]+)',
            r'(\d{1,2}:\d{2}-cr-\d{5})',
            r'(\d{4}-cr-\d{3,5})'
        ]
        
        for pattern in docket_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        
        return "N/A"
    
    def extract_date_from_text(self, text: str) -> str:
        """Extract date from text."""
        date_patterns = [
            r'(\d{4})',  # Year
            r'(\w+ \d{1,2}, \d{4})',
            r'(\d{1,2}/\d{1,2}/\d{4})'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        
        return ""
    
    def fetch_case_page(self, url: str) -> Optional[str]:
        """Fetch individual case page content."""
        try:
            self.logger.debug(f"Fetching case page: {url}")
            
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            # Add delay to be respectful
            time.sleep(1)
            
            return response.text
            
        except Exception as e:
            self.logger.error(f"Error fetching case page {url}: {e}")
            return None
    
    def extract_case_data_from_text(self, text_content: str) -> List[Dict[str, Any]]:
        """Extract case data from text content (fallback method)."""
        cases = []
        
        try:
            # Look for case patterns in text
            case_patterns = [
                r'U\.S\. v\. ([^:]+): Docket No\. ([^,\s]+)',
                r'In Re ([^,]+), (\d{4})',
                r'United States v\. ([^:]+): Docket No\. ([^,\s]+)'
            ]
            
            for pattern in case_patterns:
                matches = re.findall(pattern, text_content)
                for match in matches:
                    if len(match) == 2:
                        case_name, docket = match
                        cases.append({
                            'title': f"U.S. v. {case_name.strip()}",
                            'docket': docket.strip(),
                            'url': 'N/A',
                            'date': ''
                        })
                    elif len(match) == 2 and 'In Re' in pattern:
                        case_name, year = match
                        cases.append({
                            'title': f"In Re {case_name.strip()}",
                            'docket': 'N/A',
                            'url': 'N/A',
                            'date': year.strip()
                        })
            
            self.logger.info(f"Extracted {len(cases)} cases from text")
            return cases
            
        except Exception as e:
            self.logger.error(f"Error extracting case data from text: {e}")
            return []
    
    def validate_url(self, url: str) -> bool:
        """Validate if URL is accessible."""
        try:
            response = self.session.head(url, timeout=10)
            return response.status_code == 200
        except Exception:
            return False 