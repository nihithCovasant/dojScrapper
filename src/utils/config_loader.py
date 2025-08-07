import yaml
import os
from typing import Dict, Any
from .env_loader import EnvLoader

class ConfigLoader:
    """Configuration loader for the generic scraper."""
    
    def __init__(self):
        self.config_dir = "config"
        self.env_loader = EnvLoader()
    
    @staticmethod
    def load_config(file_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file not found: {file_path}")
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in {file_path}: {e}")
    
    def load_doj_config(self) -> Dict[str, Any]:
        """Load DOJ configuration with Azure environment variables."""
        config = self.load_yaml("config/doj.yaml")
        return self._merge_azure_config(config)
    
    def load_custom_config(self, user_url: str) -> Dict[str, Any]:
        """Load custom configuration and replace placeholder with user URL."""
        config = self.load_yaml("config/custom_url.yaml")
        # Replace placeholder with user URL
        config['site']['source_url'] = user_url
        return self._merge_azure_config(config)
    
    def load_yaml(self, file_path: str) -> Dict[str, Any]:
        """Load YAML configuration file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file not found: {file_path}")
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in {file_path}: {e}")
    
    def _merge_azure_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Merge Azure configuration from environment variables.
        
        Args:
            config: Base configuration dictionary
            
        Returns:
            Configuration with Azure settings merged
        """
        # Get Azure configuration from environment variables
        azure_config = self.env_loader.get_azure_config()
        
        # Merge Azure storage configuration
        if 'storage' not in config:
            config['storage'] = {}
        config['storage'].update(azure_config['storage'])
        
        # Merge PDF processing configuration
        if 'pdf_processing' not in config:
            config['pdf_processing'] = {}
        config['pdf_processing'].update(azure_config['pdf_processing'])
        
        # Merge logging configuration
        if 'logging' not in config:
            config['logging'] = {}
        config['logging'].update(azure_config['logging'])
        
        return config
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate configuration structure."""
        required_keys = ['site', 'selectors', 'metadata']
        for key in required_keys:
            if key not in config:
                raise ValueError(f"Missing required configuration key: {key}")
        
        site_keys = ['name', 'source_url', 'crawl_category', 'crawl_depth']
        for key in site_keys:
            if key not in config['site']:
                raise ValueError(f"Missing required site configuration key: {key}")
        
        return True
    
    def get_azure_status(self) -> Dict[str, Any]:
        """Get Azure configuration status."""
        return self.env_loader.get_azure_status()
    
    def is_azure_configured(self) -> bool:
        """Check if Azure is properly configured."""
        return self.env_loader.is_azure_configured()
    
    def print_azure_status(self):
        """Print Azure configuration status."""
        return self.env_loader.print_azure_status() 