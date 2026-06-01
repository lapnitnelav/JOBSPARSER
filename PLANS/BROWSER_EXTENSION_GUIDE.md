# Browser Extension Installation Guide

This guide shows how to install the job scraper as a browser extension using Tampermonkey.

## Why Use an Extension?

**Manual Script (Console):**
- ❌ Must paste code every time
- ❌ Lost on page refresh
- ❌ Error-prone

**Browser Extension:**
- ✅ Automatically loads on jobs.ie
- ✅ One-click start/stop
- ✅ Persistent across sessions
- ✅ Professional workflow
- ✅ Easy to toggle on/off

## Step-by-Step Installation

### 1. Install Tampermonkey

Choose your browser:

**Chrome/Edge:**
1. Visit https://www.tampermonkey.net/
2. Click "Download" → Select your browser
3. Or install from Chrome Web Store: https://chrome.google.com/webstore/detail/tampermonkey/dhdgffkkebhmkfjojejmpbldmpobfkfo

**Firefox:**
1. Visit https://www.tampermonkey.net/
2. Click "Download" → Firefox
3. Or install from Firefox Add-ons: https://addons.mozilla.org/en-US/firefox/addon/tampermonkey/

**Safari:**
1. Visit https://www.tampermonkey.net/
2. Click "Download" → Safari
3. Or install from App Store

### 2. Install the Userscript

**Method A: Direct Install (Easiest)**
1. Open `jobs-scraper.user.js` in a text editor
2. Copy all the content (Ctrl+A, Ctrl+C)
3. Click the Tampermonkey icon in your browser toolbar
4. Select "Create a new script..."
5. Delete any existing code
6. Paste the copied content
7. Click File → Save (or Ctrl+S)

**Method B: From File**
1. Click Tampermonkey icon → Dashboard
2. Click the "+" tab to create new script
3. Click File → Import from file
4. Select `jobs-scraper.user.js`
5. Click Install

### 3. Verify Installation

1. Click Tampermonkey icon in toolbar
2. You should see "Jobs.ie Scraper" with a green indicator
3. Verify it's enabled (checkbox should be checked)

### 4. Start the Server

```bash
python scraper_server.py
```

Server starts at https://localhost:5000

### 5. Use the Scraper

1. Navigate to https://www.jobs.ie/jobs/in-dublin (or any jobs.ie page)
2. **The scraper UI appears automatically** in the top-right corner!
3. Click **▶️ Start** button
4. Watch it scrape all pages automatically
5. Monitor progress in real-time

## Using the Extension

### UI Controls

The floating UI appears on any jobs.ie page:

```
┌─────────────────────────┐
│  🤖 Job Scraper      − │
├─────────────────────────┤
│  Page: 1               │
│  Jobs Found: 25        │
│  Total Extracted: 25   │
├─────────────────────────┤
│  ✓ Page 1 complete     │
├─────────────────────────┤
│  [▶️ Start] [⏹️ Stop]   │
├─────────────────────────┤
│  Log:                  │
│  [12:30] Connected     │
│  [12:31] Extracting... │
└─────────────────────────┘
```

**Buttons:**
- **Start** (▶️) - Begin scraping
- **Stop** (⏹️) - Pause scraping
- **Minimize** (−) - Collapse UI

### Keyboard Shortcuts

In browser console:
```javascript
window.scraperStart()  // Start scraping
window.scraperStop()   // Stop scraping
```

### Configuration

Edit settings in the userscript (Tampermonkey Dashboard → Jobs.ie Scraper → Edit):

```javascript
const CONFIG = {
    SERVER_URL: 'https://localhost:5000',  // Server address
    PAGE_DELAY: 2000,   // Wait 2s between pages
    SCROLL_DELAY: 500,  // Wait for lazy loading
    MAX_PAGES: 50,      // Safety limit
    AUTO_START: false   // Set true to auto-start on page load
};
```

**Auto-Start Mode:**
Set `AUTO_START: true` to automatically begin scraping when you visit jobs.ie (use with caution!)

## Managing the Extension

### Enable/Disable

**Temporarily disable:**
1. Click Tampermonkey icon
2. Toggle "Jobs.ie Scraper" checkbox

**Permanently disable:**
1. Tampermonkey icon → Dashboard
2. Find "Jobs.ie Scraper"
3. Click toggle switch to disable

