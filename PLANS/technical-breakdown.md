# Technical Breakdown - Job Scraper Classes & Methods

## Class Definitions

### 1. JobScraper (Main Orchestrator)

**Purpose**: Coordinates the entire scraping workflow

```python
class JobScraper:
    def __init__(self, base_url: str, db_path: str = "jobs.db"):
        self.base_url = base_url
        self.navigator = PageNavigator(base_url)
        self.collector = JobIDCollector()
        self.detail_scraper = JobDetailScraper()
        self.db = DatabaseManager(db_path)

    def run(self) -> None:
        """Execute full scraping pipeline"""

    def collect_all_job_ids(self) -> List[str]:
        """Phase 1: Collect all job IDs from all pages"""

    def get_new_job_ids(self, all_ids: List[str]) -> List[str]:
        """Filter out job IDs already in database"""

    def scrape_job_details(self, job_ids: List[str]) -> None:
        """Phase 2: Extract details for each job and save to DB"""

    def export_to_csv(self, output_file: str) -> None:
        """Export database contents to CSV"""

    def get_scraping_stats(self) -> Dict:
        """Get statistics on scraped jobs"""
```

**Methods**:
- `run()` - Main entry point, executes full pipeline
- `collect_all_job_ids()` - Orchestrates ID collection across pages
- `get_new_job_ids(all_ids)` - Filters out already-scraped jobs
- `scrape_job_details(job_ids)` - Orchestrates detail extraction
- `export_to_csv(output_file)` - Optional CSV export from DB
- `get_scraping_stats()` - Returns counts and status info

---

### 2. PageNavigator

**Purpose**: Handle pagination and page traversal

```python
class PageNavigator:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.current_page = 1
        self.session = requests.Session()

    def get_page(self, page_number: int) -> Optional[requests.Response]:
        """Fetch a specific page"""

    def has_next_page(self, response: requests.Response) -> bool:
        """Check if there's a next page"""

    def iterate_pages(self) -> Generator[requests.Response, None, None]:
        """Generator that yields each page response"""

    def get_total_pages(self, first_page: requests.Response) -> int:
        """Extract total page count if available"""
```

**Methods**:
- `get_page(page_number)` - Fetch HTML for specific page number
- `has_next_page(response)` - Detect if pagination continues
- `iterate_pages()` - Generator yielding page responses
- `get_total_pages(first_page)` - Parse total page count from HTML

---

### 3. JobIDCollector

**Purpose**: Extract job IDs from listing pages

```python
class JobIDCollector:
    def __init__(self):
        self.parser = HTMLParser()

    def extract_ids_from_page(self, html: str) -> List[str]:
        """Extract all job IDs from a single page"""

    def extract_job_links(self, html: str) -> List[str]:
        """Extract job URLs from listing page"""

    def parse_id_from_url(self, url: str) -> str:
        """Parse job ID from URL"""

    def collect_all_ids(self, page_responses: Generator) -> Set[str]:
        """Collect unique IDs from all pages"""
```

**Methods**:
- `extract_ids_from_page(html)` - Parse job IDs from page HTML
- `extract_job_links(html)` - Get all job listing URLs
- `parse_id_from_url(url)` - Extract ID from URL string
- `collect_all_ids(page_responses)` - Aggregate IDs from multiple pages

---

### 4. JobDetailScraper

**Purpose**: Extract detailed information from individual job pages

```python
class JobDetailScraper:
    def __init__(self):
        self.parser = HTMLParser()
        self.session = requests.Session()

    def scrape_job(self, job_id: str) -> Dict[str, Any]:
        """Scrape all details for a single job"""

    def get_job_page(self, job_id: str) -> requests.Response:
        """Fetch job detail page"""

    def extract_job_data(self, html: str, job_id: str) -> Dict[str, Any]:
        """Parse all fields from job page"""

    def extract_title(self, soup: BeautifulSoup) -> str:
        """Extract job title"""

    def extract_company(self, soup: BeautifulSoup) -> str:
        """Extract company name"""

    def extract_location(self, soup: BeautifulSoup) -> str:
        """Extract job location"""

    def extract_salary(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract salary if available"""

    def extract_job_type(self, soup: BeautifulSoup) -> str:
        """Extract job type (full-time, contract, etc.)"""

    def extract_posted_date(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract posting date"""

    def extract_description(self, soup: BeautifulSoup) -> str:
        """Extract job description"""

    def extract_requirements(self, soup: BeautifulSoup) -> List[str]:
        """Extract job requirements"""

    def extract_benefits(self, soup: BeautifulSoup) -> List[str]:
        """Extract benefits if listed"""

    def construct_job_url(self, job_id: str) -> str:
        """Build full URL for job detail page"""
```

