import socket
import hashlib
import re
from datetime import datetime
from typing import Dict, Any, List
import requests

class MetadataGenerator:
    """Enhanced metadata generator for the generic scraper."""
    
    def __init__(self):
        self.start_time = datetime.now()
        self.stats = {
            'total_cases': 0,
            'total_documents': 0,
            'total_related_cases': 0,
            'successful_downloads': 0,
            'failed_downloads': 0,
            'blob_uploads_successful': 0,
            'blob_uploads_failed': 0,
            'memory_usage_mb': 0
        }
    
    def update_stats(self, **kwargs):
        """Update scraping statistics."""
        for key, value in kwargs.items():
            if key in self.stats:
                self.stats[key] = value
    
    def increment_stats(self, **kwargs):
        """Increment scraping statistics."""
        for key, value in kwargs.items():
            if key in self.stats:
                self.stats[key] += value
    
    def generate_metadata(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate enhanced metadata matching manager's specification."""
        metadata = {
            "scraped_at_utc": self.start_time.isoformat() + "Z",
            "duration_seconds": (datetime.now() - self.start_time).total_seconds(),
            "total_cases": self.stats['total_cases'],
            "total_documents": self.stats['total_documents'],
            "source_url": config['site']['source_url'],
            "scraper_version": "2.0.0",
            "agent": {
                "hostname": socket.gethostname(),
                "ip": self.get_local_ip()
            },
            "crawl_category": config['site']['crawl_category'],
            "crawl_depth_limit": config['site']['crawl_depth'],
            "run_id": hashlib.md5(f"{self.start_time.isoformat()}".encode()).hexdigest()[:8]
        }
        
        # Add blob storage statistics if available
        if self.stats.get('blob_uploads_successful', 0) > 0 or self.stats.get('blob_uploads_failed', 0) > 0:
            metadata['blob_storage'] = {
                'uploads_successful': self.stats['blob_uploads_successful'],
                'uploads_failed': self.stats['blob_uploads_failed'],
                'provider': config.get('storage', {}).get('provider', 'azure'),
                'container_name': config.get('storage', {}).get('container_name', 'doj-pdfs')
            }
        
        return metadata
    
    def get_local_ip(self) -> str:
        """Get local IP address."""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "127.0.0.1"

class CaseEnhancer:
    """Enhanced case data processor with analytics and timeline."""
    
    @staticmethod
    def enhance_case_data(case_data: Dict[str, Any], config: Dict[str, Any], 
                         url: str, documents: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Enhance case data with comprehensive metadata and analytics."""
        if documents is None:
            documents = case_data.get('documents', [])
        
        # Extract entities and analytics
        entities = CaseEnhancer.extract_entities(case_data)
        analytics = CaseEnhancer.generate_case_analytics(case_data, documents)
        timeline = CaseEnhancer.generate_timeline(case_data)
        
        return {
            "title": case_data.get('title', ''),
            "url": url,
            "filing_date": CaseEnhancer.extract_filing_date(case_data),
            "docket_number": case_data.get('docket', ''),
            "component": case_data.get('component', ''),
            "summary": case_data.get('summary_text', ''),
            "resolution_type": CaseEnhancer.extract_resolution_type(case_data),
            "documents": CaseEnhancer.enhance_documents(documents),
            "related_cases": CaseEnhancer.enhance_related_cases(case_data.get('related_cases', [])),
            "entities": entities,
            "analytics": analytics,
            "timeline": timeline,
            "crawled_at": datetime.now().isoformat() + "Z"
        }
    
    @staticmethod
    def extract_filing_date(case_data: Dict[str, Any]) -> str:
        """Extract filing date from case data."""
        date = case_data.get('date', '')
        if not date:
            return ""
        
        # Try to parse and standardize date format
        try:
            # Handle various date formats
            date_patterns = [
                r'(\d{4}-\d{2}-\d{2})',
                r'(\w+ \d{1,2}, \d{4})',
                r'(\d{1,2}/\d{1,2}/\d{4})'
            ]
            
            for pattern in date_patterns:
                match = re.search(pattern, date)
                if match:
                    return match.group(1)
            
            return date
        except:
            return date
    
    @staticmethod
    def extract_resolution_type(case_data: Dict[str, Any]) -> str:
        """Extract resolution type from case data."""
        title = case_data.get('title', '').lower()
        summary_text = case_data.get('summary_text', '').lower()
        
        text_to_check = f"{title} {summary_text}"
        
        if 'non-prosecution' in text_to_check or 'npa' in text_to_check:
            return "Non-Prosecution Agreement"
        elif 'deferred prosecution' in text_to_check or 'dpa' in text_to_check:
            return "Deferred Prosecution Agreement"
        elif 'plea agreement' in text_to_check or 'plea' in text_to_check:
            return "Plea Agreement"
        elif 'settlement' in text_to_check:
            return "Settlement Agreement"
        elif 'judgment' in text_to_check:
            return "Judgment"
        elif 'information' in text_to_check:
            return "Information"
        else:
            return "Enforcement Action"
    
    @staticmethod
    def enhance_documents(documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Enhance document data with content analysis."""
        enhanced_docs = []
        
        for doc in documents:
            enhanced_doc = {
                "id": doc.get('id', ''),
                "title": doc.get('title', ''),
                "url": doc.get('resolved_url', ''),
                "file_size": doc.get('file_size', 0),
                "content": doc.get('content', ''),  # Full PDF content
                "content_snippet": doc.get('content_snippet', ''),  # Preview
                "page_count": doc.get('page_count', 0),
                "download_status": doc.get('download_status', 0),
                "file_type": doc.get('file_type', 'pdf'),
                "sha256": doc.get('sha256', ''),
                "extracted_at": doc.get('extracted_at', ''),
                "content_analysis": CaseEnhancer.analyze_document_content(doc.get('content', '')),
                # Azure Blob Storage information
                "blob_url": doc.get('blob_url'),
                "blob_id": doc.get('blob_id'),
                "upload_status": doc.get('upload_status'),
                "uploaded_at": doc.get('uploaded_at'),
                "upload_error": doc.get('upload_error')
            }
            enhanced_docs.append(enhanced_doc)
        
        return enhanced_docs
    
    @staticmethod
    def analyze_document_content(content: str) -> Dict[str, Any]:
        """Analyze document content for key information."""
        if not content:
            return {}
        
        analysis = {
            "word_count": len(content.split()),
            "character_count": len(content),
            "estimated_reading_time_minutes": max(1, len(content.split()) // 200),
            "key_phrases": CaseEnhancer.extract_key_phrases(content),
            "entities_mentioned": CaseEnhancer.extract_entities_from_text(content),
            "has_financial_data": any(word in content.lower() for word in ['$', 'dollar', 'million', 'billion', 'fine', 'penalty']),
            "has_legal_terms": any(word in content.lower() for word in ['court', 'judge', 'attorney', 'prosecutor', 'defendant', 'plaintiff'])
        }
        
        return analysis
    
    @staticmethod
    def extract_key_phrases(text: str) -> List[str]:
        """Extract key phrases from text."""
        # Simple key phrase extraction - in production, use NLP libraries
        words = text.lower().split()
        word_freq = {}
        
        for word in words:
            if len(word) > 4 and word.isalpha():
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Get top 10 most frequent words
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, freq in sorted_words[:10]]
    
    @staticmethod
    def extract_entities_from_text(text: str) -> Dict[str, List[str]]:
        """Extract entities from text."""
        entities = {
            "companies": [],
            "people": [],
            "locations": [],
            "dates": []
        }
        
        # Simple entity extraction patterns
        company_patterns = [
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Inc|Corp|LLC|Ltd|Company|Corporation))',
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+&?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)'
        ]
        
        for pattern in company_patterns:
            matches = re.findall(pattern, text)
            entities["companies"].extend(matches)
        
        # Remove duplicates
        for key in entities:
            entities[key] = list(set(entities[key]))
        
        return entities
    
    @staticmethod
    def enhance_related_cases(related_cases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Enhance related cases data."""
        enhanced_cases = []
        
        for case in related_cases:
            enhanced_case = {
                "title": case.get('title', ''),
                "url": case.get('url', ''),
                "docket": case.get('docket', ''),
                "relation_type": case.get('relation_type', 'peer'),
                "filing_date": CaseEnhancer.extract_date_from_case_text(case.get('title', ''))
            }
            enhanced_cases.append(enhanced_case)
        
        return enhanced_cases
    
    @staticmethod
    def extract_date_from_case_text(text: str) -> str:
        """Extract date from case text."""
        date_patterns = [
            r'\((\d{2}/\d{2}/\d{2})\)',
            r'\((\d{4}-\d{2}-\d{2})\)',
            r'(\d{1,2}/\d{1,2}/\d{4})'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        
        return ""
    
    @staticmethod
    def extract_entities(case_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract entities from case data."""
        title = case_data.get('title', '')
        summary = case_data.get('summary_text', '')
        full_text = f"{title} {summary}"
        
        return {
            "companies": CaseEnhancer.extract_companies(full_text),
            "individuals": CaseEnhancer.extract_individuals(full_text),
            "locations": CaseEnhancer.extract_locations(full_text),
            "dates": CaseEnhancer.extract_dates(full_text),
            "amounts": CaseEnhancer.extract_amounts(full_text)
        }
    
    @staticmethod
    def extract_companies(text: str) -> List[str]:
        """Extract company names from text."""
        patterns = [
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Inc|Corp|LLC|Ltd|Company|Corporation))',
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+&?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)'
        ]
        
        companies = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            companies.extend(matches)
        
        return list(set(companies))
    
    @staticmethod
    def extract_individuals(text: str) -> List[str]:
        """Extract individual names from text."""
        patterns = [
            r'([A-Z][a-z]+\s+[A-Z][a-z]+)',  # First Last
            r'([A-Z][a-z]+\s+[A-Z][a-z]+\s+[A-Z][a-z]+)'  # First Middle Last
        ]
        
        individuals = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            individuals.extend(matches)
        
        return list(set(individuals))
    
    @staticmethod
    def extract_locations(text: str) -> List[str]:
        """Extract location names from text."""
        patterns = [
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:District|Court|County|State))',
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s+[A-Z]{2})'
        ]
        
        locations = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            locations.extend(matches)
        
        return list(set(locations))
    
    @staticmethod
    def extract_dates(text: str) -> List[str]:
        """Extract dates from text."""
        patterns = [
            r'(\d{1,2}/\d{1,2}/\d{4})',
            r'(\d{4}-\d{2}-\d{2})',
            r'(\w+ \d{1,2}, \d{4})'
        ]
        
        dates = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            dates.extend(matches)
        
        return list(set(dates))
    
    @staticmethod
    def extract_amounts(text: str) -> List[str]:
        """Extract monetary amounts from text."""
        patterns = [
            r'(\$\d+(?:,\d{3})*(?:\.\d{2})?)',
            r'(\d+(?:,\d{3})*(?:\.\d{2})?\s+(?:million|billion|thousand))',
            r'(\d+(?:,\d{3})*(?:\.\d{2})?\s+dollars?)'
        ]
        
        amounts = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            amounts.extend(matches)
        
        return list(set(amounts))
    
    @staticmethod
    def generate_case_analytics(case_data: Dict[str, Any], documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate analytics for the case."""
        analytics = {
            "document_count": len(documents),
            "total_document_size": sum(doc.get('file_size', 0) for doc in documents),
            "total_pages": sum(doc.get('page_count', 0) for doc in documents),
            "successful_downloads": len([doc for doc in documents if doc.get('download_status') == 200]),
            "failed_downloads": len([doc for doc in documents if doc.get('download_status') != 200]),
            "related_cases_count": len(case_data.get('related_cases', [])),
            "word_count": len(case_data.get('summary_text', '').split()),
            "has_financial_data": any(word in case_data.get('summary_text', '').lower() 
                                    for word in ['$', 'dollar', 'million', 'billion', 'fine', 'penalty']),
            "complexity_score": CaseEnhancer.calculate_complexity_score(case_data, documents)
        }
        
        return analytics
    
    @staticmethod
    def calculate_complexity_score(case_data: Dict[str, Any], documents: List[Dict[str, Any]]) -> int:
        """Calculate case complexity score."""
        score = 0
        
        # Document complexity
        score += len(documents) * 2
        score += sum(doc.get('page_count', 0) for doc in documents)
        
        # Text complexity
        summary_length = len(case_data.get('summary_text', ''))
        score += summary_length // 100
        
        # Related cases complexity
        score += len(case_data.get('related_cases', [])) * 3
        
        # Financial data complexity
        if any(word in case_data.get('summary_text', '').lower() 
               for word in ['$', 'dollar', 'million', 'billion']):
            score += 10
        
        return min(score, 100)  # Cap at 100
    
    @staticmethod
    def generate_timeline(case_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate timeline of case events."""
        timeline = []
        
        # Add filing date
        filing_date = CaseEnhancer.extract_filing_date(case_data)
        if filing_date:
            timeline.append({
                "date": filing_date,
                "event": "Case Filed",
                "description": f"Case filed in {case_data.get('component', 'Unknown Court')}",
                "type": "filing"
            })
        
        # Add document events
        documents = case_data.get('documents', [])
        for doc in documents:
            if doc.get('download_status') == 200:
                timeline.append({
                    "date": doc.get('extracted_at', ''),
                    "event": f"Document: {doc.get('title', 'Unknown')}",
                    "description": f"Document processed ({doc.get('page_count', 0)} pages)",
                    "type": "document"
                })
        
        # Sort by date
        timeline.sort(key=lambda x: x.get('date', ''))
        
        return timeline 