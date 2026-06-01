# Architecture & Implementation Plan

## System Architecture

```
JobScraper (Main Controller)
├── PageNavigator (Pagination Handler)
├── JobIDCollector (ID Extraction)
├── JobDetailScraper (Detail Extraction)
├── HTMLParser (Parsing Utilities)
└── DatabaseManager (SQLite Persistence + Deduplication)
```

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

- **job_id**: Unique identifier extracted from jobs.ie URL
- **scrape_status**: Tracks scraping progress
  - `pending`: Job ID collected but details not scraped yet
  - `success`: Successfully scraped with full details
  - `failed`: Scraping failed (network error, parsing error, etc.)
- **requirements/benefits**: Lists stored as JSON strings
- **scraped_at**: Timestamp when job details were successfully extracted
- **created_at**: When job ID was first discovered
- **updated_at**: Last modification time

## Implementation Flow (Database-Driven)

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
   │         │         ├─> extract_salary()
   │         │         ├─> extract_job_type()
   │         │         ├─> extract_posted_date()
   │         │         ├─> extract_description()
   │         │         ├─> extract_requirements()
   │         │         └─> extract_benefits()
   │         │
   │         ├─> DatabaseManager.insert_job(job_data)
   │         │    └─> Save to database immediately
   │         │
   │         ├─> DatabaseManager.mark_job_scraped(job_id, "success")
   │         │    └─> Update status to 'success'
   │         │
   │         ├─> rate_limit(2.0 seconds)
   │         │    └─> Prevent server overload
   │         │
   │         └─> If error occurs:
   │              └─> DatabaseManager.mark_job_failed(job_id, error_msg)
   │                   └─> Update status to 'failed' with error details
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

## Deduplication Strategy

### How It Works

#### 1. First Run (Empty Database)
```
Listing Pages → Extract 500 job IDs
                     ↓
Database (empty) → All 500 are NEW
                     ↓
Insert 500 IDs with status='pending'
                     ↓
Scrape all 500 jobs → Update status to 'success' or 'failed'
```

#### 2. Subsequent Runs (Database Has Data)
```
Listing Pages → Extract 520 job IDs
                     ↓
Database query → Returns 500 existing IDs
                     ↓
Filter: 520 - 500 = 20 NEW job IDs
                     ↓
Insert only 20 new IDs with status='pending'
                     ↓
Scrape only 20 new jobs → Update status
```

#### 3. Resume After Interruption
```
No need to scrape listing pages
         ↓
Database query → Get jobs where status='pending'
         ↓
Returns X unscraped jobs
         ↓
Scrape only those X jobs → Update status
```

#### 4. Retry Failed Jobs
```
Database query → Get jobs where status='failed'
         ↓
Returns Y failed jobs
         ↓
Re-scrape those Y jobs → Update status on success/retry
```

### Benefits

- **Avoids Re-scraping**: Never download the same job details twice
- **Incremental Updates**: Run daily to catch only new listings
- **Resilient to Interruptions**: Resume exactly where you left off
- **Low Server Load**: Minimal HTTP requests to jobs.ie
- **Data Integrity**: Database primary key prevents duplicates
- **Easy Querying**: SQL queries for filtering, searching, analysis
- **Status Tracking**: Always know which jobs succeeded/failed/pending
- **Error Recovery**: Isolated failures don't affect entire scrape

### Example Workflow

