import requests
import PyPDF2
import io
import os
import logging
import hashlib
from datetime import datetime
from urllib.parse import urljoin, urlparse
import re
from typing import Dict, Any, Optional, List
from .blob_storage import AzureBlobStorageManager

class DocumentTracker:
    """Track document downloads and metadata with Azure Blob Storage integration."""
    
    def __init__(self, blob_storage_manager: Optional[AzureBlobStorageManager] = None):
        self.documents = []
        self.document_counter = 0
        self.blob_storage_manager = blob_storage_manager
        self.logger = logging.getLogger('doj_scraper')
    
    def track_document(self, document_data: Dict[str, Any], case_url: str) -> Dict[str, Any]:
        """Track a document with comprehensive metadata and Azure Blob Storage upload."""
        self.document_counter += 1
        doc_id = f"doc_{hashlib.md5(document_data.get('name', '').encode()).hexdigest()[:8]}"
        
        start_time = datetime.now()
        
        # Download with tracking
        download_result = self.download_with_tracking(document_data['url'])
        
        # Initialize result with basic metadata
        result = {
            "id": doc_id,
            "title": document_data.get('name', ''),
            "link_text": document_data.get('link_text', ''),
            "link_html": document_data.get('link_html', ''),
            "raw_href": document_data.get('raw_href', ''),
            "resolved_url": download_result.get('resolved_url', document_data['url']),
            "parent_case_url": case_url,
            "file_type": document_data.get('file_type', 'pdf'),
            "file_size": download_result.get('file_size', 0),
            "content_type": download_result.get('content_type', 'application/pdf'),
            "download_status": download_result.get('status_code', 200),
            "download_started_at": start_time.isoformat() + "Z",
            "download_finished_at": datetime.now().isoformat() + "Z",
            "redirect_chain": download_result.get('redirect_chain', []),
            "page_count": download_result.get('page_count', 0),
            "ocr_performed": False,
            "sha256": download_result.get('sha256', ''),
            "embedding_id": None,
            "extracted_at": datetime.now().isoformat() + "Z"
        }
        
        # Upload to Azure Blob Storage if available
        if self.blob_storage_manager and download_result.get('status_code') == 200:
            try:
                # Generate blob path
                case_id = self._extract_case_id_from_url(case_url)
                blob_path = self.blob_storage_manager.generate_blob_path(case_id, doc_id, document_data.get('name', ''))
                
                # Upload PDF content to blob storage
                upload_result = self.blob_storage_manager.upload_pdf(
                    download_result.get('content', b''),
                    blob_path,
                    metadata={
                        'case_url': case_url,
                        'document_title': document_data.get('name', ''),
                        'doc_id': doc_id
                    }
                )
                
                # Add blob storage information to result
                if upload_result.get('status') == 'success':
                    result.update({
                        'blob_url': upload_result.get('blob_url'),
                        'blob_id': upload_result.get('blob_id'),
                        'uploaded_at': upload_result.get('uploaded_at'),
                        'upload_status': 'success'
                    })
                    self.logger.info(f"Successfully uploaded PDF to blob storage: {upload_result.get('blob_url')}")
                else:
                    result.update({
                        'blob_url': None,
                        'blob_id': blob_path,
                        'upload_status': 'failed',
                        'upload_error': upload_result.get('error', 'Unknown error')
                    })
                    self.logger.error(f"Failed to upload PDF to blob storage: {upload_result.get('error')}")
                    
            except Exception as e:
                self.logger.error(f"Error uploading to blob storage: {e}")
                result.update({
                    'blob_url': None,
                    'blob_id': None,
                    'upload_status': 'failed',
                    'upload_error': str(e)
                })
        else:
            # No blob storage available or download failed
            result.update({
                'blob_url': None,
                'blob_id': None,
                'upload_status': 'not_attempted',
                'upload_error': 'Blob storage not configured or download failed'
            })
        
        return result
    
    def _extract_case_id_from_url(self, case_url: str) -> str:
        """Extract case ID from case URL for blob path organization."""
        try:
            # Extract case identifier from URL
            # Example: https://www.justice.gov/criminal/fraud/fcpa/cases/abb-ltd
            # Extract: abb-ltd
            url_parts = case_url.rstrip('/').split('/')
            case_id = url_parts[-1] if url_parts else 'unknown'
            return f"case_{case_id}"
        except Exception:
            return "case_unknown"
    
    def download_with_tracking(self, url: str) -> Dict[str, Any]:
        """Download document with comprehensive tracking."""
        logger = logging.getLogger('doj_scraper')
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'application/pdf,application/octet-stream,*/*',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
            
            response = requests.get(url, headers=headers, timeout=30, stream=True, allow_redirects=True)
            response.raise_for_status()
            
            content = response.content
            file_size = len(content)
            
            # Calculate SHA256
            sha256 = hashlib.sha256(content).hexdigest()
            
            # Extract page count only (no text content for blob storage)
            page_count = self.extract_page_count(content)
            
            # Track redirects
            redirect_chain = [url]
            if response.history:
                redirect_chain.extend([resp.url for resp in response.history])
            
            return {
                'status_code': response.status_code,
                'resolved_url': response.url,
                'file_size': file_size,
                'content_type': response.headers.get('content-type', 'application/pdf'),
                'redirect_chain': redirect_chain,
                'sha256': sha256,
                'content': content,  # Keep content for blob upload
                'page_count': page_count
            }
            
        except Exception as e:
            logger.error(f"Failed to download document {url}: {e}")
            return {
                'status_code': 500,
                'resolved_url': url,
                'file_size': 0,
                'content_type': 'application/pdf',
                'redirect_chain': [url],
                'sha256': '',
                'content': b'',
                'page_count': 0
            }
    
    def extract_page_count(self, content: bytes) -> int:
        """Extract page count from PDF content."""
        try:
            pdf_file = io.BytesIO(content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            return len(pdf_reader.pages)
        except Exception as e:
            self.logger.warning(f"Failed to extract page count from PDF content: {e}")
            return 0
    
    def extract_text_snippet(self, content: bytes) -> str:
        """Extract text snippet from PDF content."""
        try:
            pdf_file = io.BytesIO(content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            if len(pdf_reader.pages) == 0:
                return ""
            
            # Extract text from first page
            first_page = pdf_reader.pages[0]
            text = first_page.extract_text()
            
            # Return first 200 characters
            return text[:200] + "..." if len(text) > 200 else text
            
        except Exception:
            return ""
    
    def generate_blob_path(self, document_data: Dict[str, Any], doc_id: str) -> str:
        """Generate blob storage path for document."""
        # For now, return a local path. In production, this would be cloud storage
        return f"local://documents/{doc_id}/{document_data.get('name', 'document.pdf')}"

def process_pdf_document(url: str, name: str, case_url: str, blob_storage_manager: Optional[AzureBlobStorageManager] = None) -> Optional[Dict[str, Any]]:
    """Process PDF document with enhanced tracking and Azure Blob Storage upload."""
    logger = logging.getLogger('doj_scraper')
    
    try:
        tracker = DocumentTracker(blob_storage_manager)
        
        document_data = {
            'name': name,
            'url': url,
            'link_text': name,
            'link_html': f'<a href="{url}">{name}</a>',
            'raw_href': url,
            'file_type': 'pdf'
        }
        
        tracked_document = tracker.track_document(document_data, case_url)
        
        if tracked_document['download_status'] == 200:
            logger.info(f"Successfully processed PDF: {name} ({tracked_document['file_size']} bytes, {tracked_document['page_count']} pages)")
            if tracked_document.get('upload_status') == 'success':
                logger.info(f"Successfully uploaded to blob storage: {tracked_document.get('blob_url')}")
            return tracked_document
        else:
            logger.warning(f"Failed to download PDF: {name} (status: {tracked_document['download_status']})")
            return None
            
    except Exception as e:
        logger.error(f"Error processing PDF {url}: {e}")
        return None

def download_pdf(url: str, timeout: int = 30) -> Optional[bytes]:
    """Download PDF file from URL."""
    logger = logging.getLogger('doj_scraper')
    
    try:
        if not url.startswith('http'):
            url = urljoin('https://www.justice.gov', url)
        
        logger.debug(f"Downloading PDF from: {url}")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/pdf,application/octet-stream,*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        
        response = requests.get(url, headers=headers, timeout=timeout, stream=True)
        response.raise_for_status()
        
        content_type = response.headers.get('content-type', '').lower()
        if 'pdf' not in content_type and not url.lower().endswith('.pdf'):
            logger.warning(f"URL does not appear to be a PDF: {url} (content-type: {content_type})")
            return None
        
        pdf_content = response.content
        if len(pdf_content) < 100:
            logger.warning(f"Downloaded content too small to be a PDF: {url}")
            return None
        
        logger.info(f"Successfully downloaded PDF: {url} ({len(pdf_content)} bytes)")
        return pdf_content
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to download PDF {url}: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error downloading PDF {url}: {e}")
        return None

def extract_text_from_pdf(pdf_content: bytes) -> Optional[str]:
    """Extract text content from PDF bytes."""
    logger = logging.getLogger('doj_scraper')
    
    try:
        pdf_file = io.BytesIO(pdf_content)
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        
        if len(pdf_reader.pages) == 0:
            logger.warning("PDF has no pages")
            return None
        
        text_content = ""
        for page_num, page in enumerate(pdf_reader.pages):
            try:
                page_text = page.extract_text()
                if page_text:
                    text_content += page_text + "\n"
            except Exception as e:
                logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")
                continue
        
        if not text_content.strip():
            logger.warning("No text content extracted from PDF")
            return None
        
        text_content = text_content.strip()
        text_content = re.sub(r'\s+', ' ', text_content)
        
        logger.info(f"Successfully extracted {len(text_content)} characters from PDF")
        return text_content
        
    except PyPDF2.PdfReadError as e:
        logger.error(f"PDF read error: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error extracting text from PDF: {e}")
        return None

def get_pdf_filename_from_url(url: str) -> str:
    """Extract filename from PDF URL."""
    parsed_url = urlparse(url)
    filename = os.path.basename(parsed_url.path)
    if not filename or not filename.lower().endswith('.pdf'):
        filename = 'document.pdf'
    return filename 