**Methods**:
- `scrape_job(job_id)` - Main method to get all data for one job
- `get_job_page(job_id)` - Fetch job detail HTML
- `extract_job_data(html, job_id)` - Coordinate all extraction methods
- `extract_title/company/location/etc(soup)` - Individual field extractors
- `construct_job_url(job_id)` - Build URL from ID

---

### 5. HTMLParser

**Purpose**: Low-level HTML parsing utilities

```python
class HTMLParser:
    @staticmethod
    def create_soup(html: str) -> BeautifulSoup:
        """Create BeautifulSoup object from HTML"""

    @staticmethod
    def find_element(soup: BeautifulSoup, selector: str) -> Optional[Tag]:
        """Find single element by CSS selector"""

    @staticmethod
    def find_all_elements(soup: BeautifulSoup, selector: str) -> List[Tag]:
        """Find all elements matching selector"""

    @staticmethod
    def get_text(element: Optional[Tag], default: str = "") -> str:
        """Safely extract text from element"""

    @staticmethod
    def get_attribute(element: Optional[Tag], attr: str) -> Optional[str]:
        """Get attribute value from element"""

    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text (strip whitespace, etc.)"""
```

**Methods**:
- `create_soup(html)` - Initialize BeautifulSoup parser
- `find_element(soup, selector)` - CSS selector query (single)
- `find_all_elements(soup, selector)` - CSS selector query (multiple)
- `get_text(element)` - Safe text extraction
- `get_attribute(element, attr)` - Get HTML attribute
- `clean_text(text)` - Text normalization

---

### 6. DatabaseManager

**Purpose**: Handle SQLite persistence and track scraped jobs

```python
class DatabaseManager:
    def __init__(self, db_path: str = "jobs.db"):
        self.db_path = db_path
        self.conn = None
        self.init_database()

    def init_database(self) -> None:
        """Create database tables if they don't exist"""

    def connect(self) -> sqlite3.Connection:
        """Get database connection"""

    def close(self) -> None:
        """Close database connection"""

    def job_exists(self, job_id: str) -> bool:
        """Check if job ID already exists in database"""

    def get_existing_job_ids(self) -> Set[str]:
        """Get all job IDs currently in database"""

    def insert_job(self, job_data: Dict) -> None:
        """Insert a new job record"""

    def update_job(self, job_id: str, job_data: Dict) -> None:
        """Update existing job record"""

    def mark_job_scraped(self, job_id: str, status: str = "success") -> None:
        """Update job scrape status"""

    def mark_job_failed(self, job_id: str, error: str) -> None:
        """Mark job as failed with error message"""

    def get_job_by_id(self, job_id: str) -> Optional[Dict]:
        """Retrieve job data by ID"""

    def get_all_jobs(self, status: str = None) -> List[Dict]:
        """Get all jobs, optionally filtered by status"""

    def get_unscraped_jobs(self) -> List[str]:
        """Get job IDs that haven't been scraped yet"""

    def get_failed_jobs(self) -> List[str]:
        """Get job IDs that failed during scraping"""

    def export_to_csv(self, output_file: str) -> None:
        """Export all jobs to CSV file"""

    def export_to_json(self, output_file: str) -> None:
        """Export all jobs to JSON file"""

    def get_stats(self) -> Dict:
        """Get database statistics"""

    def bulk_insert_job_ids(self, job_ids: List[str]) -> None:
        """Insert multiple job IDs with 'pending' status"""
```