### Update the Script

1. Edit `jobs-scraper.user.js` locally
2. Tampermonkey icon → Dashboard
3. Click "Jobs.ie Scraper"
4. Replace code with updated version
5. Save

### Uninstall

1. Tampermonkey icon → Dashboard
2. Find "Jobs.ie Scraper"
3. Click trash icon
4. Confirm deletion

## Troubleshooting

### Extension Not Loading

**Problem:** UI doesn't appear on jobs.ie

**Solutions:**
1. Check Tampermonkey icon - is the script enabled?
2. Refresh the page (F5)
3. Check browser console (F12) for errors
4. Verify the `@match` pattern includes your URL:
   ```javascript
   // @match        https://www.jobs.ie/jobs/*
   ```

### Server Connection Fails

**Problem:** "Cannot connect to server" error

**Solutions:**
1. Make sure server is running:
   ```bash
   python scraper_server.py
   ```

2. Test server in new tab:
   - Open https://localhost:5000
   - Accept security warning
   - Dashboard should load

3. Check HTTPS certificate:
   - First visit to localhost requires accepting self-signed cert
   - Click "Advanced" → "Proceed to localhost"

### Script Conflicts

**Problem:** Other scripts interfering

**Solutions:**
1. Temporarily disable other userscripts
2. Check browser console for errors
3. Adjust `@run-at` directive:
   ```javascript
   // @run-at       document-idle
   // Options: document-start, document-body, document-end, document-idle
   ```

### Page Not Navigating

**Problem:** Script doesn't click "Next" button

**Solutions:**
1. jobs.ie might have changed their HTML structure
2. Inspect the pagination element (F12)
3. Update selectors in the userscript:
   ```javascript
   const selectors = [
       'a[rel="next"]',
       '.pagination a.next',
       // Add your custom selector here
   ];
   ```

## Advanced Usage

### Multiple Site Support

To scrape other job sites, add additional `@match` patterns:

```javascript
// @match        https://www.jobs.ie/jobs/*
// @match        https://www.indeed.ie/jobs*
// @match        https://ie.indeed.com/jobs*
```

Then adjust selectors to work with different sites.

### Custom Styling

Edit the `<style>` section in the script to customize appearance:

```javascript
#scraper-ui {
    position: fixed;
    top: 20px;      // Change position
    right: 20px;
    background: #1e1e1e;  // Change color
    // ... more styles
}
```

### Logging

All actions are logged to browser console. Open console (F12) to see detailed logs:

```
[Scraper] Extracting jobs from current page...
[Scraper] Found 25 job elements
[Scraper] Extracted 25 unique jobs
[Scraper] Sending data to server...
[Scraper] Server: 15 new jobs added
```

### Export Settings

To backup or share your configuration:
1. Tampermonkey Dashboard
2. Click "Jobs.ie Scraper"
3. Click "Export" button
4. Save `.user.js` file

## Comparison: Manual vs Extension

| Feature | Manual Console Script | Browser Extension |
|---------|----------------------|------------------|
| **Installation** | Copy/paste each time | One-time install |
| **Persistence** | Lost on refresh | Always available |
| **UI** | Floating overlay | Floating overlay |
| **Updates** | Re-paste manually | Edit once |
| **Convenience** | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Control** | Start/Stop | Start/Stop + Auto |
| **Best For** | Testing | Regular use |

## Security Notes

**Is this safe?**
- ✅ Open source - you can read all the code
- ✅ Only runs on jobs.ie (controlled by `@match`)
- ✅ Only sends data to YOUR local server
- ✅ No external connections (except jobs.ie and localhost)
- ✅ Tampermonkey is trusted by millions

**Permissions:**
- `@grant none` - Script has no special permissions
- Runs in standard page context
- Can't access browser data outside current page

## Next Steps

1. ✅ Install Tampermonkey
2. ✅ Install userscript (`jobs-scraper.user.js`)
3. ✅ Start server (`python scraper_server.py`)
4. ✅ Visit jobs.ie - UI appears automatically
5. ✅ Click Start and watch it work!

See [BROWSER_SCRAPER_GUIDE.md](BROWSER_SCRAPER_GUIDE.md) for more details on the scraping system.
