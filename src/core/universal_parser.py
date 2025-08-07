#!/usr/bin/env python3
"""
Universal Web Parser
A generic parser that can extract data from any website structure.
"""

import re
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import pandas as pd
import time
import requests

class UniversalParser:
    """Universal parser that can extract data from any website structure."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger('universal_parser')
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.visited_urls = set()
        self.max_pages = config.get('extraction', {}).get('max_pages', 10)
        self.crawl_depth = config.get('site', {}).get('crawl_depth', 3)
        
    def parse_any_page(self, url: str, html_content: str) -> Dict[str, Any]:
        """Parse any webpage and extract all available data."""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Clean the page
            self._clean_page(soup)
            
            # Extract all types of content
            result = {
                'url': url,
                'title': self._extract_title(soup),
                'metadata': self._extract_metadata(soup),
                'content': self._extract_content(soup),
                'structured_data': self._extract_structured_data(soup),
                'links': self._extract_links(soup, url),
                'images': self._extract_images(soup, url),
                'documents': self._extract_documents(soup, url),
                'social_data': self._extract_social_data(soup),
                'entities': self._extract_entities(soup),
                'analytics': self._generate_analytics(soup),
                'parsed_at': datetime.now().isoformat()
            }
            
            self.logger.info(f"Successfully parsed page: {result['title']}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error parsing page {url}: {e}")
            return self._create_error_result(url, str(e))
    
    def crawl_website(self, start_url: str) -> Dict[str, Any]:
        """Crawl a website and extract data from multiple pages."""
        self.logger.info(f"Starting website crawl from: {start_url}")
        
        all_pages = []
        pages_to_visit = [(start_url, 0)]  # (url, depth)
        base_domain = urlparse(start_url).netloc
        
        while pages_to_visit and len(all_pages) < self.max_pages:
            current_url, depth = pages_to_visit.pop(0)
            
            if current_url in self.visited_urls or depth > self.crawl_depth:
                continue
                
            self.visited_urls.add(current_url)
            
            try:
                # Fetch the page
                response = self.session.get(current_url, timeout=30)
                response.raise_for_status()
                
                # Parse the page
                page_data = self.parse_any_page(current_url, response.text)
                all_pages.append(page_data)
                
                self.logger.info(f"Crawled page {len(all_pages)}/{self.max_pages}: {page_data['title']}")
                
                # Find internal links for next level
                if depth < self.crawl_depth:
                    internal_links = self._extract_internal_links(page_data['links'], base_domain)
                    for link in internal_links[:5]:  # Limit to 5 links per page
                        if link not in self.visited_urls:
                            pages_to_visit.append((link, depth + 1))
                
                # Add delay to be respectful
                time.sleep(1)
                
            except Exception as e:
                self.logger.error(f"Error crawling {current_url}: {e}")
                continue
        
        # Create comprehensive result
        result = {
            'metadata': {
                'scraped_at': datetime.now().isoformat() + "Z",
                'source_url': start_url,
                'site_name': self.config['site']['name'],
                'parser_type': 'universal_crawler',
                'total_pages': len(all_pages),
                'crawl_depth': self.crawl_depth,
                'max_pages': self.max_pages,
                'processing_time_seconds': 0
            },
            'pages': all_pages,
            'summary': self._generate_crawl_summary(all_pages),
            'crawl_analytics': self._generate_crawl_analytics(all_pages)
        }
        
        self.logger.info(f"Crawl completed. Scraped {len(all_pages)} pages.")
        return result
    
    def _extract_internal_links(self, links: List[Dict[str, Any]], base_domain: str) -> List[str]:
        """Extract internal links from the page."""
        internal_urls = []
        
        for link in links:
            url = link.get('url', '')
            if url:
                parsed_url = urlparse(url)
                if parsed_url.netloc == base_domain:
                    internal_urls.append(url)
        
        return list(set(internal_urls))  # Remove duplicates
    
    def _generate_crawl_summary(self, pages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate summary for crawled pages."""
        total_links = sum(len(page.get('links', [])) for page in pages)
        total_images = sum(len(page.get('images', [])) for page in pages)
        total_documents = sum(len(page.get('documents', [])) for page in pages)
        total_words = sum(page.get('analytics', {}).get('word_count', 0) for page in pages)
        
        # Determine most common content type
        content_types = []
        for page in pages:
            page_type = self._determine_page_type_from_data(page)
            content_types.append(page_type)
        
        most_common_type = max(set(content_types), key=content_types.count) if content_types else 'unknown'
        
        return {
            'total_pages': len(pages),
            'total_links': total_links,
            'total_images': total_images,
            'total_documents': total_documents,
            'total_words': total_words,
            'content_type': most_common_type,
            'average_words_per_page': total_words / len(pages) if pages else 0
        }
    
    def _generate_crawl_analytics(self, pages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate analytics for the entire crawl."""
        analytics = {
            'page_types': {},
            'link_types': {},
            'entity_summary': {
                'total_emails': 0,
                'total_phone_numbers': 0,
                'total_dates': 0,
                'total_numbers': 0
            },
            'structure_summary': {
                'pages_with_tables': 0,
                'pages_with_forms': 0,
                'pages_with_lists': 0,
                'pages_with_cards': 0
            }
        }
        
        for page in pages:
            # Page types
            page_type = self._determine_page_type_from_data(page)
            analytics['page_types'][page_type] = analytics['page_types'].get(page_type, 0) + 1
            
            # Link types
            for link in page.get('links', []):
                link_type = link.get('type', 'unknown')
                analytics['link_types'][link_type] = analytics['link_types'].get(link_type, 0) + 1
            
            # Entity summary
            entities = page.get('entities', {})
            analytics['entity_summary']['total_emails'] += len(entities.get('emails', []))
            analytics['entity_summary']['total_phone_numbers'] += len(entities.get('phone_numbers', []))
            analytics['entity_summary']['total_dates'] += len(entities.get('dates', []))
            analytics['entity_summary']['total_numbers'] += len(entities.get('numbers', []))
            
            # Structure summary
            structured_data = page.get('structured_data', {})
            if structured_data.get('tables'):
                analytics['structure_summary']['pages_with_tables'] += 1
            if structured_data.get('forms'):
                analytics['structure_summary']['pages_with_forms'] += 1
            if structured_data.get('lists'):
                analytics['structure_summary']['pages_with_lists'] += 1
            if structured_data.get('cards'):
                analytics['structure_summary']['pages_with_cards'] += 1
        
        return analytics
    
    def _determine_page_type_from_data(self, page_data: Dict[str, Any]) -> str:
        """Determine page type from extracted data."""
        social_data = page_data.get('social_data', {})
        structured_data = page_data.get('structured_data', {})
        links = page_data.get('links', [])
        
        if social_data.get('hashtags') or social_data.get('mentions'):
            return 'social_media'
        elif structured_data.get('tables') or structured_data.get('cards'):
            return 'data_page'
        elif len(links) > 20:
            return 'directory'
        elif structured_data.get('forms'):
            return 'form_page'
        else:
            return 'content_page'
    
    def _clean_page(self, soup: BeautifulSoup):
        """Remove unwanted elements from the page."""
        # Remove scripts and styles
        for script in soup(["script", "style", "noscript"]):
            script.decompose()
        
        # Remove common navigation elements
        nav_selectors = [
            "nav", ".nav", ".navigation", ".menu", ".header", ".footer",
            ".sidebar", ".advertisement", ".ads", ".banner", ".popup"
        ]
        
        for selector in nav_selectors:
            for element in soup.select(selector):
                element.decompose()
        
        # Remove empty elements
        for element in soup.find_all():
            if element.get_text(strip=True) == "":
                element.decompose()
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title."""
        # Try different title selectors
        title_selectors = [
            "h1", "title", ".title", ".headline", ".page-title",
            "[property='og:title']", "[name='twitter:title']"
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element and element.get_text(strip=True):
                return element.get_text(strip=True)
        
        # Fallback to first heading
        heading = soup.find(['h1', 'h2', 'h3'])
        if heading:
            return heading.get_text(strip=True)
        
        return "Untitled Page"
    
    def _extract_metadata(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract page metadata."""
        metadata = {}
        
        # Meta tags
        meta_tags = {
            'description': ['meta[name="description"]', 'meta[property="og:description"]'],
            'keywords': ['meta[name="keywords"]'],
            'author': ['meta[name="author"]', '.author', '.byline'],
            'date': ['meta[name="date"]', '.date', '.published', 'time'],
            'language': ['html[lang]', 'meta[http-equiv="content-language"]']
        }
        
        for key, selectors in meta_tags.items():
            for selector in selectors:
                element = soup.select_one(selector)
                if element:
                    if element.name == 'meta':
                        metadata[key] = element.get('content', '').strip()
                    else:
                        metadata[key] = element.get_text(strip=True)
                    break
        
        # Extract structured data (JSON-LD)
        for script in soup.find_all('script', type='application/ld+json'):
            try:
                import json
                data = json.loads(script.string)
                metadata['structured_data'] = data
            except:
                pass
        
        return metadata
    
    def _extract_content(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract main content from the page."""
        content = {
            'text': '',
            'paragraphs': [],
            'headings': [],
            'lists': [],
            'tables': []
        }
        
        # Find main content area
        main_selectors = [
            "main", "article", ".content", ".main", "#content", "#main",
            ".post", ".entry", ".page-content"
        ]
        
        main_content = None
        for selector in main_selectors:
            main_content = soup.select_one(selector)
            if main_content:
                break
        
        if not main_content:
            main_content = soup
        
        # Extract text content
        content['text'] = main_content.get_text(separator='\n', strip=True)
        
        # Extract paragraphs
        paragraphs = main_content.find_all('p')
        content['paragraphs'] = [p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)]
        
        # Extract headings
        headings = main_content.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        content['headings'] = [h.get_text(strip=True) for h in headings if h.get_text(strip=True)]
        
        # Extract lists
        lists = main_content.find_all(['ul', 'ol'])
        content['lists'] = []
        for lst in lists:
            items = [li.get_text(strip=True) for li in lst.find_all('li') if li.get_text(strip=True)]
            if items:
                content['lists'].append(items)
        
        # Extract tables
        tables = main_content.find_all('table')
        content['tables'] = []
        for table in tables:
            try:
                from io import StringIO
                df = pd.read_html(StringIO(str(table)))[0]
                content['tables'].append(df.to_dict('records'))
            except:
                # If pandas fails, extract as text
                rows = []
                for tr in table.find_all('tr'):
                    row = [td.get_text(strip=True) for td in tr.find_all(['td', 'th'])]
                    if row:
                        rows.append(row)
                if rows:
                    content['tables'].append(rows)
        
        return content
    
    def _extract_structured_data(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract structured data like tables, forms, and lists."""
        structured_data = {
            'tables': self._extract_tables(soup),
            'forms': self._extract_forms(soup),
            'lists': self._extract_lists(soup),
            'case_data': self._extract_case_data(soup)
        }
        return structured_data
    
    def _extract_case_data(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract case data from Stanford FCPA website."""
        cases = []
        
        # Look for case tables
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                # Skip header rows
                if row.find('th'):
                    continue
                
                # Extract case information from row
                case_data = self._extract_case_from_row(row)
                if case_data:
                    cases.append(case_data)
        
        return cases
    
    def _extract_case_from_row(self, row) -> Optional[Dict[str, Any]]:
        """Extract case information from a table row."""
        try:
            cells = row.find_all(['td', 'th'])
            if len(cells) < 3:  # Need at least caption, date, agency
                return None
            
            case_data = {}
            
            # Extract basic case information
            for i, cell in enumerate(cells):
                text = cell.get_text(strip=True)
                if i == 0 and text:  # First column is usually caption
                    case_data['caption'] = text
                elif 'date' in cell.get('class', []) or self._looks_like_date(text):
                    case_data['initiation_date'] = text
                elif 'agency' in cell.get('class', []) or 'SEC' in text or 'DOJ' in text:
                    case_data['prosecuting_agency'] = text
                elif '$' in text:  # Amount
                    case_data['ongoing'] = text
                elif ',' in text and any(country in text.lower() for country in ['nepal', 'south africa', 'india', 'brazil']):
                    case_data['countries'] = text
            
            # Look for case URL - prioritize onclick handlers for Stanford FCPA
            case_url = None
            
            # Check for onclick handler (Stanford FCPA style)
            onclick = row.get('onclick')
            if onclick:
                # Extract case ID from onclick like: window.location='enforcement-action.html?id=938'
                import re
                id_match = re.search(r"enforcement-action\.html\?id=(\d+)", onclick)
                if id_match:
                    case_id = id_match.group(1)
                    case_url = f"https://fcpa.stanford.edu/enforcement-action.html?id={case_id}"
                    case_data['case_id'] = case_id
            
            # If no onclick, look for regular links
            if not case_url:
                case_link = row.find('a', href=True)
                if case_link:
                    case_url = case_link['href']
                    case_data['case_link_text'] = case_link.get_text(strip=True)
            
            # If still no URL, try to construct one
            if not case_url:
                case_url = self._construct_stanford_case_url(row, case_data)
            
            if case_url:
                case_data['case_url'] = case_url
            
            return case_data if case_data.get('caption') else None
            
        except Exception as e:
            self.logger.error(f"Error extracting case from row: {e}")
            return None
    
    def _construct_stanford_case_url(self, row, case_data: Dict[str, Any]) -> Optional[str]:
        """Construct Stanford FCPA case URL from row data."""
        try:
            # Look for data attributes that might contain case ID
            case_id = None
            
            # Check for data attributes
            for attr in row.attrs:
                if 'id' in attr.lower() or 'case' in attr.lower():
                    case_id = row[attr]
                    break
            
            # If no data attribute, try to extract from row content
            if not case_id:
                # Look for patterns in the row that might indicate case ID
                row_text = row.get_text()
                # Stanford FCPA might have case IDs in the HTML structure
                # Let's look for any numeric patterns that could be case IDs
                import re
                id_patterns = [
                    r'id=(\d+)',
                    r'case[_-]?id[=:](\d+)',
                    r'(\d{3,4})',  # Look for 3-4 digit numbers that could be case IDs
                ]
                
                for pattern in id_patterns:
                    matches = re.findall(pattern, row_text)
                    if matches:
                        case_id = matches[0]
                        break
            
            # If we found a case ID, construct the URL
            if case_id:
                return f"https://fcpa.stanford.edu/enforcement-action.html?id={case_id}"
            
            # Alternative: try to construct URL based on case caption
            if case_data.get('caption'):
                # Create a URL-friendly version of the caption
                caption = case_data['caption']
                # Remove special characters and create a slug
                import re
                slug = re.sub(r'[^a-zA-Z0-9\s]', '', caption)
                slug = re.sub(r'\s+', '-', slug).lower()
                return f"https://fcpa.stanford.edu/enforcement-action.html?case={slug}"
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error constructing Stanford case URL: {e}")
            return None
    
    def _looks_like_date(self, text: str) -> bool:
        """Check if text looks like a date."""
        import re
        date_patterns = [
            r'\d{1,2}/\d{1,2}/\d{4}',
            r'\d{4}-\d{2}-\d{2}',
            r'\w+ \d{1,2}, \d{4}'
        ]
        return any(re.search(pattern, text) for pattern in date_patterns)
    
    def fetch_case_details(self, case_url: str) -> Dict[str, Any]:
        """Fetch detailed case information from a case page."""
        try:
            self.logger.info(f"Fetching case details from {case_url}")
            response = self.session.get(case_url, timeout=30)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract the main content area
            main_content = soup.find('body')  # Get the entire body for now
            
            case_details = {
                'url': case_url,
                'title': self._extract_case_title(soup),
                'summary': self._extract_case_summary(soup),
                'metadata': self._extract_case_metadata(soup),
                'defendants': self._extract_defendants(soup),
                'bribery_details': self._extract_bribery_details(soup),
                'resolution': self._extract_resolution(soup),
                'documents': self._extract_case_documents(soup),
                'related_cases': self._extract_related_cases(soup),
                'fetched_at': datetime.now().isoformat()
            }
            
            # Add raw content for debugging
            if main_content:
                case_details['raw_content'] = main_content.get_text()[:1000]  # First 1000 chars for debugging
            
            self.logger.info(f"Successfully fetched case details: {case_details.get('title', 'Unknown')}")
            return case_details
        except Exception as e:
            self.logger.error(f"Error fetching case details from {case_url}: {e}")
            return {'url': case_url, 'error': str(e)}
    
    def _extract_case_title(self, soup: BeautifulSoup) -> str:
        """Extract case title from case page."""
        title_selectors = [
            'h1',
            '.case-title',
            '.title',
            '[class*="title"]',
            'h2',
            'h3',
            'strong',
            'b'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                if text and len(text) > 3 and 'case' not in text.lower():
                    return text
        
        # Look for case title in specific patterns
        case_info_sections = soup.find_all(['div', 'section'], string=lambda x: x and 'case information' in x.lower())
        for section in case_info_sections:
            # Look for the actual case title within this section
            title_elements = section.find_all(['h1', 'h2', 'h3', 'strong', 'b'])
            for element in title_elements:
                text = element.get_text(strip=True)
                if text and len(text) > 5 and 'case information' not in text.lower():
                    return text
        
        return ""
    
    def _extract_case_summary(self, soup: BeautifulSoup) -> str:
        """Extract case summary from case page."""
        summary_selectors = [
            '.case-summary',
            '.summary',
            '.case-description',
            '[class*="summary"]',
            '[class*="description"]',
            '.content',
            'p'
        ]
        
        # First try to find a dedicated summary section
        summary_sections = soup.find_all(['div', 'section'], string=lambda x: x and 'summary' in x.lower())
        for section in summary_sections:
            # Get all text content from this section
            text = section.get_text(strip=True)
            if text and len(text) > 100:  # Look for substantial content
                return text
        
        # Look for paragraphs with substantial content
        paragraphs = soup.find_all('p')
        for p in paragraphs:
            text = p.get_text(strip=True)
            if text and len(text) > 100 and not text.startswith('Please'):  # Avoid login prompts
                return text
        
        # Look for any div with substantial text content
        content_divs = soup.find_all('div')
        for div in content_divs:
            text = div.get_text(strip=True)
            if text and len(text) > 200 and 'case' in text.lower() and not text.startswith('Please'):
                return text
        
        return ""
    
    def _extract_case_metadata(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract case metadata from case page."""
        metadata = {}
        
        # Look for key-value pairs in various formats
        # Format 1: dt/dd pairs
        dt_elements = soup.find_all('dt')
        for dt in dt_elements:
            label = dt.get_text(strip=True).rstrip(':')
            dd = dt.find_next_sibling('dd')
            if dd:
                value = dd.get_text(strip=True)
                metadata[label] = value
        
        # Format 2: strong/bold labels followed by text
        strong_elements = soup.find_all(['strong', 'b'])
        for strong in strong_elements:
            label = strong.get_text(strip=True).rstrip(':')
            # Look for text after the strong element
            next_element = strong.find_next_sibling()
            if next_element and not next_element.name in ['strong', 'b']:
                value = next_element.get_text(strip=True)
                if value:
                    metadata[label] = value
        
        # Format 3: Look for specific metadata patterns
        text_content = soup.get_text()
        
        # Extract specific metadata patterns
        patterns = {
            'Related FCPA Matter': r'Related FCPA Matter[:\s]*([^•\n]+)',
            'Initiation Date': r'Initiation Date[:\s]*(\d{2}/\d{2}/\d{4})',
            'Prosecuting Agency': r'Prosecuting Agency[:\s]*([^•\n]+)',
            'Type of Action': r'Type of Action[:\s]*([^•\n]+)',
            'Docket or Case Number': r'Docket or Case Number[:\s]*([^•\n]+)',
            'Case Status': r'Case Status[:\s]*([^•\n]+)',
        }
        
        for key, pattern in patterns.items():
            import re
            match = re.search(pattern, text_content, re.IGNORECASE)
            if match:
                metadata[key] = match.group(1).strip()
        
        # Extract prosecuting attorneys
        attorney_pattern = r'Name of Prosecuting Attorneys[:\s]*([^•\n]+?)(?=\n|$)'
        attorney_match = re.search(attorney_pattern, text_content, re.IGNORECASE | re.DOTALL)
        if attorney_match:
            metadata['Name of Prosecuting Attorneys'] = attorney_match.group(1).strip()
        
        # Extract foreign assistance
        foreign_pattern = r'Foreign Assistance[:\s]*([^•\n]+?)(?=\n|$)'
        foreign_match = re.search(foreign_pattern, text_content, re.IGNORECASE | re.DOTALL)
        if foreign_match:
            metadata['Foreign Assistance'] = foreign_match.group(1).strip()
        
        return metadata
    
    def _extract_defendants(self, soup: BeautifulSoup) -> List[str]:
        """Extract defendant information from case page."""
        defendants = []
        
        # Look for defendant sections
        defendant_sections = soup.find_all(['div', 'section'], string=lambda x: x and 'defendant' in x.lower())
        
        for section in defendant_sections:
            defendant_elements = section.find_all(['li', 'p', 'div'])
            for element in defendant_elements:
                text = element.get_text(strip=True)
                if text and len(text) > 3:
                    defendants.append(text)
        
        # Also look for defendant information in the main content
        content_text = soup.get_text()
        if 'defendant' in content_text.lower():
            # Extract sentences containing "defendant"
            import re
            sentences = re.split(r'[.!?]', content_text)
            for sentence in sentences:
                if 'defendant' in sentence.lower() and len(sentence.strip()) > 10:
                    defendants.append(sentence.strip())
        
        # Look for specific defendant names in the content
        defendant_patterns = [
            r'([A-Z][a-z]+ [A-Z][a-z]+) was',
            r'([A-Z][a-z]+ [A-Z][a-z]+) engaged',
            r'([A-Z][a-z]+ [A-Z][a-z]+) involved'
        ]
        
        for pattern in defendant_patterns:
            matches = re.findall(pattern, content_text)
            for match in matches:
                if match not in defendants and len(match.split()) == 2:
                    defendants.append(match)
        
        return defendants
    
    def _extract_bribery_details(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract bribery details from case page."""
        bribery_info = {}
        
        # Look for bribery sections
        bribery_sections = soup.find_all(['div', 'section'], string=lambda x: x and 'bribery' in x.lower())
        
        for section in bribery_sections:
            # Extract bribery-related information
            text = section.get_text()
            bribery_info['description'] = text
        
        # Also look for bribery information in the main content
        content_text = soup.get_text()
        if 'bribery' in content_text.lower():
            # Extract sentences containing "bribery"
            import re
            sentences = re.split(r'[.!?]', content_text)
            bribery_sentences = []
            for sentence in sentences:
                if 'bribery' in sentence.lower() and len(sentence.strip()) > 10:
                    bribery_sentences.append(sentence.strip())
            
            if bribery_sentences:
                bribery_info['sentences'] = bribery_sentences
        
        # Extract specific bribery details
        bribery_patterns = {
            'scheme_description': r'According to the documents in this case[^.]*\.',
            'nepal_scheme': r'In Nepal[^.]*\.',
            'south_africa_scheme': r'In South Africa[^.]*\.',
            'amount_paid': r'\$[\d,]+ in bribes',
            'aircraft_value': r'valued at approximately \$[\d,]+',
        }
        
        for key, pattern in bribery_patterns.items():
            match = re.search(pattern, content_text, re.IGNORECASE)
            if match:
                bribery_info[key] = match.group(0)
        
        return bribery_info
    
    def _extract_resolution(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract resolution information from case page."""
        resolution_info = {}
        
        # Look for resolution sections
        resolution_sections = soup.find_all(['div', 'section'], string=lambda x: x and 'resolution' in x.lower())
        
        for section in resolution_sections:
            # Extract resolution-related information
            text = section.get_text()
            resolution_info['description'] = text
        
        # Also look for resolution information in the main content
        content_text = soup.get_text()
        if 'resolution' in content_text.lower():
            # Extract sentences containing "resolution"
            import re
            sentences = re.split(r'[.!?]', content_text)
            resolution_sentences = []
            for sentence in sentences:
                if 'resolution' in sentence.lower() and len(sentence.strip()) > 10:
                    resolution_sentences.append(sentence.strip())
            
            if resolution_sentences:
                resolution_info['sentences'] = resolution_sentences
        
        # Extract specific resolution details
        resolution_patterns = {
            'settlement_date': r'In a settled administrative proceeding initiated on (\d{2}/\d{2}/\d{4})',
            'disgorgement': r'disgorgement of \$[\d,]+',
            'penalty': r'criminal penalty of \$[\d{2},]+',
            'forfeiture': r'forfeit \$[\d,]+',
            'reduction': r'(\d+) percent reduction',
        }
        
        for key, pattern in resolution_patterns.items():
            match = re.search(pattern, content_text, re.IGNORECASE)
            if match:
                resolution_info[key] = match.group(0)
        
        return resolution_info
    
    def _extract_case_documents(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract document information from case page."""
        documents = []
        
        # Look for document sections
        document_sections = soup.find_all(['div', 'section'], string=lambda x: x and 'document' in x.lower())
        
        for section in document_sections:
            # Look for links that might be documents
            links = section.find_all('a', href=True)
            for link in links:
                href = link['href']
                if any(ext in href.lower() for ext in ['.pdf', '.doc', '.docx', '.txt']):
                    documents.append({
                        'title': link.get_text(strip=True),
                        'url': href,
                        'type': 'document'
                    })
        
        return documents
    
    def _extract_related_cases(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract related case information from case page."""
        related_cases = []
        
        # Look for related case sections
        related_sections = soup.find_all(['div', 'section'], string=lambda x: x and 'related' in x.lower())
        
        for section in related_sections:
            # Look for links that might be related cases
            links = section.find_all('a', href=True)
            for link in links:
                href = link['href']
                if 'enforcement-action' in href or 'case' in href:
                    related_cases.append({
                        'title': link.get_text(strip=True),
                        'url': href,
                        'type': 'related_case'
                    })
        
        return related_cases
    
    def _extract_tables(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract tables from the page."""
        tables = []
        for table in soup.find_all('table'):
            try:
                from io import StringIO
                df = pd.read_html(StringIO(str(table)))[0]
                tables.append({
                    'data': df.to_dict('records'),
                    'columns': df.columns.tolist(),
                    'shape': df.shape
                })
            except:
                # If pandas fails, extract as text
                rows = []
                for tr in table.find_all('tr'):
                    row = [td.get_text(strip=True) for td in tr.find_all(['td', 'th'])]
                    if row:
                        rows.append(row)
                if rows:
                    tables.append({'data': rows, 'columns': None, 'shape': (len(rows), 1)}) # Simplified shape
        
        return tables
    
    def _extract_forms(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract forms from the page."""
        forms = []
        for form in soup.find_all('form'):
            form_data = {
                'action': form.get('action', ''),
                'method': form.get('method', 'get'),
                'fields': []
            }
            for field in form.find_all(['input', 'select', 'textarea']):
                field_data = {
                    'type': field.get('type', field.name),
                    'name': field.get('name', ''),
                    'value': field.get('value', ''),
                    'placeholder': field.get('placeholder', '')
                }
                form_data['fields'].append(field_data)
            forms.append(form_data)
        return forms
    
    def _extract_lists(self, soup: BeautifulSoup) -> List[List[str]]:
        """Extract lists (ul, ol) from the page."""
        lists = []
        for lst in soup.find_all(['ul', 'ol']):
            items = [li.get_text(strip=True) for li in lst.find_all('li') if li.get_text(strip=True)]
            if items:
                lists.append(items)
        return lists
    
    def _fetch_entity_page(self, entity_url: str, row_data: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch entity page data and combine with row data."""
        try:
            # Check if entity page extraction is enabled
            if not self.config.get('extraction', {}).get('extract_entity_pages', True):
                return {
                    'row_data': row_data,
                    'entity_page': None,
                    'skipped': 'Entity page extraction disabled',
                    'combined_at': datetime.now().isoformat()
                }
            
            self.logger.info(f"Fetching entity page: {entity_url}")
            
            # Get timeout from config
            timeout = self.config.get('extraction', {}).get('entity_page_timeout', 30)
            
            # Fetch the entity page
            response = self.session.get(entity_url, timeout=timeout)
            response.raise_for_status()
            
            # Parse the entity page
            entity_soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract entity page data
            entity_page_data = {
                'url': entity_url,
                'title': self._extract_title(entity_soup),
                'metadata': self._extract_metadata(entity_soup),
                'content': self._extract_content(entity_soup),
                'structured_data': self._extract_structured_data(entity_soup),
                'links': self._extract_links(entity_soup, entity_url),
                'images': self._extract_images(entity_soup, entity_url),
                'documents': self._extract_documents(entity_soup, entity_url),
                'social_data': self._extract_social_data(entity_soup),
                'entities': self._extract_entities(entity_soup),
                'analytics': self._generate_analytics(entity_soup),
                'parsed_at': datetime.now().isoformat()
            }
            
            # Combine row data with entity page data
            combined_data = {
                'row_data': row_data,
                'entity_page': entity_page_data,
                'combined_at': datetime.now().isoformat()
            }
            
            self.logger.info(f"Successfully fetched entity page: {entity_page_data['title']}")
            return combined_data
            
        except Exception as e:
            self.logger.error(f"Error fetching entity page {entity_url}: {e}")
            return {
                'row_data': row_data,
                'entity_page': None,
                'error': str(e),
                'combined_at': datetime.now().isoformat()
            }
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Extract all links from the page including clickable table rows."""
        links = []
        
        # 1. Extract standard <a> tags with href
        for link in soup.find_all('a', href=True):
            href = link.get('href')
            text = link.get_text(strip=True)
            
            if href and text:
                full_url = urljoin(base_url, href)
                link_data = {
                    'url': full_url,
                    'text': text,
                    'title': link.get('title', ''),
                    'type': self._classify_link(href, text),
                    'source': 'anchor_tag'
                }
                links.append(link_data)
        
        # 2. Extract clickable table rows with onclick handlers
        for row in soup.find_all(['tr', 'td'], onclick=True):
            onclick = row.get('onclick', '')
            # Look for URLs in onclick handlers
            urls = re.findall(r'["\']([^"\']*\.html?[^"\']*)["\']', onclick)
            for url in urls:
                if url.startswith('http'):
                    full_url = url
                else:
                    full_url = urljoin(base_url, url)
                
                text = row.get_text(strip=True)
                if text:
                    link_data = {
                        'url': full_url,
                        'text': text,
                        'title': '',
                        'type': 'page',
                        'source': 'clickable_row'
                    }
                    links.append(link_data)
        
        # 2.5. Extract URLs from clickable table cells with data attributes
        for cell in soup.find_all(['td', 'th']):
            # Check for data attributes that might contain URLs
            data_attrs = ['data-url', 'data-href', 'data-link']
            for attr in data_attrs:
                data_url = cell.get(attr)
                if data_url:
                    if data_url.startswith('http'):
                        full_url = data_url
                    else:
                        full_url = urljoin(base_url, data_url)
                    
                    text = cell.get_text(strip=True)
                    if text:
                        link_data = {
                            'url': full_url,
                            'text': text,
                            'title': '',
                            'type': 'page',
                            'source': 'data_attribute'
                        }
                        links.append(link_data)
        
        # 3. Extract elements with data-url attributes (common in modern web apps)
        for element in soup.find_all(attrs={'data-url': True}):
            data_url = element.get('data-url')
            if data_url:
                if data_url.startswith('http'):
                    full_url = data_url
                else:
                    full_url = urljoin(base_url, data_url)
                
                text = element.get_text(strip=True)
                if text:
                    link_data = {
                        'url': full_url,
                        'text': text,
                        'title': '',
                        'type': 'page',
                        'source': 'data_url'
                    }
                    links.append(link_data)
        
        # 4. Extract JavaScript-based links (common in SPAs)
        for script in soup.find_all('script'):
            if script.string:
                # Look for URLs in JavaScript code
                js_urls = re.findall(r'["\']([^"\']*\.html?[^"\']*)["\']', script.string)
                for url in js_urls:
                    if url.startswith('http'):
                        full_url = url
                    else:
                        full_url = urljoin(base_url, url)
                    
                    link_data = {
                        'url': full_url,
                        'text': f'JS Link: {url}',
                        'title': '',
                        'type': 'page',
                        'source': 'javascript'
                    }
                    links.append(link_data)
        
        # 5. Extract links from table cells that might be clickable
        for cell in soup.find_all(['td', 'th']):
            # Check if cell has clickable styling or classes
            classes = cell.get('class', [])
            style = cell.get('style', '')
            
            # Look for common clickable indicators
            is_clickable = any([
                'clickable' in str(classes).lower(),
                'cursor:pointer' in style.lower(),
                'cursor: hand' in style.lower(),
                'onclick' in str(cell.attrs).lower()
            ])
            
            if is_clickable:
                # Try to find a URL in the cell content or attributes
                cell_text = cell.get_text(strip=True)
                # Look for URL patterns in the text
                urls = re.findall(r'https?://[^\s]+', cell_text)
                for url in urls:
                    link_data = {
                        'url': url,
                        'text': cell_text,
                        'title': '',
                        'type': 'page',
                        'source': 'clickable_cell'
                    }
                    links.append(link_data)
        
        # Remove duplicates based on URL
        seen_urls = set()
        unique_links = []
        for link in links:
            if link['url'] not in seen_urls:
                seen_urls.add(link['url'])
                unique_links.append(link)
        
        return unique_links
    
    def _extract_images(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Extract all images from the page."""
        images = []
        
        for img in soup.find_all('img'):
            src = img.get('src')
            alt = img.get('alt', '')
            title = img.get('title', '')
            
            if src:
                full_url = urljoin(base_url, src)
                image_data = {
                    'url': full_url,
                    'alt': alt,
                    'title': title,
                    'width': img.get('width', ''),
                    'height': img.get('height', '')
                }
                images.append(image_data)
        
        return images
    
    def _extract_documents(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Extract document links from the page."""
        documents = []
        
        # Look for document links
        doc_extensions = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']
        
        for link in soup.find_all('a', href=True):
            href = link.get('href')
            text = link.get_text(strip=True)
            
            if href and any(ext in href.lower() for ext in doc_extensions):
                full_url = urljoin(base_url, href)
                doc_data = {
                    'url': full_url,
                    'title': text or href.split('/')[-1],
                    'type': self._get_file_extension(href)
                }
                documents.append(doc_data)
        
        return documents
    
    def _extract_social_data(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract social media related data."""
        social_data = {
            'hashtags': [],
            'mentions': [],
            'likes': [],
            'shares': [],
            'comments': []
        }
        
        # Extract hashtags and mentions
        text = soup.get_text()
        
        # Find hashtags
        hashtags = re.findall(r'#\w+', text)
        social_data['hashtags'] = list(set(hashtags))
        
        # Find mentions
        mentions = re.findall(r'@\w+', text)
        social_data['mentions'] = list(set(mentions))
        
        # Find engagement metrics
        likes = re.findall(r'(\d+)\s*(?:like|likes)', text, re.IGNORECASE)
        social_data['likes'] = [int(x) for x in likes]
        
        shares = re.findall(r'(\d+)\s*(?:share|shares|retweet)', text, re.IGNORECASE)
        social_data['shares'] = [int(x) for x in shares]
        
        return social_data
    
    def _extract_entities(self, soup: BeautifulSoup) -> Dict[str, List[str]]:
        """Extract named entities from the text."""
        entities = {
            'emails': [],
            'phone_numbers': [],
            'urls': [],
            'dates': [],
            'numbers': []
        }
        
        text = soup.get_text()
        
        # Extract emails
        emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
        entities['emails'] = list(set(emails))
        
        # Extract phone numbers
        phone_patterns = [
            r'\(\d{3}\)\s*\d{3}-\d{4}',
            r'\d{3}-\d{3}-\d{4}',
            r'\d{3}\.\d{3}\.\d{4}',
            r'\d{10}'
        ]
        
        for pattern in phone_patterns:
            phones = re.findall(pattern, text)
            entities['phone_numbers'].extend(phones)
        
        entities['phone_numbers'] = list(set(entities['phone_numbers']))
        
        # Extract URLs
        urls = re.findall(r'https?://[^\s]+', text)
        entities['urls'] = list(set(urls))
        
        # Extract dates
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',
            r'\d{1,2}/\d{1,2}/\d{4}',
            r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}\b'
        ]
        
        for pattern in date_patterns:
            dates = re.findall(pattern, text, re.IGNORECASE)
            entities['dates'].extend(dates)
        
        entities['dates'] = list(set(entities['dates']))
        
        # Extract numbers (financial, statistics)
        number_patterns = [
            r'\$\d+(?:,\d{3})*(?:\.\d{2})?',
            r'\d+\.\d+%',
            r'\d+\s*(?:million|billion|thousand)'
        ]
        
        for pattern in number_patterns:
            numbers = re.findall(pattern, text, re.IGNORECASE)
            entities['numbers'].extend(numbers)
        
        entities['numbers'] = list(set(entities['numbers']))
        
        return entities
    
    def _generate_analytics(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Generate analytics about the page content."""
        text = soup.get_text()
        words = text.split()
        
        analytics = {
            'word_count': len(words),
            'character_count': len(text),
            'link_count': len(soup.find_all('a')),
            'image_count': len(soup.find_all('img')),
            'table_count': len(soup.find_all('table')),
            'form_count': len(soup.find_all('form')),
            'list_count': len(soup.find_all(['ul', 'ol'])),
            'heading_count': len(soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])),
            'paragraph_count': len(soup.find_all('p')),
            'content_density': len(words) / max(len(text), 1),
            'link_density': len(soup.find_all('a')) / max(len(words), 1),
            'image_density': len(soup.find_all('img')) / max(len(words), 1)
        }
        
        return analytics
    
    def _classify_link(self, href: str, text: str) -> str:
        """Classify the type of link."""
        href_lower = href.lower()
        text_lower = text.lower()
        
        if any(ext in href_lower for ext in ['.pdf', '.doc', '.docx']):
            return 'document'
        elif any(ext in href_lower for ext in ['.jpg', '.jpeg', '.png', '.gif']):
            return 'image'
        elif 'mailto:' in href_lower:
            return 'email'
        elif 'tel:' in href_lower:
            return 'phone'
        elif '#' in href_lower:
            return 'anchor'
        elif any(word in text_lower for word in ['login', 'signin', 'register']):
            return 'auth'
        elif any(word in text_lower for word in ['contact', 'about', 'help']):
            return 'info'
        else:
            return 'page'
    
    def _get_file_extension(self, url: str) -> str:
        """Get file extension from URL."""
        return url.split('.')[-1].lower() if '.' in url else ''
    
    def _create_error_result(self, url: str, error: str) -> Dict[str, Any]:
        """Create a result object for failed parsing."""
        return {
            'url': url,
            'title': 'Error',
            'error': error,
            'content': {},
            'structured_data': {},
            'links': [],
            'images': [],
            'documents': [],
            'social_data': {},
            'entities': {},
            'analytics': {},
            'parsed_at': datetime.now().isoformat()
        } 