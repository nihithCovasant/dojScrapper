#!/usr/bin/env python3
"""
Environment variable loader for Azure Blob Storage configuration.
Loads Azure credentials and settings from .env file or environment variables.
"""

import os
from typing import Dict, Any, Optional
from dotenv import load_dotenv

class EnvLoader:
    """Load and manage environment variables for Azure configuration."""
    
    def __init__(self, env_file: str = ".env"):
        """Initialize the environment loader.
        
        Args:
            env_file: Path to the .env file
        """
        self.env_file = env_file
        self._load_env()
    
    def _load_env(self):
        """Load environment variables from .env file."""
        if os.path.exists(self.env_file):
            load_dotenv(self.env_file)
        else:
            print(f"⚠️  Warning: {self.env_file} not found. Using system environment variables.")
    
    def get_azure_config(self) -> Dict[str, Any]:
        """Get Azure Blob Storage configuration from environment variables.
        
        Returns:
            Dictionary containing Azure configuration
        """
        config = {
            'storage': {
                'provider': 'azure',
                'connection_string': self._get_connection_string(),
                'container_name': os.getenv('AZURE_CONTAINER_NAME', 'doj-pdfs'),
                'base_path': os.getenv('AZURE_BASE_PATH', 'pdfs'),
                'access_tier': os.getenv('AZURE_ACCESS_TIER', 'Hot'),
                'public_access': self._parse_bool(os.getenv('AZURE_PUBLIC_ACCESS', 'false')),
                'upload_retries': int(os.getenv('AZURE_UPLOAD_RETRIES', '3')),
                'upload_timeout': int(os.getenv('AZURE_UPLOAD_TIMEOUT', '60'))
            },
            'pdf_processing': {
                'store_blob': self._parse_bool(os.getenv('PDF_STORE_BLOB', 'true')),
                'extract_text': self._parse_bool(os.getenv('PDF_EXTRACT_TEXT', 'true')),
                'calculate_sha256': self._parse_bool(os.getenv('PDF_CALCULATE_SHA256', 'true')),
                'max_file_size_mb': int(os.getenv('PDF_MAX_FILE_SIZE_MB', '50'))
            },
            'logging': {
                'azure_logging': self._parse_bool(os.getenv('AZURE_LOGGING_ENABLED', 'true'))
            }
        }
        
        return config
    
    def _get_connection_string(self) -> str:
        """Get Azure connection string from environment variables.
        
        Returns:
            Azure connection string
        """
        # Try to get the full connection string first
        connection_string = os.getenv('AZURE_STORAGE_CONNECTION_STRING')
        
        if connection_string:
            return connection_string
        
        # If not available, construct from individual components
        account_name = os.getenv('AZURE_STORAGE_ACCOUNT_NAME')
        account_key = os.getenv('AZURE_STORAGE_ACCOUNT_KEY')
        
        if account_name and account_key:
            return f"DefaultEndpointsProtocol=https;AccountName={account_name};AccountKey={account_key};EndpointSuffix=core.windows.net"
        
        # Return empty string if no credentials found
        return ""
    
    def _parse_bool(self, value: str) -> bool:
        """Parse boolean value from string.
        
        Args:
            value: String value to parse
            
        Returns:
            Boolean value
        """
        return value.lower() in ('true', '1', 'yes', 'on')
    
    def is_azure_configured(self) -> bool:
        """Check if Azure is properly configured.
        
        Returns:
            True if Azure is configured, False otherwise
        """
        config = self.get_azure_config()
        connection_string = config['storage']['connection_string']
        
        return bool(connection_string and 'YOUR_ACCOUNT_KEY' not in connection_string)
    
    def get_azure_status(self) -> Dict[str, Any]:
        """Get Azure configuration status.
        
        Returns:
            Dictionary with Azure configuration status
        """
        config = self.get_azure_config()
        connection_string = config['storage']['connection_string']
        
        return {
            'configured': self.is_azure_configured(),
            'has_connection_string': bool(connection_string),
            'has_credentials': 'YOUR_ACCOUNT_KEY' not in connection_string if connection_string else False,
            'container_name': config['storage']['container_name'],
            'store_blob': config['pdf_processing']['store_blob']
        }
    
    def print_azure_status(self):
        """Print Azure configuration status."""
        status = self.get_azure_status()
        
        print("🔧 Azure Blob Storage Configuration Status")
        print("=" * 50)
        
        if status['configured']:
            print("✅ Azure is properly configured")
            print(f"   - Container: {status['container_name']}")
            print(f"   - Store blob: {status['store_blob']}")
        else:
            print("❌ Azure is not configured")
            print("   - Connection string: Missing or invalid")
            print("   - Credentials: Not set")
        
        print("\n📋 To configure Azure:")
        print("   1. Copy env_template.txt to .env")
        print("   2. Fill in your Azure credentials")
        print("   3. Restart the application")
        
        return status['configured'] 