**Methods**:
- `init_database()` - Create tables with proper schema
- `job_exists(job_id)` - Quick existence check (prevents re-scraping)
- `get_existing_job_ids()` - Returns set of all known job IDs
- `insert_job(job_data)` - Add new job with full details
- `update_job(job_id, job_data)` - Update job information
- `mark_job_scraped/failed()` - Update scrape status
- `get_unscraped_jobs()` - Find jobs needing scraping
- `get_failed_jobs()` - Retry failed scrapes
- `export_to_csv/json()` - Export database contents
- `get_stats()` - Count total/scraped/pending/failed jobs
- `bulk_insert_job_ids()` - Efficiently add many IDs at once

---

### 7. Config (Configuration Class)

**Purpose**: Centralize configuration and selectors

```python
class Config:
    # URLs
    BASE_URL = "https://www.jobs.ie/jobs/in-dublin"
    JOB_DETAIL_URL_TEMPLATE = "https://www.jobs.ie/job/{job_id}"

    # CSS Selectors (to be determined by inspection)
    SELECTORS = {
        'job_listing': '.job-listing-item',
        'job_link': 'a.job-link',
        'next_page': '.pagination .next',
        'title': 'h1.job-title',
        'company': '.company-name',
        'location': '.job-location',
        'salary': '.salary-info',
        'job_type': '.job-type',
        'posted_date': '.posted-date',
        'description': '.job-description',
        'requirements': '.requirements-list li',
        'benefits': '.benefits-list li'
    }

    # Request Settings
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    REQUEST_TIMEOUT = 10
    RATE_LIMIT_DELAY = 2  # seconds between requests
    BATCH_COMMIT_SIZE = 50  # commit to DB every N jobs

    # Database Settings
    DATABASE_PATH = './data/jobs.db'

    # Export Settings
    OUTPUT_DIR = './data'
    EXPORT_CSV = 'jobs_export.csv'
    EXPORT_JSON = 'jobs_export.json'
```

---

## DatabaseManager Implementation Example

```python
import sqlite3
import json
from typing import Dict, List, Set, Optional
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_path: str = "jobs.db"):
        self.db_path = db_path
        self.init_database()

    def init_database(self) -> None:
        """Create tables if they don't exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                title TEXT,
                company TEXT,
                location TEXT,
                salary TEXT,
                job_type TEXT,
                posted_date TEXT,
                description TEXT,
                requirements TEXT,
                benefits TEXT,
                url TEXT,
                scrape_status TEXT DEFAULT 'pending',
                error_message TEXT,
                scraped_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('CREATE INDEX IF NOT EXISTS idx_scrape_status ON jobs(scrape_status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_job_id ON jobs(job_id)')

        conn.commit()
        conn.close()

    def job_exists(self, job_id: str) -> bool:
        """Check if job exists in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT 1 FROM jobs WHERE job_id = ?', (job_id,))
        exists = cursor.fetchone() is not None
        conn.close()
        return exists

    def get_existing_job_ids(self) -> Set[str]:
        """Get all job IDs currently in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT job_id FROM jobs')
        job_ids = {row[0] for row in cursor.fetchall()}
        conn.close()
        return job_ids

    def bulk_insert_job_ids(self, job_ids: List[str]) -> None:
        """Insert multiple job IDs with pending status"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        data = [(job_id,) for job_id in job_ids]
        cursor.executemany(
            'INSERT OR IGNORE INTO jobs (job_id) VALUES (?)',
            data
        )

        conn.commit()
        conn.close()

    def insert_job(self, job_data: Dict) -> None:
        """Insert or update job with full details"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Serialize lists to JSON
        requirements = json.dumps(job_data.get('requirements', []))
        benefits = json.dumps(job_data.get('benefits', []))

        cursor.execute('''
            INSERT OR REPLACE INTO jobs
            (job_id, title, company, location, salary, job_type,
             posted_date, description, requirements, benefits, url,
             scrape_status, scraped_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            job_data['job_id'],
            job_data.get('title'),
            job_data.get('company'),
            job_data.get('location'),
            job_data.get('salary'),
            job_data.get('job_type'),
            job_data.get('posted_date'),
            job_data.get('description'),
            requirements,
            benefits,
            job_data.get('url'),
            'success',
            datetime.now().isoformat(),
            datetime.now().isoformat()
        ))

        conn.commit()
        conn.close()

    def mark_job_failed(self, job_id: str, error: str) -> None:
        """Mark job as failed with error message"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE jobs
            SET scrape_status = 'failed',
                error_message = ?,
                updated_at = ?
            WHERE job_id = ?
        ''', (error, datetime.now().isoformat(), job_id))

        conn.commit()
        conn.close()

    def get_unscraped_jobs(self) -> List[str]:
        """Get job IDs with pending status"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT job_id FROM jobs WHERE scrape_status = 'pending'")
        job_ids = [row[0] for row in cursor.fetchall()]
        conn.close()
        return job_ids

    def get_failed_jobs(self) -> List[str]:
        """Get job IDs that failed"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT job_id FROM jobs WHERE scrape_status = 'failed'")
        job_ids = [row[0] for row in cursor.fetchall()]
        conn.close()
        return job_ids

    def get_stats(self) -> Dict:
        """Get scraping statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) FROM jobs')
        total = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM jobs WHERE scrape_status = 'success'")
        success = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM jobs WHERE scrape_status = 'pending'")
        pending = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM jobs WHERE scrape_status = 'failed'")
        failed = cursor.fetchone()[0]

        conn.close()

        return {
            'total': total,
            'success': success,
            'pending': pending,
            'failed': failed
        }

    def export_to_csv(self, output_file: str) -> None:
        """Export all successful jobs to CSV"""
        import csv

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT job_id, title, company, location, salary, job_type,
                   posted_date, description, url, scraped_at
            FROM jobs
            WHERE scrape_status = 'success'
        """)

        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['job_id', 'title', 'company', 'location', 'salary',
                           'job_type', 'posted_date', 'description', 'url', 'scraped_at'])
            writer.writerows(cursor.fetchall())

        conn.close()
```

