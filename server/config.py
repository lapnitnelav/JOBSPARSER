"""
Configuration for Jobs.ie scraper
"""


class Config:
    # URLs
    BASE_URL = "https://www.jobs.ie/jobs/in-dublin"
    JOB_DETAIL_URL_TEMPLATE = "https://www.jobs.ie/job/{job_id}"

    # CSS Selectors - IMPORTANT: Update these after inspecting jobs.ie website
    # To find selectors: Open jobs.ie in browser, right-click > Inspect Element
    SELECTORS = {
        # Listing page selectors
        'job_listing': '.job-item',  # TODO: Update with actual selector
        'job_link': 'a.job-link',  # TODO: Update with actual selector
        'next_page': '.pagination .next',  # TODO: Update with actual selector

        # Detail page selectors
        'title': 'h1.job-title',  # TODO: Update with actual selector
        'company': '.company-name',  # TODO: Update with actual selector
        'location': '.job-location',  # TODO: Update with actual selector
        'salary': '.salary-info',  # TODO: Update with actual selector
        'job_type': '.job-type',  # TODO: Update with actual selector
        'posted_date': '.posted-date',  # TODO: Update with actual selector
        'description': '.job-description',  # TODO: Update with actual selector
        'requirements': '.requirements-list li',  # TODO: Update with actual selector
        'benefits': '.benefits-list li'  # TODO: Update with actual selector
    }

    # Request Settings
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
    }

    REQUEST_TIMEOUT = 10  # seconds
    RATE_LIMIT_DELAY = 2  # seconds between requests
    BATCH_COMMIT_SIZE = 50  # commit to DB every N jobs

    # Database Settings
    DATABASE_PATH = './data/jobs.db'

    # Export Settings
    OUTPUT_DIR = './data'
    EXPORT_CSV = './data/jobs_export.csv'
    EXPORT_JSON = './data/jobs_export.json'

    # Logging
    LOG_FILE = './logs/scraper.log'
    LOG_LEVEL = 'INFO'
