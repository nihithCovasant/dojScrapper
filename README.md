# DOJ Corporate Enforcement Actions Scraper

A sophisticated web scraper for extracting comprehensive case data from the U.S. Department of Justice Corporate Enforcement Actions website. This scraper downloads PDF documents, extracts metadata, and optionally stores files in Azure Blob Storage.

## 🚀 Features

- **Comprehensive Data Extraction**: Scrapes case information, documents, and related cases
- **PDF Processing**: Downloads and analyzes PDF documents with metadata extraction
- **Azure Blob Storage Integration**: Optional cloud storage for PDF documents
- **Environment Variable Configuration**: Secure credential management using .env files
- **Flexible Configuration**: YAML-based configuration system
- **Comprehensive Logging**: Detailed logging for monitoring and debugging
- **Data Analytics**: Built-in analytics and content analysis

## 📋 Prerequisites

- Python 3.7+
- Azure Storage Account (optional, for cloud storage)
- Internet connection

## 🛠️ Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd doj_case_scraper
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Azure Blob Storage (Optional)**:
   ```bash
   python setup_azure_env.py
   ```

## 🔧 Configuration

### Environment Variables (Recommended)

The scraper uses environment variables for secure credential management. Create a `.env` file with your Azure credentials:

```bash
# Copy the template
cp env_template.txt .env

# Edit .env with your Azure credentials
AZURE_STORAGE_ACCOUNT_NAME=your_storage_account_name
AZURE_STORAGE_ACCOUNT_KEY=your_storage_account_key
AZURE_CONTAINER_NAME=doj-pdfs
PDF_STORE_BLOB=true
```

### Configuration Files

- `config/doj.yaml` - Main DOJ scraper configuration
- `config/custom_url.yaml` - Universal scraper configuration
- `config/global.yaml` - Global settings

## 🚀 Usage

### Basic Usage

Run the scraper with interactive prompts:

```bash
python src/main.py
```

Select from available options:
1. **DOJ Corporate Enforcement Actions** - Pre-configured DOJ scraper
2. **Custom URL** - Universal scraper for any website

### Azure Blob Storage Setup

1. **Create Azure Storage Account**:
   - Go to [Azure Portal](https://portal.azure.com)
   - Create a new Storage Account
   - Note the account name and access keys

2. **Configure Environment Variables**:
   ```bash
   python setup_azure_env.py
   ```
   Follow the prompts to enter your Azure credentials.

3. **Test Configuration**:
   ```bash
   python test_env_setup.py
   ```

### Advanced Usage

#### Custom Configuration

Create custom configurations for different websites:

```yaml
# config/custom_site.yaml
site:
  name: "Custom Site"
  source_url: "https://example.com"
  crawl_category: "alphabetical"
  crawl_depth: 3

selectors:
  case_links: "a[href*='/cases/']"
  title: "h1.title"
  documents: "a[href*='.pdf']"
```

#### Environment Variables Reference

| Variable | Description | Default |
|----------|-------------|---------|
| `AZURE_STORAGE_ACCOUNT_NAME` | Azure Storage Account name | - |
| `AZURE_STORAGE_ACCOUNT_KEY` | Azure Storage Account key | - |
| `AZURE_CONTAINER_NAME` | Blob container name | `doj-pdfs` |
| `PDF_STORE_BLOB` | Enable Azure blob storage | `true` |
| `PDF_EXTRACT_TEXT` | Extract text from PDFs | `true` |
| `PDF_CALCULATE_SHA256` | Calculate SHA256 hash | `true` |

## 📊 Output

The scraper generates comprehensive JSON output with:

### Case Information
- Title, URL, filing date, docket number
- Case summary and resolution type
- Related cases and entities

### Document Metadata
- File size, page count, SHA256 hash
- Download status and content analysis
- Azure blob references (if enabled)

### Analytics
- Document statistics and processing metrics
- Content complexity scores
- Entity extraction (companies, individuals, locations)

### Example Output Structure

```json
{
  "metadata": {
    "scraped_at_utc": "2025-08-06T15:06:19.161686Z",
    "total_cases": 1,
    "total_documents": 3,
    "azure_storage_enabled": true
  },
  "cases": [
    {
      "title": "United States V. ABB Inc.",
      "documents": [
        {
          "id": "doc_a82be0f5",
          "title": "Information",
          "file_size": 590911,
          "sha256": "4b54070d03ce6577a0213a51529027891c58175e4e8cd6efd742cd706417f6fa",
          "blob_url": "https://dojscraping.blob.core.windows.net/doj-pdfs/case_abb_inc/doc_a82be0f5_information.pdf",
          "upload_status": "success"
        }
      ]
    }
  ]
}
```

## 🔍 Monitoring

### Logs

Monitor scraping progress and errors:

```bash
tail -f logs/scraper.log
```

### Azure Portal

If using Azure Blob Storage:
1. Go to Azure Portal > Storage Account
2. Navigate to Containers > doj-pdfs
3. View uploaded PDF files

## 🛠️ Troubleshooting

### Common Issues

1. **"Connection string is invalid"**
   - Verify Azure credentials in `.env` file
   - Check storage account name and key

2. **"Container not found"**
   - Script creates container automatically
   - Check Azure Portal for container creation

3. **"Upload failed"**
   - Check network connectivity
   - Verify Azure permissions
   - Check file size limits

4. **"No Azure references in output"**
   - Ensure `PDF_STORE_BLOB=true` in `.env`
   - Verify Azure credentials are correct

### Testing

Run tests to verify configuration:

```bash
# Test environment setup
python test_env_setup.py

# Test Azure connection
python setup_azure_env.py
```

## 📁 Project Structure

```
doj_case_scraper/
├── src/
│   ├── core/           # Core scraping modules
│   ├── utils/          # Utilities and helpers
│   └── main.py         # Main entry point
├── config/             # Configuration files
├── output/             # Scraped data output
├── logs/               # Application logs
├── .env                # Environment variables (create from env_template.txt)
├── env_template.txt    # Environment template
├── setup_azure_env.py  # Azure setup script
├── test_env_setup.py   # Environment test script
└── requirements.txt    # Python dependencies
```

## 🔒 Security

- **Environment Variables**: Sensitive credentials stored in `.env` file
- **Git Ignore**: `.env` files are excluded from version control
- **Azure Security**: Uses Azure Storage Account keys for authentication
- **Data Integrity**: SHA256 hashing for document verification

## 📈 Performance

- **Concurrent Downloads**: Parallel PDF downloading
- **Retry Logic**: Automatic retry for failed requests
- **Caching**: Intelligent caching to avoid re-downloads
- **Progress Tracking**: Real-time progress monitoring

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues and questions:
1. Check the troubleshooting section
2. Review logs in `logs/scraper.log`
3. Run test scripts to verify configuration
4. Create an issue with detailed error information

---

**Note**: This scraper is designed for educational and research purposes. Please respect the DOJ website's terms of service and robots.txt file when using this tool. 