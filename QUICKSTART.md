# Quick Start Guide

## Installation

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Verify installation**:
```bash
python test_scraper.py
```

## Important: Update CSS Selectors

Before running the scraper, you MUST inspect jobs.ie and update the CSS selectors in `src/config.py`:

1. Open https://www.jobs.ie/jobs/in-dublin in your browser
2. Right-click on a job listing → Inspect Element
3. Find the CSS selectors for:
   - Job listing container
   - Job link
   - Pagination elements
   - Job title, company, location, etc.
4. Update `Config.SELECTORS` in [src/config.py](src/config.py)

## Usage

### Basic Scraping

Run full scraping pipeline:
```bash
python -m src.main
```

### Command Options

```bash
# Show statistics
python -m src.main --stats

# Retry failed jobs
python -m src.main --retry

# Resume pending jobs
python -m src.main --resume

# Export to CSV
python -m src.main --export-csv

# Export to JSON
python -m src.main --export-json

# Show help
python -m src.main --help
```

## Workflow

### First Run
```bash
# 1. Run the scraper
python -m src.main

# This will:
# - Collect all job IDs from listing pages
# - Scrape details for each job
# - Save to ./data/jobs.db
```

### Daily Updates
```bash
# Run again to get only new jobs
python -m src.main

# The scraper will:
# - Find new job listings
# - Skip already-scraped jobs
# - Only scrape the new ones
```

### After Interruption
```bash
# Resume where you left off
python -m src.main --resume
```

### Retry Failed Jobs
```bash
# Retry jobs that failed during scraping
python -m src.main --retry
```

## Database

Jobs are stored in SQLite: `./data/jobs.db`

View with:
- DB Browser for SQLite (https://sqlitebrowser.org/)
- Command line: `sqlite3 data/jobs.db`

Query examples:
```sql
-- Count total jobs
SELECT COUNT(*) FROM jobs;

-- View successful jobs
SELECT title, company, salary FROM jobs WHERE scrape_status = 'success';

-- Check failed jobs
SELECT job_id, error_message FROM jobs WHERE scrape_status = 'failed';

-- Search by company
SELECT * FROM jobs WHERE company LIKE '%Google%';
```

## Exports

Export data to CSV or JSON:

```bash
# Export to CSV
python -m src.main --export-csv
# Output: ./data/jobs_export.csv

# Export to JSON
python -m src.main --export-json
# Output: ./data/jobs_export.json
```

## Troubleshooting

### No jobs found
- **Issue**: CSS selectors are incorrect
- **Fix**: Inspect jobs.ie and update selectors in [src/config.py](src/config.py)

### Connection errors
- **Issue**: Network problems or rate limiting
- **Fix**: Increase `RATE_LIMIT_DELAY` in config.py

### All jobs marked as failed
- **Issue**: Job detail page structure doesn't match selectors
- **Fix**: Inspect individual job pages and update detail selectors

## File Structure

```
JOBSPARSER/
├── src/
│   ├── main.py           # Entry point
│   ├── scraper.py        # Main orchestrator
│   ├── navigator.py      # Pagination
│   ├── collector.py      # ID collection
│   ├── detail_scraper.py # Detail extraction
│   ├── parser.py         # HTML utilities
│   ├── database.py       # SQLite manager
│   ├── config.py         # ⚠️ UPDATE SELECTORS HERE
│   └── utils/            # Utility functions
├── data/
│   ├── jobs.db          # SQLite database
│   └── jobs_export.csv  # CSV exports
├── logs/
│   └── scraper.log      # Logs
├── test_scraper.py      # Test script
└── requirements.txt     # Dependencies
```

## Next Steps

1. ✅ Install dependencies (`pip install -r requirements.txt`)
2. ✅ Run tests (`python test_scraper.py`)
3. ⚠️ **Update CSS selectors in [src/config.py](src/config.py)**
4. Run scraper (`python -m src.main`)
5. View results in database or export to CSV

## Support

See documentation:
- [README.md](README.md) - Full user guide
- [technical-breakdown.md](technical-breakdown.md) - Developer reference
- [architecture-plan.md](architecture-plan.md) - System design
