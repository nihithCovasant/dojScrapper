#!/usr/bin/env python3
"""
Generic Web Scraper v2.0.0
A configuration-driven web scraper for extracting case data from any website.
"""

import sys
import os
import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.config_loader import ConfigLoader
from src.utils.logger import setup_logger, log_start_session, log_completion_session
from src.utils.data_processor import DataProcessor
from src.core.scraper import GenericScraper

def display_welcome():
    """Display welcome message."""
    print("Welcome to Universal Web Scraper v2.0.0")
    print("=" * 50)
    print("A configuration-driven web scraper for extracting data from any website")
    print("=" * 50)

def get_user_choice() -> str:
    """Get user choice for scraping mode."""
    while True:
        print("\nPlease select scraping mode:")
        print("1. DOJ Corporate Enforcement Actions (pre-configured)")
        print("2. Custom URL (universal scraper for any website)")
        
        choice = input("\nEnter your choice (1 or 2): ").strip()
        
        if choice in ['1', '2']:
            return choice
        else:
            print("Invalid choice. Please enter 1 or 2.")

def get_custom_url() -> str:
    """Get custom URL from user."""
    while True:
        url = input("\nEnter the URL to scrape: ").strip()
        
        if url.startswith(('http://', 'https://')):
            return url
        else:
            print("Please enter a valid URL starting with http:// or https://")

def get_max_cases() -> Optional[int]:
    """Get maximum number of cases from user."""
    while True:
        max_cases_input = input("\nEnter maximum number of cases to scrape (press Enter for no limit): ").strip()
        
        if not max_cases_input:
            return None
        
        try:
            max_cases = int(max_cases_input)
            if max_cases > 0:
                return max_cases
            else:
                print("Please enter a positive number.")
        except ValueError:
            print("Please enter a valid number.")

def get_processing_option() -> bool:
    """Get user choice for data processing."""
    while True:
        process_input = input("\nWould you like to process and analyze the data? (y/n): ").strip().lower()
        
        if process_input in ['y', 'yes']:
            return True
        elif process_input in ['n', 'no']:
            return False
        else:
            print("Please enter 'y' for yes or 'n' for no.")

def generate_output_filename(config: dict, processed: bool = False) -> str:
    """Generate output filename with timestamp."""
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    site_name = config['site']['name'].replace(' ', '_').lower()
    prefix = "processed" if processed else "scraped"
    return f"output/{prefix}_data_{site_name}_{timestamp}.json"

def display_results(output_file: str, stats: dict, processed_file: str = None):
    """Display scraping results."""
    print("\n" + "=" * 50)
    print("SCRAPING COMPLETED SUCCESSFULLY")
    print("=" * 50)
    print(f"Raw output file: {output_file}")
    if processed_file:
        print(f"Processed data file: {processed_file}")
    print(f"Log file: logs/scraper.log")
    
    # Display different stats based on scraper type
    if 'total_cases' in stats:
        print(f"Total cases processed: {stats.get('total_cases', 0)}")
        print(f"Total documents extracted: {stats.get('total_documents', 0)}")
        print(f"Total related cases found: {stats.get('total_related_cases', 0)}")
    else:
        print(f"Total pages processed: {stats.get('total_pages', 1)}")
        print(f"Total links found: {stats.get('total_links', 0)}")
        print(f"Total images found: {stats.get('total_images', 0)}")
        print(f"Total documents found: {stats.get('total_documents', 0)}")
        print(f"Word count: {stats.get('word_count', 0)}")
        print(f"Content type: {stats.get('content_type', 'unknown')}")
    
    print(f"Duration: {stats.get('duration_seconds', 0)} seconds")

def main():
    """Main function."""
    try:
        # Display welcome message
        display_welcome()
        
        # Get user choice
        choice = get_user_choice()
        
        # Load appropriate configuration
        config_loader = ConfigLoader()
        
        if choice == '1':
            # DOJ mode
            config = config_loader.load_doj_config()
            print(f"\nScraping DOJ Corporate Enforcement Actions...")
        else:
            # Custom URL mode
            custom_url = get_custom_url()
            config = config_loader.load_custom_config(custom_url)
            print(f"\nScraping custom URL: {custom_url}")
        
        # Get additional options
        max_cases = get_max_cases()
        process_data = get_processing_option()
        
        # Setup logging
        logger = setup_logger()
        log_start_session(config)
        
        # Display configuration
        print(f"\nStarting scraping process for: {config['site']['name']}")
        print(f"URL: {config['site']['source_url']}")
        print(f"Maximum cases: {'No limit' if max_cases is None else max_cases}")
        print(f"Data processing: {'Enabled' if process_data else 'Disabled'}")
        
        # Initialize scraper
        scraper = GenericScraper(config, max_cases)
        
        # Start scraping
        print("Starting scraping process...")
        result = scraper.scrape()
        
        # Generate output filename
        output_file = generate_output_filename(config)
        
        # Save results
        scraper.save_results(result, output_file)
        
        # Process data if requested
        processed_file = None
        if process_data and result.get('metadata', {}).get('success', True) != False:
            print("Processing and analyzing data...")
            processor = DataProcessor()
            
            # Handle different result structures
            if 'cases' in result:
                # DOJ mode - process cases
                processed_data = processor.process_doj_data(result)
            else:
                # Custom URL mode - process universal data
                processed_data = processor.process_universal_data(result)
            
            # Save processed data
            processed_file = generate_output_filename(config, processed=True)
            with open(processed_file, 'w', encoding='utf-8') as f:
                json.dump(processed_data, f, indent=2, ensure_ascii=False)
            
            print(f"Processed data saved to: {processed_file}")
        
        # Get statistics and display results
        if 'cases' in result:
            # DOJ mode - use scraper statistics
            stats = scraper.get_statistics()
            display_results(output_file, stats, processed_file)
            log_completion_session(stats, output_file)
        else:
            # Universal mode - use result metadata
            stats = {
                'total_pages': result.get('metadata', {}).get('total_pages', 1),
                'total_links': result.get('summary', {}).get('total_links', 0),
                'total_images': result.get('summary', {}).get('total_images', 0),
                'total_documents': result.get('summary', {}).get('total_documents', 0),
                'word_count': result.get('summary', {}).get('word_count', 0),
                'content_type': result.get('summary', {}).get('content_type', 'unknown'),
                'duration_seconds': result.get('metadata', {}).get('processing_time_seconds', 0)
            }
            display_results(output_file, stats, processed_file)
            log_completion_session(stats, output_file)
        
    except KeyboardInterrupt:
        print("\n\nScraping interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nError during scraping: {e}")
        logging.error(f"Scraping failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 