# Technical Implementation Overview - Job Scraper

## Architecture

```
JobScraper (Main Controller)
├── PageNavigator (Pagination Handler)
├── JobIDCollector (ID Extraction)
├── JobDetailScraper (Detail Extraction)
├── HTMLParser (Parsing Utilities)
└── DatabaseManager (SQLite Persistence + Deduplication)
```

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

## Database Schema

### jobs Table

```sql
CREATE TABLE IF NOT EXISTS jobs (
    job_id TEXT PRIMARY KEY,
    title TEXT,
    company TEXT,
    location TEXT,
    salary TEXT,
    job_type TEXT,
    posted_date TEXT,
    description TEXT,
    requirements TEXT,  -- JSON array stored as text
    benefits TEXT,      -- JSON array stored as text
    url TEXT,
    scrape_status TEXT DEFAULT 'pending',  -- pending, success, failed
    error_message TEXT,
    scraped_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_scrape_status ON jobs(scrape_status);
CREATE INDEX IF NOT EXISTS idx_job_id ON jobs(job_id);
CREATE INDEX IF NOT EXISTS idx_company ON jobs(company);
CREATE INDEX IF NOT EXISTS idx_scraped_at ON jobs(scraped_at);
```

### scrape_runs Table (Optional - for tracking scrape sessions)

```sql
CREATE TABLE IF NOT EXISTS scrape_runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP,
    total_jobs_found INTEGER,
    jobs_scraped INTEGER,
    jobs_failed INTEGER,
    status TEXT  -- running, completed, failed
);
```

### Field Descriptions

- `job_id`: Unique identifier from jobs.ie
- `scrape_status`: Tracks whether job has been scraped
  - `pending`: Job ID collected but details not scraped
  - `success`: Successfully scraped
  - `failed`: Scraping failed (network error, parsing error, etc.)
- `requirements`/`benefits`: Stored as JSON strings for list data
- `scraped_at`: When job details were successfully extracted
- `created_at`: When job ID was first discovered
- `updated_at`: Last modification time

### DatabaseManager Implementation Example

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

## Main Entry Point

### main.py

```python
def main():
    """Main execution function"""

    # Initialize scraper with database
    scraper = JobScraper(
        base_url=Config.BASE_URL,
        db_path=Config.DATABASE_PATH
    )

    # Run scraping pipeline
    # This will:
    # 1. Collect all job IDs
    # 2. Skip already-scraped jobs
    # 3. Scrape only new jobs
    # 4. Save to database incrementally
    scraper.run()

    # Get statistics
    stats = scraper.get_scraping_stats()
    print(f"Total jobs in DB: {stats['total']}")
    print(f"Successfully scraped: {stats['success']}")
    print(f"Pending: {stats['pending']}")
    print(f"Failed: {stats['failed']}")

    # Optional: Export to CSV
    scraper.export_to_csv(Config.EXPORT_CSV)

if __name__ == "__main__":
    main()
```

### Additional Usage Examples

**Retry failed jobs:**
```python
scraper = JobScraper(Config.BASE_URL, Config.DATABASE_PATH)
failed_ids = scraper.db.get_failed_jobs()
print(f"Retrying {len(failed_ids)} failed jobs...")
scraper.scrape_job_details(failed_ids)
```

**Resume interrupted scrape:**
```python
scraper = JobScraper(Config.BASE_URL, Config.DATABASE_PATH)
unscraped_ids = scraper.db.get_unscraped_jobs()
print(f"Resuming scrape for {len(unscraped_ids)} pending jobs...")
scraper.scrape_job_details(unscraped_ids)
```

**Query specific jobs:**
```python
db = DatabaseManager(Config.DATABASE_PATH)

# Get all jobs from specific company
jobs = db.get_all_jobs()
company_jobs = [j for j in jobs if j['company'] == 'Google']

# Get jobs by ID
job = db.get_job_by_id('12345')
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

## Implementation Flow (Database-Driven with Deduplication)

```
1. JobScraper.run()
   │
   ├─> 2. collect_all_job_ids()
   │    │
   │    ├─> PageNavigator.iterate_pages()
   │    │    └─> Yields each page response
   │    │
   │    ├─> JobIDCollector.extract_ids_from_page()
   │    │    └─> Returns list of job IDs per page
   │    │
   │    └─> Returns complete list of job IDs found
   │
   ├─> 3. get_new_job_ids(all_ids)
   │    │
   │    ├─> DatabaseManager.get_existing_job_ids()
   │    │    └─> Returns set of job IDs already in DB
   │    │
   │    ├─> Filter: new_ids = all_ids - existing_ids
   │    │
   │    └─> DatabaseManager.bulk_insert_job_ids(new_ids)
   │         └─> Insert new IDs with status='pending'
   │
   ├─> 4. scrape_job_details(new_job_ids)
   │    │
   │    └─> For each job_id in new_job_ids:
   │         │
   │         ├─> JobDetailScraper.scrape_job(job_id)
   │         │    │
   │         │    ├─> get_job_page(job_id)
   │         │    │    └─> Fetch HTML
   │         │    │
   │         │    └─> extract_job_data(html)
   │         │         │
   │         │         ├─> extract_title()
   │         │         ├─> extract_company()
   │         │         ├─> extract_location()
   │         │         └─> ... (all fields)
   │         │
   │         ├─> DatabaseManager.insert_job(job_data)
   │         │    └─> Save to database immediately
   │         │
   │         ├─> DatabaseManager.mark_job_scraped(job_id, "success")
   │         │    └─> Update status
   │         │
   │         └─> If error occurs:
   │              └─> DatabaseManager.mark_job_failed(job_id, error_msg)
   │
   └─> 5. Optional: export_to_csv()
        │
        └─> DatabaseManager.export_to_csv()
             └─> Exports all successful jobs to CSV

