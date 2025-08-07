import logging
import os
from datetime import datetime

def setup_logger(log_level: str = "INFO", log_file: str = "logs/scraper.log", 
                console_output: bool = True) -> logging.Logger:
    """Setup enhanced logger with file and console output."""
    
    # Create logs directory if it doesn't exist
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    # Create logger
    logger = logging.getLogger('doj_scraper')
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    console_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # File handler with detailed logging
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)
    
    # Console handler with simplified output
    if console_output:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
    
    return logger

def log_progress(current: int, total: int, message: str = ""):
    """Log progress with percentage."""
    percentage = (current / total) * 100 if total > 0 else 0
    logger = logging.getLogger('doj_scraper')
    logger.info(f"Progress: {current}/{total} ({percentage:.1f}%) - {message}")

def log_error(error: Exception, context: str = ""):
    """Log error with context."""
    logger = logging.getLogger('doj_scraper')
    logger.error(f"Error in {context}: {str(error)}", exc_info=True)

def log_performance(operation: str, duration: float, details: dict = None):
    """Log performance metrics."""
    logger = logging.getLogger('doj_scraper')
    message = f"Performance - {operation}: {duration:.2f}s"
    if details:
        message += f" - {details}"
    logger.info(message)

def log_statistics(stats: dict):
    """Log scraping statistics."""
    logger = logging.getLogger('doj_scraper')
    logger.info("=" * 50)
    logger.info("SCRAPING STATISTICS")
    logger.info("=" * 50)
    for key, value in stats.items():
        logger.info(f"{key.replace('_', ' ').title()}: {value}")
    logger.info("=" * 50)

def log_start_session(config: dict):
    """Log session start with configuration."""
    logger = logging.getLogger('doj_scraper')
    logger.info("=" * 50)
    logger.info("STARTING SCRAPING SESSION")
    logger.info("=" * 50)
    logger.info(f"Site: {config['site']['name']}")
    logger.info(f"URL: {config['site']['source_url']}")
    logger.info(f"Crawl Category: {config['site']['crawl_category']}")
    logger.info(f"Crawl Depth: {config['site']['crawl_depth']}")
    logger.info("=" * 50)

def log_completion_session(stats: dict, output_file: str):
    """Log session completion with results."""
    logger = logging.getLogger('doj_scraper')
    logger.info("=" * 50)
    logger.info("SCRAPING COMPLETED SUCCESSFULLY")
    logger.info("=" * 50)
    logger.info(f"Output file: {output_file}")
    logger.info(f"Total cases processed: {stats.get('total_cases', 0)}")
    logger.info(f"Total documents extracted: {stats.get('total_documents', 0)}")
    logger.info(f"Total related cases found: {stats.get('total_related_cases', 0)}")
    logger.info(f"Duration: {stats.get('duration_seconds', 0)} seconds")
    logger.info("=" * 50) 