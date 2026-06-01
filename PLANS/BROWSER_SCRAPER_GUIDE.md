# Browser-Driven Job Scraper Guide

This approach bypasses anti-bot protection by running the scraper **inside your real browser** while communicating with a local Python server to save the data.

## How It Works

```
┌─────────────────┐         ┌──────────────────┐         ┌──────────────┐
│  Your Browser   │────────▶│  JavaScript      │────────▶│  Local Flask │
│  (jobs.ie)      │         │  Scraper         │  HTTP   │  Server      │
│                 │◀────────│  (Console)       │◀────────│  :5000       │
└─────────────────┘         └──────────────────┘         └──────────────┘
        │                            │                            │
        │                            │                            ▼
        │                    Extracts data              ┌──────────────┐
        │                    from DOM                   │  SQLite DB   │
        │                                               │  jobs.db     │
        └───────────────────────────────────────────────┴──────────────┘
           Looks like a real user browsing
```

**Advantages:**
- ✅ Bypasses Cloudflare and anti-bot protection
- ✅ Uses your real browser session
- ✅ Can handle JavaScript-rendered content
- ✅ Fully automated pagination
- ✅ Respects rate limits naturally
- ✅ Real-time monitoring dashboard

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This installs Flask and Flask-CORS for the local server.

### 2. Start the Server

```bash
python scraper_server.py
```

You should see:
```
🚀 Job Scraper Server Starting
================================================================================

1. Server running at: http://localhost:5000
2. Open this URL in your browser to see the monitoring dashboard
3. Then open jobs.ie and run the browser script from browser_extract.js

Press Ctrl+C to stop

 * Running on http://127.0.0.1:5000
```

### 3. Open Monitoring Dashboard

Open http://localhost:5000 in a browser tab. You'll see a real-time dashboard showing:
- Current page being scraped
- Jobs found per page
- Total jobs extracted
- Database statistics
- Control buttons (Stop/Resume)

### 4. Navigate to Jobs.ie

In a **different browser tab**, open:
https://www.jobs.ie/jobs/in-dublin

### 5. Run the Browser Script

1. Press **F12** to open DevTools
2. Go to the **Console** tab
3. Copy the entire contents of `browser_extract.js`
4. Paste into the console
5. Press **Enter**

### 6. Watch It Work!

The script will:
- ✅ Create a floating UI in the top-right corner
- ✅ Extract all jobs on the current page
- ✅ Send data to your local server
- ✅ Automatically click "Next" and continue
- ✅ Stop when all pages are scraped

