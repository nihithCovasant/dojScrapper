import os
import logging
import hashlib
from datetime import datetime
from typing import Dict, Any, Optional, List
from azure.storage.blob import BlobServiceClient, BlobClient, ContainerClient
from azure.core.exceptions import AzureError
import io

class AzureBlobStorageManager:
    """Manages Azure Blob Storage operations for PDF documents."""
    
    def __init__(self, connection_string: str, container_name: str = "doj-pdfs"):
        self.connection_string = connection_string
        self.container_name = container_name
        self.logger = logging.getLogger('doj_scraper')
        
        # Initialize blob service client
        try:
            self.blob_service_client = BlobServiceClient.from_connection_string(connection_string)
            self.container_client = self.blob_service_client.get_container_client(container_name)
            
            # Ensure container exists
            self._ensure_container_exists()
            
            self.logger.info(f"Azure Blob Storage initialized for container: {container_name}")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Azure Blob Storage: {e}")
            raise
    
    def _ensure_container_exists(self):
        """Ensure the blob container exists."""
        try:
            # Check if container exists
            container_properties = self.container_client.get_container_properties()
            self.logger.info(f"Container '{self.container_name}' exists")
        except AzureError:
            # Container doesn't exist, create it
            self.container_client.create_container()
            self.logger.info(f"Created container '{self.container_name}'")
    
    def upload_pdf(self, pdf_content: bytes, blob_path: str, metadata: Dict[str, str] = None) -> Dict[str, Any]:
        """Upload PDF content to Azure Blob Storage."""
        try:
            # Create blob client
            blob_client = self.container_client.get_blob_client(blob_path)
            
            # Prepare metadata
            upload_metadata = {
                'uploaded_at': datetime.now().isoformat() + "Z",
                'content_type': 'application/pdf',
                'file_size': str(len(pdf_content)),
                'sha256': hashlib.sha256(pdf_content).hexdigest()
            }
            
            # Add custom metadata if provided
            if metadata:
                upload_metadata.update(metadata)
            
            # Upload blob
            blob_client.upload_blob(
                pdf_content,
                overwrite=True,
                metadata=upload_metadata,
                content_settings=None
            )
            
            # Get blob URL
            blob_url = blob_client.url
            
            self.logger.info(f"Successfully uploaded PDF to: {blob_url}")
            
            return {
                'blob_url': blob_url,
                'blob_id': blob_path,
                'file_size': len(pdf_content),
                'sha256': upload_metadata['sha256'],
                'uploaded_at': upload_metadata['uploaded_at'],
                'status': 'success'
            }
            
        except Exception as e:
            self.logger.error(f"Failed to upload PDF to {blob_path}: {e}")
            return {
                'blob_url': None,
                'blob_id': blob_path,
                'file_size': len(pdf_content),
                'sha256': hashlib.sha256(pdf_content).hexdigest(),
                'uploaded_at': datetime.now().isoformat() + "Z",
                'status': 'failed',
                'error': str(e)
            }
    
    def download_pdf(self, blob_path: str) -> Optional[bytes]:
        """Download PDF content from Azure Blob Storage."""
        try:
            blob_client = self.container_client.get_blob_client(blob_path)
            pdf_content = blob_client.download_blob().readall()
            self.logger.info(f"Successfully downloaded PDF from: {blob_path}")
            return pdf_content
            
        except Exception as e:
            self.logger.error(f"Failed to download PDF from {blob_path}: {e}")
            return None
    
    def delete_pdf(self, blob_path: str) -> bool:
        """Delete PDF from Azure Blob Storage."""
        try:
            blob_client = self.container_client.get_blob_client(blob_path)
            blob_client.delete_blob()
            self.logger.info(f"Successfully deleted PDF: {blob_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to delete PDF {blob_path}: {e}")
            return False
    
    def list_pdfs(self, prefix: str = None) -> List[Dict[str, Any]]:
        """List all PDFs in the container with optional prefix filter."""
        try:
            blobs = []
            for blob in self.container_client.list_blobs(name_starts_with=prefix):
                blobs.append({
                    'name': blob.name,
                    'size': blob.size,
                    'created': blob.created,
                    'last_modified': blob.last_modified,
                    'url': f"{self.container_client.url}/{blob.name}"
                })
            
            self.logger.info(f"Found {len(blobs)} PDFs in container")
            return blobs
            
        except Exception as e:
            self.logger.error(f"Failed to list PDFs: {e}")
            return []
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        try:
            blobs = list(self.container_client.list_blobs())
            total_files = len(blobs)
            total_size = sum(blob.size for blob in blobs)
            
            return {
                'total_files': total_files,
                'total_size_bytes': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'container_name': self.container_name,
                'base_url': self.container_client.url
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get storage stats: {e}")
            return {
                'total_files': 0,
                'total_size_bytes': 0,
                'total_size_mb': 0,
                'container_name': self.container_name,
                'base_url': self.container_client.url,
                'error': str(e)
            }
    
    def generate_blob_path(self, case_id: str, doc_id: str, title: str) -> str:
        """Generate a standardized blob path for a PDF document."""
        # Sanitize title for filename
        sanitized_title = self._sanitize_filename(title)
        return f"{case_id}/{doc_id}_{sanitized_title}.pdf"
    
    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for blob storage."""
        # Remove or replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # Limit length
        if len(filename) > 100:
            filename = filename[:100]
        
        # Remove leading/trailing spaces and dots
        filename = filename.strip('. ')
        
        return filename 