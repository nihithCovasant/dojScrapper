import json
import os
import time
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from src.core.fetcher import GenericFetcher
from src.core.parser import GenericParser
from src.core.universal_parser import UniversalParser
from src.core.blob_storage import AzureBlobStorageManager
from src.utils.metadata import MetadataGenerator
from src.utils.config_loader import ConfigLoader

class GenericScraper:
    """Generic scraper engine that works with any site using configuration."""
    
    def __init__(self, config: Dict[str, Any], max_cases: Optional[int] = None):
        self.config = config
        self.max_cases = max_cases
        self.logger = logging.getLogger('doj_scraper')
        self.metadata_generator = MetadataGenerator()
        
        # Initialize Azure Blob Storage if configured
        self.blob_storage_manager = None
        self.logger.info(f"Checking Azure configuration: storage={self.config.get('storage', {})}")
        self.logger.info(f"Storage provider: {self.config.get('storage', {}).get('provider')}")
        
        if self.config.get('storage', {}).get('provider') == 'azure':
            try:
                connection_string = self.config['storage']['connection_string']
                container_name = self.config['storage'].get('container_name', 'doj-pdfs')
                self.blob_storage_manager = AzureBlobStorageManager(connection_string, container_name)
                self.logger.info("Azure Blob Storage initialized successfully")
            except Exception as e:
                self.logger.error(f"Failed to initialize Azure Blob Storage: {e}")
                self.blob_storage_manager = None
        else:
            self.logger.info("Azure Blob Storage not configured - provider is not 'azure'")
        
        # Initialize components
        self.fetcher = GenericFetcher(config)
        self.parser = GenericParser(config, self.blob_storage_manager)
        self.universal_parser = UniversalParser(config)
        
        # Results storage
        self.cases = []
        self.documents = []
        self.stats = {
            'total_cases': 0,
            'total_documents': 0,
            'total_related_cases': 0,
            'successful_downloads': 0,
            'failed_downloads': 0,
            'duration_seconds': 0,
            'blob_uploads_successful': 0,
            'blob_uploads_failed': 0
        }
    
    def scrape(self) -> Dict[str, Any]:
        """Main scraping method."""
        start_time = datetime.now()
        self.logger.info("Starting scraping process...")
        
        try:
            # Check if this is a custom URL (universal scraper)
            is_custom_url = self.config.get('site', {}).get('crawl_category') == 'universal'
            
            if is_custom_url:
                return self._scrape_custom_url()
            else:
                return self._scrape_doj_site()
            
        except Exception as e:
            self.logger.error(f"Error during scraping: {e}")
            return self._create_error_result(str(e))
    
    def _scrape_custom_url(self) -> Dict[str, Any]:
        """Scrape a custom URL using universal parser."""
        self.logger.info("Using universal parser for custom URL")
        
        try:
            # Get the URL to scrape
            url = self.config['site']['source_url']
            if url == "{USER_URL}":
                self.logger.error("URL placeholder not replaced")
                return self._create_error_result("URL placeholder not replaced")
            
            # Check if this is Stanford FCPA website
            if 'fcpa.stanford.edu' in url:
                return self._scrape_stanford_fcpa(url)
            
            # Check if we should crawl internally
            should_crawl = self.config.get('extraction', {}).get('crawl_internally', False)
            
            if should_crawl:
                # Use crawling mode
                self.logger.info(f"Starting internal crawl of: {url}")
                result = self.universal_parser.crawl_website(url)
            else:
                # Single page mode
                self.logger.info(f"Fetching single page: {url}")
                response = self.fetcher.session.get(url, timeout=30)
                response.raise_for_status()
                
                result = self.universal_parser.parse_any_page(url, response.text)
            
            # Add metadata
            result['metadata'] = {
                'scraped_at': datetime.now().isoformat(),
                'source_url': url,
                'site_name': self.config['site']['name'],
                'parser_type': 'universal_crawler',
                'total_pages': len(result.get('pages', [result])),
                'crawl_depth': self.config['site'].get('crawl_depth', 3),
                'max_pages': self.config.get('extraction', {}).get('max_pages', 10),
                'processing_time_seconds': 0
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error during custom URL scraping: {e}")
            return self._create_error_result(str(e))
    
    def _scrape_stanford_fcpa(self, url: str) -> Dict[str, Any]:
        """Specialized scraper for Stanford FCPA website."""
        self.logger.info("Using specialized Stanford FCPA scraper")
        
        try:
            # Step 1: Fetch the main page and extract case data from table
            response = self.fetcher.session.get(url, timeout=30)
            response.raise_for_status()
            
            # Parse the main page
            main_page_data = self.universal_parser.parse_any_page(url, response.text)
            
            # Extract case data from structured data
            cases = []
            case_details = []
            
            if 'structured_data' in main_page_data and 'case_data' in main_page_data['structured_data']:
                cases = main_page_data['structured_data']['case_data']
                self.logger.info(f"Found {len(cases)} cases in table")
                
                # Step 2: Fetch detailed information for each case
                for i, case in enumerate(cases[:10]):  # Limit to first 10 cases for testing
                    if case.get('case_url'):
                        self.logger.info(f"Fetching details for case {i+1}/{len(cases)}: {case.get('caption', 'Unknown')}")
                        
                        # Fetch case details
                        case_detail = self.universal_parser.fetch_case_details(case['case_url'])
                        
                        # Combine table data with detailed data
                        combined_case = {**case, **case_detail}
                        case_details.append(combined_case)
                        
                        # Add delay to be respectful
                        time.sleep(2)
            
            # Step 3: Create final result
            result = {
                'metadata': {
                    'scraped_at': datetime.now().isoformat(),
                    'source_url': url,
                    'site_name': 'Stanford FCPA Clearinghouse',
                    'parser_type': 'stanford_fcpa_specialized',
                    'total_cases_found': len(cases),
                    'total_cases_with_details': len(case_details),
                    'processing_time_seconds': 0
                },
                'main_page': main_page_data,
                'cases': case_details,
                'summary': {
                    'total_cases': len(cases),
                    'total_case_details': len(case_details),
                    'total_documents': sum(len(case.get('documents', [])) for case in case_details),
                    'total_defendants': sum(len(case.get('defendants', [])) for case in case_details)
                }
            }
            
            self.logger.info(f"Successfully scraped Stanford FCPA: {len(case_details)} cases with details")
            return result
            
        except Exception as e:
            self.logger.error(f"Error during Stanford FCPA scraping: {e}")
            return self._create_error_result(str(e))
    
    def _scrape_doj_site(self) -> Dict[str, Any]:
        """Scrape DOJ site using specific parser."""
        self.logger.info("Using DOJ-specific parser")
        
        start_time = datetime.now()
        
        try:
            # Step 1: Get case links
            case_links = self.fetcher.get_case_links(self.max_cases)
            
            if not case_links:
                self.logger.warning("No case links found. Trying fallback method...")
                # Try fallback method - extract from text
                case_links = self.fetcher.extract_case_data_from_text("")
            
            self.logger.info(f"Found {len(case_links)} cases to process")
            
            # Step 2: Process each case
            for i, case_link in enumerate(case_links, 1):
                self.logger.info(f"Processing case {i}/{len(case_links)}: {case_link.get('title', 'Unknown')}")
                
                case_data = self.process_case(case_link)
                if case_data:
                    self.cases.append(case_data)
                    
                    # Extract documents from case
                    if 'documents' in case_data:
                        self.documents.extend(case_data['documents'])
                    
                    # Update statistics
                    self.stats['total_cases'] += 1
                    self.stats['total_documents'] += len(case_data.get('documents', []))
                    self.stats['total_related_cases'] += len(case_data.get('related_cases', []))
                
                # Progress update
                if i % 10 == 0:
                    self.logger.info(f"Progress: {i}/{len(case_links)} cases processed")
            
            # Step 3: Generate final results
            duration = (datetime.now() - start_time).total_seconds()
            self.stats['duration_seconds'] = int(duration)
            
            # Update metadata generator stats
            self.metadata_generator.update_stats(**self.stats)
            
            # Generate enhanced metadata
            metadata = self.metadata_generator.generate_metadata(self.config)
            
            # Create final output
            result = {
                'metadata': metadata,
                'cases': self.cases,
                'documents': self.documents
            }
            
            # Debug logging for documents
            self.logger.info(f"Final documents count: {len(self.documents)}")
            for i, doc in enumerate(self.documents):
                self.logger.info(f"Document {i+1}: {doc.get('title', 'Unknown')}")
                self.logger.info(f"  - Has blob_url: {bool(doc.get('blob_url'))}")
                self.logger.info(f"  - Has blob_id: {bool(doc.get('blob_id'))}")
                self.logger.info(f"  - Has upload_status: {bool(doc.get('upload_status'))}")
                if doc.get('blob_url'):
                    self.logger.info(f"  - Blob URL: {doc.get('blob_url')}")
            
            self.logger.info("Scraping completed successfully!")
            self.logger.info(f"Total cases: {self.stats['total_cases']}")
            self.logger.info(f"Total documents: {self.stats['total_documents']}")
            self.logger.info(f"Total related cases: {self.stats['total_related_cases']}")
            self.logger.info(f"Duration: {self.stats['duration_seconds']} seconds")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error during DOJ scraping: {e}")
            return self._create_error_result(str(e))
    
    def process_case(self, case_link: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a single case."""
        try:
            url = case_link.get('url', '')
            if not url:
                return None
            
            # Fetch case page
            response = self.fetcher.session.get(url, timeout=30)
            response.raise_for_status()
            
            # Parse case page
            case_data = self.parser.parse_case_page(url, response.text)
            
            if case_data:
                self.logger.info(f"Successfully parsed case: {case_data.get('title', 'Unknown')}")
                return case_data
            else:
                self.logger.warning(f"Failed to parse case page: {url}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error processing case {url}: {e}")
            return None
    
    def save_results(self, result: Dict[str, Any], output_file: str) -> str:
        """Save results to JSON file."""
        try:
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            # Save to file
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Results saved to: {output_file}")
            return output_file
            
        except Exception as e:
            self.logger.error(f"Error saving results: {e}")
            raise
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get scraping statistics."""
        return self.stats.copy()
    
    def _detect_content_type(self, page_data: Dict[str, Any]) -> str:
        """Detect the type of content on the page."""
        content = page_data.get('content', {})
        structured = page_data.get('structured_data', {})
        social = page_data.get('social_data', {})
        
        # Check for social media content
        if social.get('hashtags') or social.get('mentions'):
            return 'social_media'
        
        # Check for e-commerce content
        if structured.get('cards') and any('price' in str(card).lower() for card in structured['cards']):
            return 'ecommerce'
        
        # Check for academic/legal content
        if any(word in str(content).lower() for word in ['case', 'docket', 'filing', 'legal']):
            return 'legal'
        
        # Check for news content
        if content.get('headings') and len(content['headings']) > 3:
            return 'news'
        
        # Check for data/tables
        if structured.get('tables') or content.get('tables'):
            return 'data'
        
        return 'general'
    
    def _create_error_result(self, error: str) -> Dict[str, Any]:
        """Create a result object for errors."""
        return {
            'metadata': {
                'scraped_at': datetime.now().isoformat() + "Z",
                'error': error,
                'success': False
            },
            'pages': [],
            'cases': [],
            'documents': [],
            'summary': {
                'error': error,
                'success': False
            }
        } 