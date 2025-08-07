import json
import pandas as pd
from datetime import datetime
import re
from typing import Dict, Any, List
import logging
from collections import Counter
import os
import numpy as np

class DataProcessor:
    """Data processor for scraped case data."""
    
    def __init__(self, data: Dict[str, Any] = None):
        self.data = data
        self.logger = logging.getLogger('doj_scraper')
    
    def process_doj_data(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Process DOJ-specific data."""
        self.logger.info("Processing DOJ data...")
        
        try:
            # Convert cases to DataFrame
            cases_df = pd.DataFrame(result.get('cases', []))
            documents_df = pd.DataFrame(result.get('documents', []))
            
            # Generate analytics
            analytics = self.generate_analytics(cases_df, documents_df)
            
            # Create processed data structure
            processed_data = {
                'metadata': result.get('metadata', {}),
                'analytics': analytics,
                'summary': self.generate_summary(cases_df, documents_df)
            }
            
            self.logger.info("DOJ data processing completed successfully!")
            return processed_data
            
        except Exception as e:
            self.logger.error(f"Error processing DOJ data: {e}")
            return {'error': str(e)}
    
    def process_universal_data(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Process universal data from custom URL scraper."""
        self.logger.info("Processing universal data...")
        
        try:
            pages = result.get('pages', [])
            if not pages:
                return {'error': 'No pages found in result'}
            
            page_data = pages[0]  # For single page scraping
            
            # Extract analytics
            analytics = {
                'content_analysis': self._analyze_content(page_data),
                'link_analysis': self._analyze_links(page_data),
                'entity_analysis': self._analyze_entities(page_data),
                'social_analysis': self._analyze_social_data(page_data),
                'structure_analysis': self._analyze_structure(page_data)
            }
            
            # Generate insights
            insights = self._generate_insights(page_data, analytics)
            
            # Create processed data structure
            processed_data = {
                'metadata': result.get('metadata', {}),
                'page_data': {
                    'title': page_data.get('title', ''),
                    'url': page_data.get('url', ''),
                    'content_type': result.get('summary', {}).get('content_type', 'unknown'),
                    'word_count': page_data.get('analytics', {}).get('word_count', 0),
                    'link_count': page_data.get('analytics', {}).get('link_count', 0),
                    'image_count': page_data.get('analytics', {}).get('image_count', 0)
                },
                'analytics': analytics,
                'insights': insights,
                'summary': self._generate_universal_summary(page_data, analytics)
            }
            
            self.logger.info("Universal data processing completed successfully!")
            return processed_data
            
        except Exception as e:
            self.logger.error(f"Error processing universal data: {e}")
            return {'error': str(e)}
    
    def _analyze_content(self, page_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze page content."""
        content = page_data.get('content', {})
        text = content.get('text', '')
        paragraphs = content.get('paragraphs', [])
        headings = content.get('headings', [])
        
        return {
            'total_words': len(text.split()),
            'total_characters': len(text),
            'paragraph_count': len(paragraphs),
            'heading_count': len(headings),
            'average_paragraph_length': np.mean([len(p.split()) for p in paragraphs]) if paragraphs else 0,
            'content_density': len(text.split()) / max(len(text), 1),
            'readability_score': self._calculate_readability(text)
        }
    
    def _analyze_links(self, page_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze page links."""
        links = page_data.get('links', [])
        
        if not links:
            return {'total_links': 0}
        
        link_types = {}
        external_links = 0
        internal_links = 0
        
        for link in links:
            link_type = link.get('type', 'unknown')
            link_types[link_type] = link_types.get(link_type, 0) + 1
            
            # Count external vs internal links
            url = link.get('url', '')
            if url.startswith('http'):
                external_links += 1
            else:
                internal_links += 1
        
        return {
            'total_links': len(links),
            'link_types': link_types,
            'external_links': external_links,
            'internal_links': internal_links,
            'most_common_link_type': max(link_types.items(), key=lambda x: x[1])[0] if link_types else 'none'
        }
    
    def _analyze_entities(self, page_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze extracted entities."""
        entities = page_data.get('entities', {})
        
        return {
            'emails_found': len(entities.get('emails', [])),
            'phone_numbers_found': len(entities.get('phone_numbers', [])),
            'urls_found': len(entities.get('urls', [])),
            'dates_found': len(entities.get('dates', [])),
            'numbers_found': len(entities.get('numbers', [])),
            'total_entities': sum(len(v) for v in entities.values())
        }
    
    def _analyze_social_data(self, page_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze social media data."""
        social_data = page_data.get('social_data', {})
        
        return {
            'hashtags_found': len(social_data.get('hashtags', [])),
            'mentions_found': len(social_data.get('mentions', [])),
            'likes_found': len(social_data.get('likes', [])),
            'shares_found': len(social_data.get('shares', [])),
            'is_social_media': len(social_data.get('hashtags', [])) > 0 or len(social_data.get('mentions', [])) > 0
        }
    
    def _analyze_structure(self, page_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze page structure."""
        structured_data = page_data.get('structured_data', {})
        analytics = page_data.get('analytics', {})
        
        # Count entity pages from tables
        total_entity_pages = 0
        for table in structured_data.get('tables', []):
            total_entity_pages += len(table.get('entity_pages', []))
        
        return {
            'tables_found': len(structured_data.get('tables', [])),
            'forms_found': len(structured_data.get('forms', [])),
            'lists_found': len(structured_data.get('lists', [])),
            'cards_found': len(structured_data.get('cards', [])),
            'table_count': analytics.get('table_count', 0),
            'form_count': analytics.get('form_count', 0),
            'list_count': analytics.get('list_count', 0),
            'entity_pages_found': total_entity_pages,
            'is_data_heavy': analytics.get('table_count', 0) > 0 or len(structured_data.get('tables', [])) > 0,
            'has_interactive_tables': total_entity_pages > 0
        }
    
    def _calculate_readability(self, text: str) -> float:
        """Calculate a simple readability score."""
        if not text:
            return 0
        
        sentences = text.split('.')
        words = text.split()
        
        if not sentences or not words:
            return 0
        
        avg_sentence_length = len(words) / len(sentences)
        avg_word_length = sum(len(word) for word in words) / len(words)
        
        # Simple Flesch-like score (higher = easier to read)
        readability = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_word_length)
        return max(0, min(100, readability))
    
    def _generate_insights(self, page_data: Dict[str, Any], analytics: Dict[str, Any]) -> List[str]:
        """Generate insights about the page."""
        insights = []
        
        # Content insights
        content_analysis = analytics.get('content_analysis', {})
        if content_analysis.get('total_words', 0) > 1000:
            insights.append("Content-rich page with substantial text")
        elif content_analysis.get('total_words', 0) < 100:
            insights.append("Minimal text content")
        
        # Social media insights
        social_analysis = analytics.get('social_analysis', {})
        if social_analysis.get('is_social_media', False):
            insights.append("Contains social media elements (hashtags, mentions)")
        
        # Structure insights
        structure_analysis = analytics.get('structure_analysis', {})
        if structure_analysis.get('is_data_heavy', False):
            insights.append("Data-heavy page with tables and structured content")
        
        # Interactive table insights
        if structure_analysis.get('has_interactive_tables', False):
            entity_pages_count = structure_analysis.get('entity_pages_found', 0)
            insights.append(f"Interactive tables detected with {entity_pages_count} entity pages extracted")
        
        # Link insights
        link_analysis = analytics.get('link_analysis', {})
        if link_analysis.get('total_links', 0) > 20:
            insights.append("Link-rich page with extensive navigation")
        
        # Entity insights
        entity_analysis = analytics.get('entity_analysis', {})
        if entity_analysis.get('emails_found', 0) > 0:
            insights.append("Contains contact information (emails)")
        if entity_analysis.get('phone_numbers_found', 0) > 0:
            insights.append("Contains phone numbers")
        
        return insights
    
    def _generate_universal_summary(self, page_data: Dict[str, Any], analytics: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary for universal data."""
        content_analysis = analytics.get('content_analysis', {})
        link_analysis = analytics.get('link_analysis', {})
        entity_analysis = analytics.get('entity_analysis', {})
        structure_analysis = analytics.get('structure_analysis', {})
        
        return {
            'page_type': self._determine_page_type(analytics),
            'content_quality': self._assess_content_quality(content_analysis),
            'interactivity_level': self._assess_interactivity(link_analysis, structure_analysis),
            'information_density': self._assess_information_density(content_analysis, entity_analysis),
            'technical_complexity': self._assess_technical_complexity(structure_analysis)
        }
    
    def _determine_page_type(self, analytics: Dict[str, Any]) -> str:
        """Determine the type of page based on analytics."""
        social_analysis = analytics.get('social_analysis', {})
        structure_analysis = analytics.get('structure_analysis', {})
        link_analysis = analytics.get('link_analysis', {})
        
        if social_analysis.get('is_social_media', False):
            return 'social_media'
        elif structure_analysis.get('is_data_heavy', False):
            return 'data_page'
        elif link_analysis.get('total_links', 0) > 50:
            return 'directory'
        elif structure_analysis.get('forms_found', 0) > 0:
            return 'form_page'
        else:
            return 'content_page'
    
    def _assess_content_quality(self, content_analysis: Dict[str, Any]) -> str:
        """Assess the quality of content."""
        word_count = content_analysis.get('total_words', 0)
        readability = content_analysis.get('readability_score', 0)
        
        if word_count > 2000 and readability > 60:
            return 'high'
        elif word_count > 500 and readability > 40:
            return 'medium'
        else:
            return 'low'
    
    def _assess_interactivity(self, link_analysis: Dict[str, Any], structure_analysis: Dict[str, Any]) -> str:
        """Assess the level of interactivity."""
        total_links = link_analysis.get('total_links', 0)
        forms_found = structure_analysis.get('forms_found', 0)
        
        if forms_found > 0 or total_links > 30:
            return 'high'
        elif total_links > 10:
            return 'medium'
        else:
            return 'low'
    
    def _assess_information_density(self, content_analysis: Dict[str, Any], entity_analysis: Dict[str, Any]) -> str:
        """Assess the density of information."""
        total_entities = entity_analysis.get('total_entities', 0)
        word_count = content_analysis.get('total_words', 0)
        
        if word_count == 0:
            return 'unknown'
        
        entity_density = total_entities / word_count
        
        if entity_density > 0.1:
            return 'high'
        elif entity_density > 0.05:
            return 'medium'
        else:
            return 'low'
    
    def _assess_technical_complexity(self, structure_analysis: Dict[str, Any]) -> str:
        """Assess the technical complexity of the page."""
        tables = structure_analysis.get('tables_found', 0)
        forms = structure_analysis.get('forms_found', 0)
        cards = structure_analysis.get('cards_found', 0)
        
        complexity_score = tables + forms + cards
        
        if complexity_score > 5:
            return 'high'
        elif complexity_score > 2:
            return 'medium'
        else:
            return 'low'
    
    def process_data(self) -> Dict[str, Any]:
        """Process the scraped data and generate insights."""
        self.logger.info("Starting data processing...")
        
        try:
            # Create DataFrames
            cases_df = self.create_cases_dataframe()
            documents_df = self.create_documents_dataframe()
            
            # Generate analytics
            analytics = self.generate_analytics(cases_df, documents_df)
            
            # Generate insights
            insights = self.generate_insights(cases_df, documents_df)
            
            # Create processed output
            processed_data = {
                'original_data': self.data,
                'analytics': analytics,
                'insights': insights,
                'summary': self.generate_summary(cases_df, documents_df)
            }
            
            self.logger.info("Data processing completed successfully!")
            return processed_data
            
        except Exception as e:
            self.logger.error(f"Error in data processing: {e}")
            raise
    
    def create_cases_dataframe(self) -> pd.DataFrame:
        """Create DataFrame from cases data."""
        if 'cases' not in self.data or not self.data['cases']:
            return pd.DataFrame()
        
        df = pd.DataFrame(self.data['cases'])
        
        # Extract additional information
        df['company_name'] = df['title'].apply(self.extract_company_name)
        df['case_type'] = df['title'].apply(self.extract_case_type)
        df['year'] = pd.to_datetime(df['filing_date'], errors='coerce').dt.year
        
        return df
    
    def create_documents_dataframe(self) -> pd.DataFrame:
        """Create DataFrame from documents data."""
        if 'documents' not in self.data or not self.data['documents']:
            return pd.DataFrame()
        
        df = pd.DataFrame(self.data['documents'])
        
        # Extract file information
        df['file_extension'] = df['title'].apply(self.extract_file_extension)
        df['file_size_mb'] = df['file_size'] / (1024 * 1024) if 'file_size' in df.columns else 0
        
        return df
    
    def extract_company_name(self, title: str) -> str:
        """Extract company name from case title."""
        if pd.isna(title):
            return "Unknown"
        
        patterns = [
            r'U\.S\. v\. ([^:]+)',
            r'In re ([^,]+)',
            r'United States v\. ([^:]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, title)
            if match:
                return match.group(1).strip()
        
        return "Unknown"
    
    def extract_case_type(self, title: str) -> str:
        """Extract case type from title."""
        if pd.isna(title):
            return "Unknown"
        
        title_lower = title.lower()
        
        if 'non-prosecution' in title_lower or 'npa' in title_lower:
            return "Non-Prosecution Agreement"
        elif 'deferred' in title_lower or 'dpa' in title_lower:
            return "Deferred Prosecution Agreement"
        elif 'plea' in title_lower:
            return "Plea Agreement"
        elif 'information' in title_lower:
            return "Information"
        elif 'indictment' in title_lower:
            return "Indictment"
        else:
            return "Other"
    
    def extract_file_extension(self, filename: str) -> str:
        """Extract file extension from filename."""
        if pd.isna(filename):
            return "unknown"
        
        return filename.split('.')[-1].lower() if '.' in filename else "unknown"
    
    def convert_numpy_types(self, obj):
        """Convert numpy types to Python types for JSON serialization."""
        if isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, dict):
            return {key: self.convert_numpy_types(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self.convert_numpy_types(item) for item in obj]
        else:
            return obj
    
    def generate_analytics(self, cases_df: pd.DataFrame, documents_df: pd.DataFrame) -> Dict[str, Any]:
        """Generate analytics for the scraped data."""
        analytics = {
            'cases': self._generate_case_analytics(cases_df),
            'documents': self._generate_document_analytics(documents_df),
            'summary': self._generate_summary_analytics(cases_df, documents_df)
        }
        
        # Convert numpy types for JSON serialization
        return self.convert_numpy_types(analytics)
    
    def _generate_case_analytics(self, cases_df: pd.DataFrame) -> Dict[str, Any]:
        """Generate case-specific analytics."""
        if cases_df.empty:
            return {}
        
        return {
            'total_cases': len(cases_df),
            'unique_companies': len(cases_df['title'].str.extract(r'v\.\s*([^,]+)')[0].dropna().unique()),
            'case_type_distribution': cases_df['resolution_type'].value_counts().to_dict(),
            'year_distribution': cases_df['filing_date'].str[:4].value_counts().to_dict(),
            'component_distribution': cases_df['component'].value_counts().to_dict()
        }
    
    def _generate_document_analytics(self, documents_df: pd.DataFrame) -> Dict[str, Any]:
        """Generate document-specific analytics."""
        if documents_df.empty:
            return {}
        
        return {
            'total_documents': len(documents_df),
            'total_size_mb': documents_df['file_size'].sum() / (1024 * 1024),
            'average_size_mb': documents_df['file_size'].mean() / (1024 * 1024),
            'download_success_rate': (documents_df['download_status'] == 200).mean(),
            'file_type_distribution': documents_df['title'].str.extract(r'\.(\w+)$')[0].value_counts().to_dict()
        }
    
    def _generate_summary_analytics(self, cases_df: pd.DataFrame, documents_df: pd.DataFrame) -> Dict[str, Any]:
        """Generate summary analytics."""
        return {
            'total_cases': len(cases_df),
            'total_documents': len(documents_df),
            'processing_time': 0,  # Will be updated by main process
            'data_completeness': self._calculate_completeness(cases_df, documents_df)
        }
    
    def _calculate_completeness(self, cases_df: pd.DataFrame, documents_df: pd.DataFrame) -> float:
        """Calculate data completeness score."""
        if cases_df.empty:
            return 0
        
        # Check for missing data in key fields
        missing_data = 0
        total_fields = 0
        
        for field in ['title', 'filing_date', 'docket_number', 'component']:
            if field in cases_df.columns:
                missing_data += cases_df[field].isna().sum()
                total_fields += len(cases_df)
        
        if total_fields == 0:
            return 0
        
        completeness = 1 - (missing_data / total_fields)
        return completeness
    
    def generate_insights(self, cases_df: pd.DataFrame, documents_df: pd.DataFrame) -> List[str]:
        """Generate insights from the data."""
        insights = []
        
        if not cases_df.empty:
            # Case insights
            total_cases = len(cases_df)
            insights.append(f"Processed {total_cases} enforcement cases")
            
            # Most common case type
            if 'resolution_type' in cases_df.columns:
                most_common_type = cases_df['resolution_type'].mode().iloc[0] if not cases_df['resolution_type'].mode().empty else "Unknown"
                insights.append(f"Most common case type: {most_common_type}")
            
            # Company insights
            if 'title' in cases_df.columns:
                companies = cases_df['title'].str.extract(r'v\.\s*([^,]+)')[0].dropna()
                if not companies.empty:
                    most_common_company = companies.mode().iloc[0] if not companies.mode().empty else "Unknown"
                    insights.append(f"Most frequently mentioned company: {most_common_company}")
            
            # Year insights
            if 'filing_date' in cases_df.columns:
                years = pd.to_datetime(cases_df['filing_date'], errors='coerce').dt.year
                recent_cases = years[years >= datetime.now().year - 1].count()
                insights.append(f"Cases in the last year: {recent_cases}")
        
        if not documents_df.empty:
            # Document insights
            total_docs = len(documents_df)
            insights.append(f"Total documents: {total_docs}")
            
            # File type insights
            if 'title' in documents_df.columns:
                file_types = documents_df['title'].str.extract(r'\.(\w+)$')[0].dropna()
                if not file_types.empty:
                    most_common_type = file_types.mode().iloc[0] if not file_types.mode().empty else "Unknown"
                    insights.append(f"Most common file type: {most_common_type}")
            
            # Size insights
            if 'file_size' in documents_df.columns:
                avg_size_mb = documents_df['file_size'].mean() / (1024 * 1024)
                insights.append(f"Average document size: {avg_size_mb:.2f} MB")
            
            # Success rate insights
            if 'download_status' in documents_df.columns:
                success_rate = (documents_df['download_status'] == 200).mean() * 100
                insights.append(f"Document download success rate: {success_rate:.1f}%")
        
        return insights
    
    def generate_summary(self, cases_df: pd.DataFrame, documents_df: pd.DataFrame) -> Dict[str, Any]:
        """Generate a summary of the data."""
        summary = {
            'total_cases': len(cases_df),
            'total_documents': len(documents_df),
            'processing_time': 0  # Will be updated by main process
        }
        
        if not documents_df.empty and 'file_size' in documents_df.columns:
            summary['total_size_mb'] = documents_df['file_size'].sum() / (1024 * 1024)
            summary['average_size_mb'] = documents_df['file_size'].mean() / (1024 * 1024)
            summary['download_success_rate'] = (documents_df['download_status'] == 200).mean() * 100
        
        return summary
    
    def save_processed_data(self, output_file: str) -> str:
        """Save processed data to file."""
        try:
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(self.process_data(), f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Processed data saved to: {output_file}")
            return output_file
            
        except Exception as e:
            self.logger.error(f"Error saving processed data: {e}")
            raise
    
    def export_to_csv(self, output_dir: str) -> List[str]:
        """Export data to CSV files."""
        try:
            os.makedirs(output_dir, exist_ok=True)
            
            exported_files = []
            
            # Export cases
            if 'cases' in self.data and self.data['cases']:
                cases_file = os.path.join(output_dir, 'cases.csv')
                cases_df = self.create_cases_dataframe()
                if not cases_df.empty:
                    cases_df.to_csv(cases_file, index=False)
                    exported_files.append(cases_file)
            
            # Export documents
            if 'documents' in self.data and self.data['documents']:
                docs_file = os.path.join(output_dir, 'documents.csv')
                docs_df = self.create_documents_dataframe()
                if not docs_df.empty:
                    docs_df.to_csv(docs_file, index=False)
                    exported_files.append(docs_file)
            
            self.logger.info(f"Exported {len(exported_files)} CSV files to {output_dir}")
            return exported_files
            
        except Exception as e:
            self.logger.error(f"Error exporting to CSV: {e}")
            raise 