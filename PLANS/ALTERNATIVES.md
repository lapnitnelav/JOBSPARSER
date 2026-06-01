# Alternative Data Collection Methods

Since jobs.ie has strong anti-bot protection that blocks automated scraping, here are viable alternatives:

## ✅ Option 1: Adzuna API (Recommended)

**Pros:**
- Official API, won't get blocked
- Covers Irish job market including many jobs.ie listings
- Free tier: 250 API calls/month
- Legal and ethical

**Setup:**
1. Sign up at https://developer.adzuna.com/
2. Get your App ID and App Key (free)
3. Update credentials in `src/adzuna_scraper.py`
4. Run: `python src/adzuna_scraper.py`

**Coverage:**
- 50 jobs per API call
- 250 calls/month = 12,500 jobs/month on free tier

## ✅ Option 2: Manual HTML + Offline Parsing

**Pros:**
- Works with any website protection
- No API limits
- Full control

**Process:**
1. Open jobs.ie in your regular browser
2. Browse pages normally
3. Save each page: `Ctrl+S` → "Webpage, Complete"
4. Put files in `./data/saved_pages/`
5. Run: `python parse_saved_html.py`

**For job details:**
- Click into each job
- Save the page
- Script will parse all saved HTML files

## ✅ Option 3: Browser Console Extraction

**Pros:**
- No installation needed
- Runs in real browser with your session
- Can handle dynamic content

**Usage:**
1. Open jobs.ie in browser
2. Press `F12` (DevTools)
3. Go to Console tab
4. Copy/paste code from `browser_extract.js`
5. Press Enter
6. Downloads `jobs_extracted.json` automatically

## ✅ Option 4: Browser Extension

Create a simple Chrome/Firefox extension that extracts data as you browse. Let me know if you want this approach.

## Option 5: Other Job APIs

**Indeed API**
- https://indeed.com/
- Covers Irish market

**RapidAPI Job Listings**
- https://rapidapi.com/
- Multiple job board aggregators

**TheJobsAPI**
- https://thejobsapi.com/
- Aggregates multiple sources

## Recommendation

**For production use:** Go with Adzuna API (Option 1)
- Professional, reliable, legal
- Good coverage of Irish jobs
- Free tier is generous

**For quick/manual use:** Browser console script (Option 3)
- Fastest to get started
- No setup required
- Good for occasional use

**For full control:** Manual HTML saving (Option 2)
- Works regardless of protection
- Can get every detail
- More manual work

## Next Steps

Which approach would you like to pursue? I can help set up any of these options.
