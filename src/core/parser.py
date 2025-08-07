import requests
from bs4 import BeautifulSoup
import logging
import re
from datetime import datetime
from urllib.parse import urljoin
from typing import Dict, Any, List, Optional
from src.core.pdf_utils import process_pdf_document
from src.utils.metadata import CaseEnhancer

class GenericParser:
    """Generic parser that works with any site using configuration."""
    
    def __init__(self, config: Dict[str, Any], blob_storage_manager=None):
        self.config = config
        self.blob_storage_manager = blob_storage_manager
        self.logger = logging.getLogger('doj_scraper')
    
    def parse_case_page(self, url: str, html_content: str) -> Optional[Dict[str, Any]]:
        """Parse case page using configuration selectors."""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Remove unwanted navigation and footer content
            self.remove_unwanted_content(soup)
            
            # Extract basic case information using config selectors
            case_data = {
                'title': self.extract_text(soup, self.config['selectors']['title']),
                'date': self.extract_date_from_content(soup),
                'docket': self.extract_docket_from_content(soup),
                'component': self.extract_text(soup, self.config['selectors']['component']),
                'summary_html': self.extract_case_summary(soup),
                'summary_text': self.extract_case_summary_text(soup),
                'documents': self.extract_documents(soup, url),
                'related_cases': self.extract_related_cases(soup, url)
            }
            
            # Enhance case data with additional metadata
            enhanced_case = CaseEnhancer.enhance_case_data(case_data, self.config, url, case_data.get('documents', []))
            
            self.logger.info(f"Successfully parsed case: {enhanced_case['title']}")
            return enhanced_case
            
        except Exception as e:
            self.logger.error(f"Error parsing case page {url}: {e}")
            return None
    
    def remove_unwanted_content(self, soup: BeautifulSoup):
        """Remove navigation, footer, and other unwanted content."""
        exclude_selectors = self.config['selectors'].get('exclude_selectors', [])
        
        for selector in exclude_selectors:
            elements = soup.select(selector)
            for element in elements:
                element.decompose()
        
        # Also remove common unwanted elements
        unwanted_selectors = [
            'header',
            'footer', 
            '.usa-nav',
            '.menu',
            '.breadcrumb',
            '.social-share',
            '.sharing-links',
            '.mobile-utils',
            '.nested-primary-menu'
        ]
        
        for selector in unwanted_selectors:
            elements = soup.select(selector)
            for element in elements:
                element.decompose()
    
    def extract_case_summary(self, soup: BeautifulSoup) -> str:
        """Extract only the case-specific summary content."""
        summary_selectors = [
            '.field_body',
            '.case-content',
            '.node-body',
            '.case-description'
        ]
        
        for selector in summary_selectors:
            element = soup.select_one(selector)
            if element:
                # Remove any remaining navigation links
                for link in element.find_all('a'):
                    if self.is_navigation_link(link):
                        link.decompose()
                return str(element)
        
        return ""
    
    def extract_case_summary_text(self, soup: BeautifulSoup) -> str:
        """Extract clean text summary without HTML."""
        summary_html = self.extract_case_summary(soup)
        if summary_html:
            # Parse the HTML and extract clean text
            summary_soup = BeautifulSoup(summary_html, 'html.parser')
            return summary_soup.get_text(separator=' ', strip=True)
        return ""
    
    def is_navigation_link(self, link) -> bool:
        """Check if a link is navigation/footer content."""
        href = link.get('href', '')
        text = link.get_text(strip=True).lower()
        
        # Navigation patterns
        nav_patterns = [
            'about', 'contact', 'leadership', 'employment', 'history',
            'initiatives', 'publications', 'press room', 'speeches',
            'testimony', 'report crime', 'whistleblower', 'foia',
            'facebook', 'twitter', 'linkedin', 'email', 'share'
        ]
        
        # Check if link text matches navigation patterns
        for pattern in nav_patterns:
            if pattern in text:
                return True
        
        # Check if href is navigation
        nav_href_patterns = [
            '/about', '/contact', '/leadership', '/employment',
            '/facebook.com', '/twitter.com', '/linkedin.com',
            'mailto:', '#'
        ]
        
        for pattern in nav_href_patterns:
            if pattern in href:
                return True
        
        return False
    
    def extract_date_from_content(self, soup: BeautifulSoup) -> str:
        """Extract case date from content using multiple methods."""
        # Try specific date selectors first
        date_text = self.extract_text(soup, self.config['selectors']['date'])
        if date_text:
            return date_text
        
        # Look for date patterns in the case content
        case_content = self.extract_case_summary_text(soup)
        date_patterns = self.config['metadata']['case_patterns']['date_patterns']
        
        for pattern in date_patterns:
            match = re.search(pattern, case_content, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return ""
    
    def extract_docket_from_content(self, soup: BeautifulSoup) -> str:
        """Extract docket number from content using multiple methods."""
        # Try specific docket selectors first
        docket_text = self.extract_text(soup, self.config['selectors']['docket'])
        if docket_text:
            return docket_text
        
        # Look for docket patterns in the title and content
        title = self.extract_text(soup, self.config['selectors']['title'])
        case_content = self.extract_case_summary_text(soup)
        
        docket_patterns = self.config['metadata']['case_patterns']['docket_patterns']
        
        # Check title first
        for pattern in docket_patterns:
            match = re.search(pattern, title, re.IGNORECASE)
            if match:
                return match.group(1)
        
        # Check case content
        for pattern in docket_patterns:
            match = re.search(pattern, case_content, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return ""
    
    def extract_text(self, soup: BeautifulSoup, selector: str) -> str:
        """Extract text using CSS selector."""
        try:
            # Handle multiple selectors separated by commas
            selectors = [s.strip() for s in selector.split(',')]
            
            for sel in selectors:
                element = soup.select_one(sel)
                if element:
                    return element.get_text(strip=True)
            
            return ""
        except Exception as e:
            self.logger.warning(f"Error extracting text with selector '{selector}': {e}")
            return ""
    
    def extract_html(self, soup: BeautifulSoup, selector: str) -> str:
        """Extract HTML using CSS selector."""
        try:
            element = soup.select_one(selector)
            if element:
                return str(element)
            return ""
        except Exception as e:
            self.logger.warning(f"Error extracting HTML with selector '{selector}': {e}")
            return ""
    
    def extract_documents(self, soup: BeautifulSoup, case_url: str) -> List[Dict[str, Any]]:
        """Extract documents using configuration selectors."""
        documents = []
        selector = self.config['selectors']['documents']
        
        try:
            # Debug logging
            self.logger.info(f"Extracting documents with blob storage manager: {self.blob_storage_manager is not None}")
            
            # Handle multiple selectors
            selectors = [s.strip() for s in selector.split(',')]
            
            for sel in selectors:
                links = soup.select(sel)
                for link in links:
                    href = link.get('href', '')
                    text = link.get_text(strip=True)
                    
                    if href and text and not self.is_navigation_link(link):
                        full_url = urljoin(case_url, href)
                        
                        # Process PDF document with tracking and blob storage
                        tracked_doc = process_pdf_document(full_url, text, case_url, self.blob_storage_manager)
                        if tracked_doc:
                            # Debug logging
                            self.logger.info(f"Document processed - has blob info: {bool(tracked_doc.get('blob_url'))}")
                            if tracked_doc.get('blob_url'):
                                self.logger.info(f"Blob URL: {tracked_doc.get('blob_url')}")
                            
                            documents.append(tracked_doc)
                            self.logger.info(f"Found document: {text} ({full_url})")
            
            self.logger.info(f"Extracted {len(documents)} documents")
            return documents
            
        except Exception as e:
            self.logger.error(f"Error extracting documents: {e}")
            return []
    
    def extract_related_cases(self, soup: BeautifulSoup, case_url: str) -> List[Dict[str, Any]]:
        """Extract only actual related cases, not navigation links."""
        related_cases = []
        selector = self.config['selectors']['related_cases']
        
        try:
            # Handle multiple selectors
            selectors = [s.strip() for s in selector.split(',')]
            
            for sel in selectors:
                links = soup.select(sel)
                for link in links:
                    href = link.get('href', '')
                    text = link.get_text(strip=True)
                    
                    # Only include if it's a real case link and not navigation
                    if (href and text and 
                        href != case_url and 
                        not self.is_navigation_link(link) and
                        self.is_case_link(href, text)):
                        
                        full_url = urljoin(case_url, href)
                        
                        # Extract docket number if present
                        docket = self.extract_docket_from_text(text)
                        
                        related_cases.append({
                            'title': text,
                            'url': full_url,
                            'docket': docket,
                            'relation_type': 'peer'
                        })
                        self.logger.info(f"Found related case: {text}")
            
            # Remove duplicates based on title
            seen_titles = set()
            unique_related_cases = []
            for case in related_cases:
                if case['title'] not in seen_titles:
                    seen_titles.add(case['title'])
                    unique_related_cases.append(case)
            
            self.logger.info(f"Extracted {len(unique_related_cases)} related cases")
            return unique_related_cases
            
        except Exception as e:
            self.logger.error(f"Error extracting related cases: {e}")
            return []
    
    def is_case_link(self, href: str, text: str) -> bool:
        """Check if a link is actually a case link."""
        # Must contain case-specific URL pattern
        if '/criminal/fraud/fcpa/cases/' not in href:
            return False
        
        # Must contain case-like text patterns
        case_patterns = [
            r'U\.S\. v\.',
            r'United States v\.',
            r'In re',
            r'Docket No\.',
            r'Case No\.'
        ]
        
        for pattern in case_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        
        return False
    
    def extract_docket_from_text(self, text: str) -> str:
        """Extract docket number from text."""
        docket_patterns = self.config['metadata']['case_patterns']['docket_patterns']
        
        for pattern in docket_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return "N/A"
    
    def parse_case_from_text(self, text_content: str, case_info: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """Parse case information from text content."""
        try:
            # Extract basic information from text
            case_data = {
                'title': self.extract_title_from_text(text_content),
                'date': self.extract_date_from_text(text_content),
                'docket': self.extract_docket_from_text(text_content),
                'component': self.config['metadata']['component'],
                'summary_html': f"<p>{text_content[:500]}...</p>",
                'documents': [],
                'related_cases': []
            }
            
            # Enhance case data
            enhanced_case = CaseEnhancer.enhance_case_data(case_data, self.config, "N/A", [])
            
            self.logger.info(f"Parsed case from text: {enhanced_case['title']}")
            return enhanced_case
            
        except Exception as e:
            self.logger.error(f"Error parsing case from text: {e}")
            return None
    
    def extract_title_from_text(self, text: str) -> str:
        """Extract title from text content."""
        title_patterns = self.config['metadata']['case_patterns']['title_patterns']
        
        for pattern in title_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(0)
        
        # If no pattern found, return first line
        lines = text.strip().split('\n')
        return lines[0] if lines else "Unknown Case"
    
    def extract_date_from_text(self, text: str) -> str:
        """Extract date from text content."""
        date_patterns = self.config['metadata']['case_patterns']['date_patterns']
        
        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return datetime.now().strftime("%Y-%m-%d") 