/**
 * Browser-Based Job Scraper with Server Integration
 *
 * Prerequisites:
 * 1. Start the local server: python scraper_server.py
 * 2. Open http://localhost:5000 to see the monitoring dashboard
 * 3. Navigate to https://www.jobs.ie/jobs/in-dublin
 * 4. Open DevTools (F12) → Console tab
 * 5. Paste this entire script and press Enter
 *
 * The script will automatically:
 * - Extract all jobs on the current page
 * - Send data to local server
 * - Navigate to next page
 * - Repeat until all pages are scraped
 */

(function() {
    'use strict';

    const CONFIG = {
        SERVER_URL: 'https://localhost:5000',  // HTTPS to avoid mixed content errors
        PAGE_DELAY: 2000,  // 2 seconds between pages
        SCROLL_DELAY: 500,  // Time to wait for lazy loading
        MAX_PAGES: 50      // Safety limit
    };

    let currentPage = 1;
    let isRunning = true;
    let totalExtracted = 0;

    // Create floating UI
    function createUI() {
        const ui = document.createElement('div');
        ui.id = 'scraper-ui';
        ui.innerHTML = `
            <style>
                #scraper-ui {
                    position: fixed;
                    top: 20px;
                    right: 20px;
                    background: #1e1e1e;
                    color: #d4d4d4;
                    padding: 20px;
                    border-radius: 8px;
                    box-shadow: 0 4px 12px rgba(0,0,0,0.3);
                    font-family: monospace;
                    font-size: 12px;
                    z-index: 999999;
                    min-width: 300px;
                }
                #scraper-ui h3 {
                    margin: 0 0 15px 0;
                    color: #4ec9b0;
                    font-size: 14px;
                }
                .scraper-stat {
                    display: flex;
                    justify-content: space-between;
                    padding: 5px 0;
                    border-bottom: 1px solid #3e3e42;
                }
                .scraper-label { color: #9cdcfe; }
                .scraper-value {
                    color: #4ec9b0;
                    font-weight: bold;
                }
                .scraper-status {
                    margin: 15px 0;
                    padding: 10px;
                    background: #252526;
                    border-radius: 4px;
                    text-align: center;
                }
                .scraper-buttons {
                    display: flex;
                    gap: 10px;
                    margin-top: 15px;
                }
                .scraper-btn {
                    flex: 1;
                    background: #0e639c;
                    color: white;
                    border: none;
                    padding: 8px;
                    border-radius: 4px;
                    cursor: pointer;
                    font-family: monospace;
                }
                .scraper-btn:hover { background: #1177bb; }
                .scraper-btn.stop {
                    background: #d16969;
                }
                .scraper-btn.stop:hover { background: #f14c4c; }
                .scraper-log {
                    margin-top: 15px;
                    padding: 10px;
                    background: #252526;
                    border-radius: 4px;
                    max-height: 150px;
                    overflow-y: auto;
                    font-size: 10px;
                }
                .log-entry {
                    padding: 2px 0;
                    color: #858585;
                }
                .log-entry.success { color: #4ec9b0; }
                .log-entry.error { color: #f48771; }
            </style>
            <h3>🤖 Job Scraper</h3>
            <div class="scraper-stat">
                <span class="scraper-label">Page:</span>
                <span class="scraper-value" id="scraper-page">1</span>
            </div>
            <div class="scraper-stat">
                <span class="scraper-label">Jobs Found:</span>
                <span class="scraper-value" id="scraper-jobs">0</span>
            </div>
            <div class="scraper-stat">
                <span class="scraper-label">Total Extracted:</span>
                <span class="scraper-value" id="scraper-total">0</span>
            </div>
            <div class="scraper-status" id="scraper-status">
                Ready to start
            </div>
            <div class="scraper-buttons">
                <button class="scraper-btn stop" onclick="window.scraperStop()">⏹️ Stop</button>
            </div>
            <div class="scraper-log" id="scraper-log"></div>
        `;
        document.body.appendChild(ui);
    }

    function log(message, type = 'info') {
        const logEl = document.getElementById('scraper-log');
        const entry = document.createElement('div');
        entry.className = `log-entry ${type}`;
        const time = new Date().toLocaleTimeString();
        entry.textContent = `[${time}] ${message}`;
        logEl.insertBefore(entry, logEl.firstChild);
        console.log(`[Scraper] ${message}`);
    }

    function updateUI(data) {
        document.getElementById('scraper-page').textContent = data.page || currentPage;
        document.getElementById('scraper-jobs').textContent = data.jobs || 0;
        document.getElementById('scraper-total').textContent = totalExtracted;
        document.getElementById('scraper-status').textContent = data.status || 'Running...';
    }

    // Extract job data from current page
    function extractJobs() {
        log('Extracting jobs from current page...');

        // Scroll to load any lazy-loaded content
        window.scrollTo(0, document.body.scrollHeight);

        const jobs = [];

        // Find all job links - adjust selectors based on actual site structure
        const jobElements = document.querySelectorAll('a[href*="/job/"]');

        log(`Found ${jobElements.length} job elements`);

        jobElements.forEach(el => {
            try {
                const url = el.href;
                const jobId = url.split('/job/')[1]?.split('?')[0]?.split('/')[0];

                if (!jobId || jobs.find(j => j.id === jobId)) return;

                // Try to extract as much info as possible from the listing
                // These selectors may need adjustment based on actual HTML
                const container = el.closest('div, li, article');

                const job = {
                    id: jobId,
                    url: url,
                    title: el.textContent.trim() || 'N/A',
                    company: '',
                    location: '',
                    salary: '',
                    type: '',
                    posted: '',
                    description: ''
                };

                // Try to find company, location, etc. in parent container
                if (container) {
                    // Look for common patterns
                    const companyEl = container.querySelector('[class*="company"], [class*="employer"]');
                    if (companyEl) job.company = companyEl.textContent.trim();

                    const locationEl = container.querySelector('[class*="location"]');
                    if (locationEl) job.location = locationEl.textContent.trim();

                    const salaryEl = container.querySelector('[class*="salary"]');
                    if (salaryEl) job.salary = salaryEl.textContent.trim();
                }

                jobs.push(job);
            } catch (e) {
                console.warn('Error extracting job:', e);
            }
        });

        log(`Extracted ${jobs.length} unique jobs`, 'success');
        return jobs;
    }

    // Send jobs to local server
    async function sendToServer(jobs) {
        try {
            log('Sending data to server...');

            const response = await fetch(`${CONFIG.SERVER_URL}/api/jobs`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    jobs: jobs,
                    page: currentPage
                })
            });

            if (!response.ok) {
                throw new Error(`Server returned ${response.status}`);
            }

            const result = await response.json();
            log(`Server: ${result.new_jobs} new jobs added`, 'success');

            totalExtracted += jobs.length;
            updateUI({
                page: currentPage,
                jobs: jobs.length,
                status: `✓ Page ${currentPage} complete`
            });

            return result;
        } catch (error) {
            log(`Error sending to server: ${error.message}`, 'error');
            log('Make sure server is running: python scraper_server.py', 'error');
            return null;
        }
    }

    // Find and click next page button
    function goToNextPage() {
        log('Looking for next page...');

        // Try multiple selector strategies
        const selectors = [
            'a[rel="next"]',
            '.pagination a.next',
            '.pagination li.next a',
            'a[aria-label*="Next"]',
            'button[aria-label*="Next"]',
            'a:has-text("Next")',
            '.pager a.next'
        ];

        for (const selector of selectors) {
            try {
                const nextButton = document.querySelector(selector);
                if (nextButton && !nextButton.classList.contains('disabled')) {
                    log(`Found next button: ${selector}`, 'success');
                    nextButton.click();
                    return true;
                }
            } catch (e) {
                // Selector might not work in all browsers
            }
        }

        // Try to find by text content
        const links = Array.from(document.querySelectorAll('a'));
        const nextLink = links.find(a =>
            /next|›|→|>>/i.test(a.textContent) &&
            !a.classList.contains('disabled')
        );

        if (nextLink) {
            log('Found next link by text', 'success');
            nextLink.click();
            return true;
        }

        log('No next page found - reached end', 'error');
        return false;
    }

    // Main scraping loop
    async function scrapePage() {
        if (!isRunning) {
            log('Scraping stopped by user', 'error');
            updateUI({ status: '⏹️ Stopped' });
            return;
        }

        if (currentPage > CONFIG.MAX_PAGES) {
            log(`Reached max pages limit (${CONFIG.MAX_PAGES})`, 'error');
            updateUI({ status: '✓ Complete (max pages)' });
            return;
        }

        log(`=== Scraping page ${currentPage} ===`, 'success');
        updateUI({ status: `⏳ Scraping page ${currentPage}...` });

        // Wait for page to load
        await new Promise(resolve => setTimeout(resolve, CONFIG.SCROLL_DELAY));

        // Extract jobs
        const jobs = extractJobs();

        if (jobs.length === 0) {
            log('No jobs found on this page', 'error');
            updateUI({ status: '✓ Complete (no more jobs)' });
            return;
        }

        // Send to server
        const result = await sendToServer(jobs);

        if (!result) {
            log('Failed to send data to server', 'error');
            updateUI({ status: '❌ Server error' });
            return;
        }

        // Check if server wants us to continue
        if (result.command === 'stop') {
            log('Server requested stop', 'error');
            updateUI({ status: '⏹️ Stopped by server' });
            return;
        }

        // Go to next page
        log(`Waiting ${CONFIG.PAGE_DELAY}ms before next page...`);
        await new Promise(resolve => setTimeout(resolve, CONFIG.PAGE_DELAY));

        currentPage++;
        const hasNextPage = goToNextPage();

        if (!hasNextPage) {
            log('All pages scraped!', 'success');
            updateUI({ status: '✅ Complete!' });
            return;
        }

        // Continue with next page
        log('Waiting for next page to load...');
        await new Promise(resolve => setTimeout(resolve, CONFIG.PAGE_DELAY));

        // Recursive call for next page
        scrapePage();
    }

    // Stop function (exposed globally)
    window.scraperStop = function() {
        isRunning = false;
        log('Stop requested', 'error');
    };

    // Initialize and start
    async function init() {
        console.log('='.repeat(80));
        console.log('🤖 Job Scraper Starting');
        console.log('='.repeat(80));

        // Check if server is running
        console.log(`Attempting to connect to ${CONFIG.SERVER_URL}...`);

        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 5000);

            const response = await fetch(`${CONFIG.SERVER_URL}/api/status`, {
                signal: controller.signal,
                mode: 'cors',
                cache: 'no-cache'
            });

            clearTimeout(timeoutId);

            if (!response.ok) {
                throw new Error(`Server returned status ${response.status}`);
            }

            const data = await response.json();
            console.log('✓ Server connected!', data);

            createUI();
            log('✓ Connected to server', 'success');
            log('UI initialized', 'success');
            log('Starting scraper in 2 seconds...', 'success');

            await new Promise(resolve => setTimeout(resolve, 2000));
            scrapePage();

        } catch (e) {
            console.error('Connection error:', e);

            let errorMsg = '⚠️ Cannot connect to server!\n\n';

            if (e.name === 'AbortError') {
                errorMsg += 'Error: Connection timeout\n\n';
            } else if (e.message.includes('Failed to fetch')) {
                errorMsg += 'Error: Network error - server not responding\n\n';
            } else {
                errorMsg += `Error: ${e.message}\n\n`;
            }

            errorMsg += 'Troubleshooting:\n';
            errorMsg += '1. Make sure server is running:\n';
            errorMsg += '   python scraper_server.py\n\n';
            errorMsg += '2. Test server in terminal:\n';
            errorMsg += '   curl http://localhost:5000/api/status\n\n';
            errorMsg += '3. Check browser console (F12) for detailed errors\n\n';
            errorMsg += '4. Try opening http://localhost:5000 in another tab\n\n';
            errorMsg += 'Server URL: ' + CONFIG.SERVER_URL;

            alert(errorMsg);

            // Log detailed error to console
            console.log('\n=== DEBUG INFO ===');
            console.log('Server URL:', CONFIG.SERVER_URL);
            console.log('Error type:', e.name);
            console.log('Error message:', e.message);
            console.log('Full error:', e);
            console.log('\nTry manually running in console:');
            console.log(`fetch('${CONFIG.SERVER_URL}/api/status').then(r => r.json()).then(console.log)`);
        }
    }

    // Start the scraper
    init();

})();