**You'll see:**
- Floating scraper UI on the jobs.ie page
- Real-time logs in browser console
- Live updates on the monitoring dashboard (http://localhost:5000)
- Job data being saved to `./data/jobs.db`

## Controls

### Browser UI
- **Stop Button**: Stops the scraper immediately

### Monitoring Dashboard
- **Resume**: Restart scraping if stopped
- **Stop**: Stop scraping from server side

### Manual Control
In browser console, you can run:
```javascript
window.scraperStop()  // Stop scraping
```

## Configuration

Edit `browser_extract.js` to customize:

```javascript
const CONFIG = {
    SERVER_URL: 'http://localhost:5000',  // Server address
    PAGE_DELAY: 2000,   // Wait 2s between pages (increase to be more polite)
    SCROLL_DELAY: 500,  // Wait for lazy loading
    MAX_PAGES: 50       // Safety limit (increase if needed)
};
```

## Troubleshooting

### "Server not running" alert
**Problem**: Browser can't connect to local server

**Solution**:
```bash
# Make sure server is running
python scraper_server.py

# Check it's accessible
curl http://localhost:5000/api/status
```

### No jobs extracted
**Problem**: CSS selectors don't match the page structure

**Solution**:
1. Open DevTools on jobs.ie
2. Inspect a job listing element
3. Note the HTML structure
4. Update the `extractJobs()` function in `browser_extract.js`
5. Specifically update lines 162-201 with correct selectors

### Pagination not working
**Problem**: Script can't find the "Next" button

**Solution**:
1. Inspect the pagination element on jobs.ie
2. Add the correct selector to the `selectors` array in `goToNextPage()` (line 257)
3. Re-run the script

### CORS errors
**Problem**: Browser blocks cross-origin requests

**Solution**:
This shouldn't happen since we use flask-cors, but if it does:
- Make sure `flask-cors` is installed: `pip install flask-cors`
- Server already includes `CORS(app)` to allow all origins

## Viewing Results

### Monitor in Real-Time
Watch http://localhost:5000 dashboard while scraping

### Check Database
```bash
# View stats
sqlite3 data/jobs.db "SELECT COUNT(*) as total FROM jobs"

# View recent jobs
sqlite3 data/jobs.db "SELECT title, company, location FROM jobs LIMIT 10"

# Export to CSV
python -m src.main --export-csv
# Output: data/jobs_export.csv
```

### Python Access
```python
from src.database import DatabaseManager
from src.config import Config

db = DatabaseManager(Config.DATABASE_PATH)
stats = db.get_stats()
print(stats)  # {'total': 150, 'success': 150, 'failed': 0, 'pending': 0}
```

## Advanced Usage

### Scrape Specific Location
Modify the URL in step 4:
- https://www.jobs.ie/jobs/in-cork
- https://www.jobs.ie/jobs/in-galway
- https://www.jobs.ie/jobs/software-engineer/in-dublin

### Extract More Details
Edit `extractJobs()` function to capture additional fields:
```javascript
// Add custom extractors
const descEl = container.querySelector('.job-description');
if (descEl) job.description = descEl.textContent.trim();

const salaryEl = container.querySelector('.salary-info');
if (salaryEl) job.salary = salaryEl.textContent.trim();
```

### Rate Limiting
To be more respectful to the server, increase delays:
```javascript
const CONFIG = {
    PAGE_DELAY: 5000,   // 5 seconds between pages
    SCROLL_DELAY: 1000, // 1 second for lazy load
    // ...
};
```

### Resume Scraping
If scraping stops, you can resume:
1. The database tracks which jobs already exist
2. Just run the script again - it will skip duplicates
3. Or start from a specific page by modifying `currentPage` variable

## File Structure

```
JOBSPARSER/
├── scraper_server.py          # Flask server (run this first)
├── browser_extract.js         # Browser script (paste in console)
├── BROWSER_SCRAPER_GUIDE.md   # This file
├── requirements.txt           # Updated with Flask
├── data/
│   └── jobs.db               # SQLite database (auto-created)
└── src/
    ├── database.py           # Used by server
    └── config.py             # Database path config
```

## Why This Approach Works

**Traditional scraping fails because:**
- Cloudflare detects automated requests
- Missing browser fingerprints
- No JavaScript execution
- Suspicious request patterns

**This approach succeeds because:**
- ✅ Runs in your real browser with valid session
- ✅ Has all browser fingerprints and cookies
- ✅ JavaScript executes normally
- ✅ Looks identical to human browsing
- ✅ Natural delays between requests
- ✅ Real mouse/scroll events can occur

## Comparison with Other Methods

| Method | Bypasses Protection | Automated | Easy Setup |
|--------|-------------------|-----------|------------|
| **Browser Script** | ✅ Yes | ✅ Yes | ✅ Easy |
| requests + BeautifulSoup | ❌ No | ✅ Yes | ✅ Easy |
| Playwright/Selenium | ⚠️ Sometimes | ✅ Yes | ⚠️ Complex |
| Manual HTML Saving | ✅ Yes | ❌ No | ✅ Easy |
| API (Adzuna) | ✅ N/A | ✅ Yes | ⚠️ Requires signup |

## Next Steps

1. **Start Server**: `python scraper_server.py`
2. **Open Dashboard**: http://localhost:5000
3. **Open Jobs.ie**: https://www.jobs.ie/jobs/in-dublin
4. **Run Script**: Paste `browser_extract.js` in console
5. **Watch It Work**: Monitor the dashboard and browser UI

The scraper will run automatically and save all jobs to the database!