```python
# Day 1: Initial scrape (Monday)
scraper.run()
# Result: 500 jobs found, 500 scraped, 0 skipped

# Day 2: Update scrape (Tuesday)
scraper.run()
# Result: 520 jobs found, 20 scraped, 500 skipped (already in DB)

# Day 3: After crash at job 15/25 new jobs (Wednesday)
scraper.run()
# Result: 535 jobs found, 10 scraped (resumes pending), 525 skipped

# Day 4: Retry failed jobs (Thursday)
failed_ids = scraper.db.get_failed_jobs()  # Returns 3 failed jobs
scraper.scrape_job_details(failed_ids)
# Result: 3 jobs re-attempted
```

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    jobs.ie Website                          │
│  https://www.jobs.ie/jobs/in-dublin?page=1,2,3...          │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ HTTP GET (with rate limiting)
                     ↓
          ┌──────────────────────┐
          │   PageNavigator      │
          │  - Fetch pages 1-N   │
          │  - Detect pagination │
          └──────────┬───────────┘
                     │
                     │ HTML responses
                     ↓
          ┌──────────────────────┐
          │  JobIDCollector      │
          │  - Parse job links   │
          │  - Extract job IDs   │
          └──────────┬───────────┘
                     │
                     │ List of job IDs (e.g., ['12345', '12346', ...])
                     ↓
          ┌──────────────────────┐
          │  DatabaseManager     │
          │  - Check existing    │
          │  - Filter new IDs    │
          │  - Insert pending    │
          └──────────┬───────────┘
                     │
                     │ New job IDs only
                     ↓
          ┌──────────────────────┐
          │  JobDetailScraper    │  ←─── For each job ID:
          │  - Fetch job page    │       1. HTTP GET job detail
          │  - Parse HTML        │       2. Extract all fields
          │  - Extract fields    │       3. Rate limit delay
          └──────────┬───────────┘
                     │
                     │ Job data dictionary
                     ↓
          ┌──────────────────────┐
          │  DatabaseManager     │
          │  - Insert job record │
          │  - Update status     │
          │  - Handle errors     │
          └──────────┬───────────┘
                     │
                     │ Persisted to disk
                     ↓
          ┌──────────────────────┐
          │   jobs.db (SQLite)   │
          │  - All job data      │
          │  - Status tracking   │
          │  - Timestamps        │
          └──────────────────────┘
```

## Pagination Strategy

### Detection Methods

1. **URL Pattern Analysis**
   ```
   Page 1: https://www.jobs.ie/jobs/in-dublin
   Page 2: https://www.jobs.ie/jobs/in-dublin?page=2
   Page 3: https://www.jobs.ie/jobs/in-dublin?page=3
   ```

2. **HTML Element Detection**
   - Look for "Next" button: `<a rel="next">` or `.pagination .next`
   - Look for page numbers: `.pagination .page-number`
   - Detect last page: Check for disabled "Next" button

3. **Duplicate Detection**
   - Track job IDs seen on each page
   - If current page has all duplicate IDs → reached the end

4. **HTTP Status Codes**
   - Page exists: HTTP 200
   - Page doesn't exist: HTTP 404 → stop pagination

### Implementation

```python
def iterate_pages(self):
    """Generator that yields page responses"""
    page = 1
    while True:
        url = f"{self.base_url}?page={page}"
        response = self.get_page(url)

        if not response or response.status_code != 200:
            break  # No more pages

        if not self.has_next_page(response):
            yield response
            break  # Last page

        yield response
        page += 1
```

## Error Handling Strategy

### Network Errors

```python
try:
    response = requests.get(url, timeout=10)
except requests.Timeout:
    # Retry with exponential backoff
except requests.ConnectionError:
    # Log error, skip job, mark as failed
```

### Parsing Errors

```python
try:
    title = soup.select_one('.job-title').get_text()
except AttributeError:
    # Selector not found, use default value
    title = "Unknown"
```

### Database Errors

```python
try:
    db.insert_job(job_data)
except sqlite3.IntegrityError:
    # Job already exists, skip or update
except sqlite3.OperationalError:
    # Database locked, retry after delay
```

### Status Tracking

```python
try:
    job_data = scraper.scrape_job(job_id)
    db.insert_job(job_data)
    db.mark_job_scraped(job_id, "success")
except Exception as e:
    db.mark_job_failed(job_id, str(e))
    logger.error(f"Failed to scrape {job_id}: {e}")