Additional Operations:
- Retry failed jobs: get_failed_jobs() → scrape_job_details()
- Resume interrupted scrape: get_unscraped_jobs() → scrape_job_details()
- Stats: get_scraping_stats() → returns counts by status
```

---

## Dependencies (requirements.txt)

```
requests==2.31.0
beautifulsoup4==4.12.3
lxml==5.1.0
# sqlite3 is built-in to Python 3.x
```

**Note**: No pandas required - using native sqlite3 module for database operations

---

## File Structure

```
jobsparser/
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── scraper.py          # JobScraper class
│   ├── navigator.py        # PageNavigator class
│   ├── collector.py        # JobIDCollector class
│   ├── detail_scraper.py   # JobDetailScraper class
│   ├── parser.py           # HTMLParser class
│   ├── database.py         # DatabaseManager class
│   ├── config.py           # Config class
│   └── utils/
│       ├── __init__.py
│       ├── request_utils.py
│       ├── validation.py
│       └── logging_utils.py
├── data/
│   ├── jobs.db             # SQLite database (auto-created)
│   ├── jobs_export.csv     # Optional CSV export
│   └── jobs_export.json    # Optional JSON export
├── logs/
│   └── scraper.log
└── requirements.txt
```

---

## Deduplication Strategy

### How It Works

1. **First Run**:
   - Collect all job IDs from listing pages
   - Database is empty, so all IDs are "new"
   - All jobs get inserted with `scrape_status='pending'`
   - Scrape each job and update status to `success` or `failed`

2. **Subsequent Runs**:
   - Collect all job IDs from listing pages again
   - Query database for existing job IDs
   - Filter: `new_jobs = all_jobs - existing_jobs`
   - Only scrape the new jobs (avoiding duplicates)

3. **Resume After Interruption**:
   - Query database for jobs with `scrape_status='pending'`
   - Continue scraping from where it left off
   - No need to re-collect IDs from listing pages

4. **Retry Failed Jobs**:
   - Query database for jobs with `scrape_status='failed'`
   - Re-attempt scraping these jobs
   - Update status on success/failure

### Benefits

- **Avoids Re-scraping**: Never download the same job twice
- **Incremental Updates**: Run scraper daily to catch new jobs only
- **Resilient to Interruptions**: Resume exactly where you left off
- **Low Server Load**: Minimal requests to jobs.ie
- **Data Integrity**: Database ensures no duplicate records
- **Easy Querying**: SQL queries for filtering, searching, analysis
- **Status Tracking**: Know which jobs succeeded/failed/pending

### Example Workflow

```python
# Day 1: Initial scrape
scraper.run()  # Finds 500 jobs, scrapes all 500

# Day 2: Update scrape
scraper.run()  # Finds 520 jobs (500 old + 20 new), scrapes only 20 new

# Day 3: After interruption at job 510
scraper.run()  # Finds 10 pending jobs, scrapes only those 10
```

---

## Quick Start Implementation Order

1. **Setup**: Create project structure, install dependencies
2. **Inspect Website**: Manually inspect jobs.ie to identify CSS selectors
3. **Config**: Define selectors and database path
4. **DatabaseManager**: Implement database schema and methods
5. **HTMLParser**: Build parsing utilities
6. **PageNavigator**: Implement pagination logic
7. **JobIDCollector**: Extract IDs from listing pages
8. **Test ID Collection**: Verify IDs are collected correctly and stored
9. **JobDetailScraper**: Implement detail extraction
10. **JobScraper**: Wire everything together with deduplication
11. **Testing**: Run on small sample, check database, then full scrape
12. **Retry Logic**: Test resume and retry functionality

---

## Key Features Summary

✓ **SQLite Database** - All data stored in single file
✓ **Automatic Deduplication** - Never scrape the same job twice
✓ **Resume Support** - Continue from where you left off
✓ **Retry Failed Jobs** - Re-attempt failed scrapes
✓ **Status Tracking** - pending/success/failed for each job
✓ **Incremental Updates** - Run daily to get only new jobs
✓ **Low Server Load** - Minimal requests to jobs.ie
✓ **Easy Querying** - Use SQL to filter and analyze
✓ **CSV/JSON Export** - Export database contents anytime
✓ **No External Dependencies** - Only requests + BeautifulSoup

---

**Document Purpose**: Technical reference for implementation with SQLite persistence
**Target**: Python 3.8+
**Database**: SQLite 3 (built-in)
**Complexity**: Modular, object-oriented design with deduplication