---

## Utility Functions

### request_utils.py

```python
def make_request(url: str, headers: Dict = None, timeout: int = 10) -> Optional[requests.Response]:
    """Make HTTP request with error handling"""

def retry_request(url: str, max_retries: int = 3, backoff_factor: float = 2.0) -> Optional[requests.Response]:
    """Request with exponential backoff retry"""

def rate_limit(delay: float = 2.0) -> None:
    """Simple rate limiting delay"""
```

### validation.py

```python
def validate_job_data(job: Dict) -> bool:
    """Check if job data has required fields"""

def is_valid_url(url: str) -> bool:
    """Validate URL format"""

def clean_salary_string(salary: str) -> str:
    """Normalize salary format"""

def parse_date(date_string: str) -> Optional[datetime]:
    """Parse various date formats"""
```

### logging_utils.py

```python
def setup_logger(name: str, log_file: str) -> logging.Logger:
    """Configure logger"""

def log_error(logger: logging.Logger, job_id: str, error: Exception) -> None:
    """Log scraping error"""

def log_progress(logger: logging.Logger, current: int, total: int) -> None:
    """Log progress statistics"""
```

### db_utils.py

```python
def dict_factory(cursor, row) -> Dict:
    """Convert sqlite3 row to dictionary"""

def serialize_list(items: List[str]) -> str:
    """Convert list to JSON string for storage"""

def deserialize_list(json_str: str) -> List[str]:
    """Convert JSON string back to list"""

def export_to_csv_from_db(db_path: str, output_file: str) -> None:
    """Export database to CSV using csv module"""

def get_table_row_count(conn: sqlite3.Connection, table: str) -> int:
    """Get count of rows in table"""

def vacuum_database(db_path: str) -> None:
    """Optimize database file size"""
```

---

## Data Models

### Job Data Structure

```python
@dataclass
class JobData:
    job_id: str
    title: str
    company: str
    location: str
    salary: Optional[str]
    job_type: str
    posted_date: Optional[str]
    description: str
    requirements: List[str]
    benefits: List[str]
    url: str
    scraped_at: datetime

    def to_dict(self) -> Dict:
        """Convert to dictionary"""

    @classmethod
    def from_html(cls, html: str, job_id: str) -> 'JobData':
        """Create from HTML"""
```

---

**Document Purpose**: Detailed class and method specifications for developers
**Target**: Python 3.8+