```

## Quick Start Implementation Order

### Phase 1: Foundation (Setup & Configuration)
1. **Project Setup**
   - Create directory structure
   - Install dependencies
   - Set up version control

2. **Website Inspection**
   - Manually browse jobs.ie/jobs/in-dublin
   - Inspect HTML structure with browser DevTools
   - Identify CSS selectors for all fields
   - Document pagination mechanism

3. **Configuration**
   - Update `Config.SELECTORS` with actual selectors
   - Set rate limits
   - Configure database path

### Phase 2: Core Components (Build Individual Classes)
4. **DatabaseManager**
   - Implement schema creation
   - Write CRUD methods
   - Test with sample data
   - Verify indexes work correctly

5. **HTMLParser**
   - Implement BeautifulSoup utilities
   - Test selector methods
   - Add text cleaning functions

6. **PageNavigator**
   - Implement page fetching
   - Add pagination detection
   - Test with 2-3 pages manually

### Phase 3: Data Collection (Scraping Logic)
7. **JobIDCollector**
   - Extract job links from listing page
   - Parse job IDs from URLs
   - Test with first page only

8. **Test ID Collection**
   - Run collector on all pages
   - Verify IDs are unique
   - Check database insertion works
   - Confirm deduplication logic

9. **JobDetailScraper**
   - Implement field extraction for each selector
   - Handle missing/optional fields gracefully
   - Test with 5-10 sample jobs

### Phase 4: Integration (Wire Everything Together)
10. **JobScraper**
    - Implement main workflow
    - Add deduplication logic
    - Wire all components together
    - Add logging and progress tracking

11. **Testing**
    - Test with 20 jobs (small sample)
    - Verify database structure
    - Check status tracking
    - Test resume functionality (interrupt mid-scrape)
    - Run full scrape

12. **Error Handling & Retry**
    - Test network error scenarios
    - Test parsing error handling
    - Verify retry failed jobs works
    - Check database error recovery

### Phase 5: Production (Polish & Deploy)
13. **Logging & Monitoring**
    - Add comprehensive logging
    - Create progress indicators
    - Add statistics reporting

14. **Documentation**
    - Write usage examples
    - Document configuration options
    - Create maintenance scripts

15. **Scheduling (Optional)**
    - Set up daily cron job or Task Scheduler
    - Add email notifications
    - Create backup scripts

## Rate Limiting & Performance

### Request Timing

```python
import time

def scrape_with_rate_limit(job_ids, delay=2.0):
    for job_id in job_ids:
        # Scrape job
        job_data = scraper.scrape_job(job_id)

        # Save to database
        db.insert_job(job_data)

        # Rate limit
        time.sleep(delay)  # 2 seconds between requests
```

### Optimization Strategies

1. **Connection Pooling**
   ```python
   session = requests.Session()  # Reuse connections
   ```

2. **Batch Database Commits**
   ```python
   # Commit every 50 jobs instead of each job
   if count % 50 == 0:
       conn.commit()
   ```

3. **Incremental Updates**
   - Only scrape new jobs (deduplication)
   - Skip already-scraped jobs automatically

4. **Resume Capability**
   - No need to re-collect IDs on resume
   - Query database for pending jobs

### Expected Performance

**Assumptions:**
- 500 jobs in Dublin area
- 2 seconds per job (rate limit)
- Network: ~500ms per request

**First Run:**
- Collect IDs: 5-10 minutes (paginating through listings)
- Scrape details: 500 jobs × 2 sec = ~17 minutes
- Total: ~25 minutes

**Daily Update (20 new jobs):**
- Collect IDs: 5-10 minutes
- Filter duplicates: <1 second (database query)
- Scrape details: 20 jobs × 2 sec = ~40 seconds
- Total: ~6 minutes

## Security & Best Practices

### User Agent

Always use a proper User-Agent:
```python
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}
```

### Rate Limiting

- Minimum 1-2 seconds between requests
- Respect HTTP 429 (Too Many Requests)
- Implement exponential backoff

### Data Privacy

- Don't scrape personal information (email, phone)
- Store only publicly available job listings
- Respect robots.txt directives

### Error Handling

- Never crash on single job failure
- Log errors for debugging
- Isolate failures (one job failure doesn't stop entire scrape)

---

**Document Purpose**: System architecture, database design, and implementation workflow
**Created**: 2026-01-22
**Target**: Python 3.8+ with SQLite 3
