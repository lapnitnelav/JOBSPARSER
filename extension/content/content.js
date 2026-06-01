// Content script for Jobs.ie Scraper extension
// Persists state across page navigations using chrome.storage

(function() {
  'use strict';

  const STORAGE_KEY = 'scraperState';
  const JOBS_KEY = 'collectedJobs';
  const DETAIL_QUEUE_KEY = 'detailQueue';
  const BATCH_SIZE_KEY = 'lastBatchSize';
  const DELAY_BASE_KEY = 'delayBase';

  let config = {
    serverUrl: 'https://localhost:5000',
    pageDelay: 2000,
    scrollDelay: 500,
    maxPages: 50,
    detailDelay: 1500,  // Delay between navigating to detail pages
    detailLimit: 50,    // Max jobs to fetch for detail scraping
    delayBase: 30       // Base delay in seconds (actual delay will be ±10 seconds)
  };

  let state = {
    isRunning: false,
    currentPage: 1,
    totalJobs: 0,
    newJobs: 0,
    status: 'Ready',
    sessionId: null,
    // Detail scraping state
    isScrapingDetails: false,
    detailIndex: 0,
    detailsScraped: 0,
    detailTotal: 0
  };

  // Queue of jobs to scrape details for
  let detailQueue = [];

  // Collected jobs for listing scraping
  let collectedJobs = [];

  // Check if current page is a job detail page
  function isJobDetailPage() {
    const url = window.location.href;
    // Job detail pages: /job/something-job123456
    // Listing pages: /jobs/in-dublin or /jobs/keyword
    return url.includes('/job/') && !url.includes('/jobs/');
  }

  // Check if current page is a job listing page
  function isJobListingPage() {
    const url = window.location.href;
    return url.includes('/jobs/') || url.includes('jobs.ie/jobs');
  }

  // Navigate to URL without sending referrer
  function navigateNoReferrer(url) {
    const a = document.createElement('a');
    a.href = url;
    a.rel = 'noreferrer';
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }

  // Generate random delay between min and max milliseconds
  function randomDelay(minMs = 2000, maxMs = 8000) {
    return Math.floor(Math.random() * (maxMs - minMs + 1)) + minMs;
  }

  // Save state to chrome.storage
  async function saveState() {
    try {
      await chrome.storage.local.set({
        [STORAGE_KEY]: state,
        [JOBS_KEY]: collectedJobs,
        [DETAIL_QUEUE_KEY]: detailQueue
      });
    } catch (e) {
      console.warn('[Scraper] Failed to save state:', e);
    }
  }

  // Load state from chrome.storage
  async function loadState() {
    try {
      const result = await chrome.storage.local.get([STORAGE_KEY, JOBS_KEY, DETAIL_QUEUE_KEY, 'serverUrl', 'pageDelay', BATCH_SIZE_KEY, DELAY_BASE_KEY]);

      // Load config
      if (result.serverUrl) config.serverUrl = result.serverUrl;
      if (result.pageDelay) config.pageDelay = result.pageDelay;
      if (result[BATCH_SIZE_KEY]) config.detailLimit = result[BATCH_SIZE_KEY];
      if (result[DELAY_BASE_KEY]) config.delayBase = result[DELAY_BASE_KEY];

      // Load collected jobs
      if (result[JOBS_KEY]) {
        collectedJobs = result[JOBS_KEY];
      }

      // Load detail queue
      if (result[DETAIL_QUEUE_KEY]) {
        detailQueue = result[DETAIL_QUEUE_KEY];
      }

      // Load state
      if (result[STORAGE_KEY]) {
        const saved = result[STORAGE_KEY];
        if (saved.sessionId) {
          state = saved;
          if (saved.isScrapingDetails) return 'details';
          if (saved.isRunning) return 'listings';
        }
      }
      return false;
    } catch (e) {
      console.warn('[Scraper] Failed to load state:', e);
      return false;
    }
  }

  // Clear saved state
  async function clearState() {
    state.isRunning = false;
    state.isScrapingDetails = false;
    state.sessionId = null;
    detailQueue = [];
    await saveState();
  }

  // Generate unique session ID
  function generateSessionId() {
    return Date.now().toString(36) + Math.random().toString(36).substring(2);
  }

  // Create floating UI
  function createUI() {
    if (document.getElementById('scraper-ui')) return;

    const ui = document.createElement('div');
    ui.id = 'scraper-ui';
    ui.innerHTML = `
      <button class="minimize-btn">-</button>
      <h3>Jobs.ie Scraper</h3>
      <div class="content">
        <div class="stat">
          <span class="stat-label">Page:</span>
          <span class="stat-value" id="ui-page">1</span>
        </div>
        <div class="stat">
          <span class="stat-label">Jobs Collected:</span>
          <span class="stat-value" id="ui-jobs">0</span>
        </div>
        <div class="stat">
          <span class="stat-label">Details Scraped:</span>
          <span class="stat-value" id="ui-details">0</span>
        </div>
        <div class="status" id="ui-status">Ready</div>
        <div class="buttons">
          <button class="btn btn-start" id="ui-start-btn">Scrape Listings</button>
          <button class="btn btn-stop" id="ui-stop-btn" style="display:none;">Stop</button>
        </div>
        <div class="buttons detail-row">
          <input type="number" id="ui-detail-limit" value="50" min="1" max="500" class="limit-input" title="Number of jobs to scrape">
          <button class="btn btn-details" id="ui-details-btn">Scrape Details</button>
        </div>
        <div class="delay-setting">
          <label for="ui-delay-base" class="delay-label">Page Delay (sec):</label>
          <input type="number" id="ui-delay-base" value="30" min="10" max="120" class="delay-input" title="Base delay in seconds (actual: ±10s)">
          <span class="delay-info">±10s</span>
        </div>
        <button class="btn btn-stats" id="ui-stats-btn">View Stats</button>
        <div class="stats-panel" id="ui-stats-panel" style="display:none;">
          <div class="stats-header">Database Stats</div>
          <div class="stats-content" id="ui-stats-content">Loading...</div>
        </div>
        <div class="log" id="ui-log"></div>
      </div>
    `;

    document.body.appendChild(ui);

    // Minimize toggle
    ui.querySelector('.minimize-btn').addEventListener('click', function() {
      ui.classList.toggle('minimized');
      this.textContent = ui.classList.contains('minimized') ? '+' : '-';
    });

    // Update detail limit input with saved value
    const limitInput = document.getElementById('ui-detail-limit');
    if (limitInput) {
      limitInput.value = config.detailLimit;
      // Save batch size whenever user changes it
      limitInput.addEventListener('change', () => {
        const newLimit = parseInt(limitInput.value) || config.detailLimit;
        chrome.storage.local.set({ [BATCH_SIZE_KEY]: newLimit });
        config.detailLimit = newLimit;
      });
    }

    // Update delay base input with saved value
    const delayInput = document.getElementById('ui-delay-base');
    if (delayInput) {
      delayInput.value = config.delayBase;
      // Save delay base whenever user changes it
      delayInput.addEventListener('change', () => {
        const newDelay = parseInt(delayInput.value) || config.delayBase;
        chrome.storage.local.set({ [DELAY_BASE_KEY]: newDelay });
        config.delayBase = newDelay;
        log(`Delay updated: ${newDelay}±10 seconds`, 'success');
      });
    }

    // Start button (listings)
    ui.querySelector('#ui-start-btn').addEventListener('click', () => start());

    // Stop button
    ui.querySelector('#ui-stop-btn').addEventListener('click', () => stop());

    // Details button
    ui.querySelector('#ui-details-btn').addEventListener('click', () => {
      const limitInput = document.getElementById('ui-detail-limit');
      const limit = parseInt(limitInput?.value) || config.detailLimit;
      // Save the batch size for next time
      chrome.storage.local.set({ [BATCH_SIZE_KEY]: limit });
      config.detailLimit = limit;
      startDetailScraping(limit);
    });

    // Stats button
    ui.querySelector('#ui-stats-btn').addEventListener('click', () => {
      toggleStats();
    });
  }

  // Fetch stats from server
  async function fetchStats() {
    try {
      const response = await fetch(`${config.serverUrl}/api/status`);
      if (!response.ok) throw new Error(`Server error ${response.status}`);
      return await response.json();
    } catch (e) {
      log(`Failed to fetch stats: ${e.message}`, 'error');
      return null;
    }
  }

  // Toggle stats panel visibility and update content
  async function toggleStats() {
    const panel = document.getElementById('ui-stats-panel');
    const content = document.getElementById('ui-stats-content');
    const btn = document.getElementById('ui-stats-btn');

    if (!panel || !content) return;

    if (panel.style.display === 'none') {
      panel.style.display = 'block';
      btn.textContent = 'Hide Stats';
      content.textContent = 'Loading...';

      const stats = await fetchStats();

      if (stats && stats.database_stats) {
        const db = stats.database_stats;
        let html = `
          <div class="stat-row"><span>Total Jobs:</span><span>${db.total}</span></div>
          <div class="stat-row"><span>Listings Only:</span><span>${db.listings_only}</span></div>
          <div class="stat-row"><span>With Details:</span><span>${db.with_details}</span></div>
          <div class="stat-row"><span>Pending:</span><span>${db.pending}</span></div>
          <div class="stat-row"><span>Failed:</span><span>${db.failed}</span></div>
        `;

        if (db.recent && db.recent.length > 0) {
          html += '<div class="recent-header">Recent Jobs:</div>';
          db.recent.forEach(job => {
            html += `<div class="recent-job">${job.title || 'N/A'} <span class="company">@ ${job.company || 'N/A'}</span></div>`;
          });
        }

        content.innerHTML = html;
      } else {
        content.textContent = 'Failed to load stats - check server connection';
      }
    } else {
      panel.style.display = 'none';
      btn.textContent = 'View Stats';
    }
  }

  // Update button visibility based on running state
  function updateButtons() {
    const startBtn = document.getElementById('ui-start-btn');
    const stopBtn = document.getElementById('ui-stop-btn');
    const detailsBtn = document.getElementById('ui-details-btn');

    if (startBtn && stopBtn && detailsBtn) {
      const isActive = state.isRunning || state.isScrapingDetails;

      if (isActive) {
        startBtn.style.display = 'none';
        stopBtn.style.display = 'block';
        detailsBtn.style.display = 'none';
      } else {
        startBtn.style.display = 'block';
        stopBtn.style.display = 'none';
        detailsBtn.style.display = 'block';
      }
    }
  }

  function log(message, type = 'info') {
    const logEl = document.getElementById('ui-log');
    if (!logEl) return;

    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;
    const time = new Date().toLocaleTimeString();
    entry.textContent = `[${time}] ${message}`;
    logEl.insertBefore(entry, logEl.firstChild);

    // Limit log entries
    while (logEl.children.length > 50) {
      logEl.removeChild(logEl.lastChild);
    }

    console.log(`[Scraper] ${message}`);
  }

  function updateUI() {
    const pageEl = document.getElementById('ui-page');
    const jobsEl = document.getElementById('ui-jobs');
    const detailsEl = document.getElementById('ui-details');
    const statusEl = document.getElementById('ui-status');

    if (pageEl) pageEl.textContent = state.currentPage;
    if (jobsEl) jobsEl.textContent = state.isScrapingDetails ? state.detailTotal : collectedJobs.length;
    if (detailsEl) detailsEl.textContent = state.detailsScraped;
    if (statusEl) statusEl.textContent = state.status;

    updateButtons();

    // Notify popup of state change
    try {
      chrome.runtime.sendMessage({ type: 'STATE_UPDATE', state: { ...state, totalJobs: collectedJobs.length } });
    } catch (e) {
      // Popup might not be open
    }
  }

  // Extract job data from listing page
  function extractJobs() {
    log('Extracting jobs...');
    window.scrollTo(0, document.body.scrollHeight);

    const jobs = [];
    const jobElements = document.querySelectorAll('a[href*="/job/"]');

    jobElements.forEach(el => {
      try {
        const url = el.href;
        // Extract job ID from URL like /job/title-here-job123456
        const match = url.match(/job\d+$/);
        const jobId = match ? match[0] : url.split('/job/')[1]?.split('?')[0]?.split('/')[0];

        if (!jobId || jobs.find(j => j.id === jobId)) return;
        // Skip if already collected
        if (collectedJobs.find(j => j.id === jobId)) return;

        const container = el.closest('div, li, article');

        const job = {
          id: jobId,
          url: url.split('?')[0], // Clean URL
          title: el.textContent.trim() || 'N/A',
          company: '',
          location: '',
          salary: '',
          type: '',
          posted: '',
          description: '',
          hasDetails: false
        };

        if (container) {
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

    log(`Extracted ${jobs.length} new jobs`, 'success');
    return jobs;
  }

  // Extract job details from JSON-LD on detail page
  function extractJobDetailsFromPage() {
    const url = window.location.href;
    const match = url.match(/job\d+$/);
    const jobId = match ? match[0] : url.split('/job/')[1]?.split('?')[0];

    const details = {
      id: jobId,
      url: url.split('?')[0],
      title: '',
      company: '',
      location: '',
      salary: '',
      type: '',
      posted: '',
      description: '',
      hasDetails: true
    };

    // Try to extract from JSON-LD first (most reliable)
    const jsonLdScript = document.querySelector('script[type="application/ld+json"]');
    if (jsonLdScript) {
      try {
        const jsonLd = JSON.parse(jsonLdScript.textContent);
        if (jsonLd['@type'] === 'JobPosting') {
          details.title = jsonLd.title || '';
          details.company = jsonLd.hiringOrganization?.name || '';
          details.type = jsonLd.employmentType || '';
          details.posted = jsonLd.datePosted || '';

          // Location from JSON-LD
          if (jsonLd.jobLocation?.address) {
            const addr = jsonLd.jobLocation.address;
            details.location = [addr.addressLocality, addr.addressRegion].filter(Boolean).join(', ') || '';
          }

          // Description - keep as HTML
          if (jsonLd.description) {
            details.description = jsonLd.description;
          }

          log('Extracted from JSON-LD', 'success');
          return details;
        }
      } catch (e) {
        console.warn('Failed to parse JSON-LD:', e);
      }
    }

    // Fallback: extract from page content
    log('Falling back to DOM extraction');

    const titleEl = document.querySelector('h1');
    if (titleEl) details.title = titleEl.textContent.trim();

    const companyEl = document.querySelector('[class*="company"], [class*="employer"]');
    if (companyEl) details.company = companyEl.textContent.trim();

    const locationEl = document.querySelector('[class*="location"]');
    if (locationEl) details.location = locationEl.textContent.trim();

    const salaryEl = document.querySelector('[class*="salary"]');
    if (salaryEl) details.salary = salaryEl.textContent.trim();

    // Try to find description in main content
    const descEl = document.querySelector('[data-genesis-element] [class*="description"]') ||
                   document.querySelector('article') ||
                   document.querySelector('[class*="job-content"]');
    if (descEl) {
      details.description = descEl.textContent.trim().substring(0, 10000);
    }

    return details;
  }

  // Send jobs to server
  async function sendToServer(jobs) {
    try {
      log('Sending to server...');

      const response = await fetch(`${config.serverUrl}/api/jobs`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ jobs, page: state.currentPage })
      });

      if (!response.ok) throw new Error(`Server error ${response.status}`);

      const result = await response.json();
      log(`Server: ${result.new_jobs} new jobs`, 'success');

      return result;
    } catch (e) {
      log(`Server error: ${e.message}`, 'error');
      return null;
    }
  }

  // Send job details to server
  async function sendDetailsToServer(job) {
    try {
      const response = await fetch(`${config.serverUrl}/api/job-details`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(job)
      });

      if (!response.ok) throw new Error(`Server error ${response.status}`);

      return await response.json();
    } catch (e) {
      log(`Server error: ${e.message}`, 'error');
      return null;
    }
  }

  // Fetch jobs needing details from server
  async function fetchJobsNeedingDetails(limit) {
    try {
      log(`Fetching jobs needing details (limit: ${limit})...`);
      const response = await fetch(`${config.serverUrl}/api/jobs-needing-details?limit=${limit}`);

      if (!response.ok) throw new Error(`Server error ${response.status}`);

      const result = await response.json();
      log(`Server returned ${result.count} jobs needing details`, 'success');
      return result.jobs || [];
    } catch (e) {
      log(`Failed to fetch jobs: ${e.message}`, 'error');
      return null;
    }
  }

  // Navigate to next page
  function goToNextPage() {
    log('Looking for next page...');

    const selectors = [
      'a[rel="next"]',
      '.pagination a.next',
      '.pagination li.next a',
      'a[aria-label*="Next"]',
      'button[aria-label*="Next"]'
    ];

    for (const selector of selectors) {
      const btn = document.querySelector(selector);
      if (btn && !btn.classList.contains('disabled')) {
        log('Found next page', 'success');
        btn.click();
        return true;
      }
    }

    // Try by text
    const links = Array.from(document.querySelectorAll('a'));
    const nextLink = links.find(a =>
      /next|>|>>|›/i.test(a.textContent) && !a.classList.contains('disabled')
    );

    if (nextLink) {
      log('Found next by text', 'success');
      nextLink.click();
      return true;
    }

    log('No next page', 'error');
    return false;
  }

  // Main listing scraping loop
  async function scrapePage() {
    if (!state.isRunning) {
      state.status = 'Stopped';
      await clearState();
      updateUI();
      return;
    }

    if (state.currentPage > config.maxPages) {
      state.status = `Complete - ${collectedJobs.length} jobs collected`;
      await clearState();
      updateUI();
      return;
    }

    state.status = `Scraping page ${state.currentPage}...`;
    updateUI();
    await saveState();

    await new Promise(r => setTimeout(r, config.scrollDelay));

    const jobs = extractJobs();

    if (jobs.length === 0 && state.currentPage === 1) {
      state.status = 'No jobs found on page';
      await clearState();
      updateUI();
      return;
    }

    // Add to collected jobs
    collectedJobs.push(...jobs);
    state.totalJobs = collectedJobs.length;

    // Send to server
    if (jobs.length > 0) {
      const result = await sendToServer(jobs);
      if (!result) {
        state.status = 'Server error - stopped';
        await clearState();
        updateUI();
        return;
      }

      if (result.command === 'stop') {
        state.status = 'Stopped by server';
        await clearState();
        updateUI();
        return;
      }
    }

    state.status = `Page ${state.currentPage} done (${collectedJobs.length} total)`;
    updateUI();

    // Save collected jobs
    await saveState();

    // Increment page BEFORE navigating
    state.currentPage++;
    await saveState();

    // Use configured delay base ±10 seconds
    const minDelay = (config.delayBase - 10) * 1000;
    const maxDelay = (config.delayBase + 10) * 1000;
    const pageWait = randomDelay(minDelay, maxDelay);
    log(`Waiting ${(pageWait/1000).toFixed(1)}s before next page...`);
    await new Promise(r => setTimeout(r, pageWait));

    const hasNext = goToNextPage();

    if (!hasNext) {
      state.status = `Complete - ${collectedJobs.length} jobs collected`;
      state.isRunning = false;
      await saveState();
      updateUI();
      return;
    }

    // Page will reload - state is saved, will auto-resume
    log('Navigating to next page...', 'success');
  }

  // Process current job detail page and navigate to next
  async function processJobDetailPage() {
    if (!state.isScrapingDetails) {
      state.status = 'Stopped';
      await clearState();
      updateUI();
      return;
    }

    // Extract details from current page
    log('Extracting job details from page...');
    const details = extractJobDetailsFromPage();

    if (details && details.description) {
      log(`Got details: ${details.title.substring(0, 40)}...`, 'success');

      // Send to server
      const result = await sendDetailsToServer(details);
      if (result) {
        state.detailsScraped++;
      }
    } else {
      log('No description found on page', 'error');
    }

    // Move to next job
    state.detailIndex++;
    await saveState();
    updateUI();

    // Check if there are more jobs
    if (state.detailIndex >= detailQueue.length) {
      state.status = `Complete - ${state.detailsScraped} details scraped`;
      state.isScrapingDetails = false;
      detailQueue = [];
      await saveState();
      updateUI();
      log('Detail scraping complete!', 'success');
      return;
    }

    // Navigate to next job
    const nextJob = detailQueue[state.detailIndex];
    state.status = `Navigating to job ${state.detailIndex + 1}/${detailQueue.length}...`;
    updateUI();

    // Use configured delay base ±10 seconds
    const minDelay = (config.delayBase - 10) * 1000;
    const maxDelay = (config.delayBase + 10) * 1000;
    const detailWait = randomDelay(minDelay, maxDelay);
    log(`Waiting ${(detailWait/1000).toFixed(1)}s before next job...`);
    await new Promise(r => setTimeout(r, detailWait));

    log(`Navigating to: ${nextJob.title?.substring(0, 30) || nextJob.job_id}...`);
    navigateNoReferrer(nextJob.url);
  }

  // Start listing scraping (new session)
  async function start(newConfig) {
    if (state.isRunning || state.isScrapingDetails) return;

    if (!isJobListingPage()) {
      log('Not on a job listing page!', 'error');
      state.status = 'Go to a jobs listing page first';
      updateUI();
      return;
    }

    if (newConfig) {
      config = { ...config, ...newConfig };
    }

    log('Starting listing scrape...', 'success');
    state.isRunning = true;
    state.currentPage = 1;
    state.totalJobs = 0;
    state.newJobs = 0;
    state.status = 'Starting...';
    state.sessionId = generateSessionId();
    collectedJobs = [];  // Reset collected jobs

    updateUI();
    await saveState();

    scrapePage();
  }

  // Start detail scraping - fetches jobs from server and navigates to them
  async function startDetailScraping(limit) {
    if (state.isRunning || state.isScrapingDetails) return;

    const fetchLimit = limit || config.detailLimit;

    // Fetch jobs needing details from server
    const jobsFromServer = await fetchJobsNeedingDetails(fetchLimit);

    if (jobsFromServer === null) {
      state.status = 'Server error';
      updateUI();
      return;
    }

    if (jobsFromServer.length === 0) {
      log('No jobs need detail scraping', 'error');
      state.status = 'No jobs need details';
      updateUI();
      return;
    }

    // Store queue
    detailQueue = jobsFromServer;

    log(`Starting detail scrape for ${detailQueue.length} jobs...`, 'success');
    state.isScrapingDetails = true;
    state.detailIndex = 0;
    state.detailsScraped = 0;
    state.detailTotal = detailQueue.length;
    state.status = 'Starting detail scrape...';
    state.sessionId = generateSessionId();

    updateUI();
    await saveState();

    // Navigate to first job
    const firstJob = detailQueue[0];
    log(`Navigating to first job: ${firstJob.title?.substring(0, 30) || firstJob.job_id}...`);

    await new Promise(r => setTimeout(r, 500));
    navigateNoReferrer(firstJob.url);
  }

  // Stop scraping
  async function stop() {
    log('Stopping...', 'error');
    state.isRunning = false;
    state.isScrapingDetails = false;
    state.status = 'Stopped';
    await clearState();
    updateUI();
  }

  // Resume listing scraping (after page navigation)
  async function resumeListings() {
    log(`Resuming listings on page ${state.currentPage}...`, 'success');
    state.status = `Resuming page ${state.currentPage}...`;
    updateUI();

    // Small delay to let page fully load
    await new Promise(r => setTimeout(r, 1000));

    scrapePage();
  }

  // Resume detail scraping - we're on a job detail page
  async function resumeDetails() {
    log(`Resuming detail scrape (${state.detailIndex + 1}/${detailQueue.length})...`, 'success');
    state.status = `Scraping job ${state.detailIndex + 1}/${detailQueue.length}...`;
    updateUI();

    // Small delay to let page fully load
    await new Promise(r => setTimeout(r, 1000));

    processJobDetailPage();
  }

  // Message handler
  chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    switch (message.type) {
      case 'START':
        start(message.config);
        sendResponse({ success: true });
        break;
      case 'START_DETAILS':
        startDetailScraping();
        sendResponse({ success: true });
        break;
      case 'STOP':
        stop();
        sendResponse({ success: true });
        break;
      case 'GET_STATE':
        sendResponse({ ...state, totalJobs: collectedJobs.length });
        break;
      case 'CONFIG_UPDATE':
        config = { ...config, ...message.config };
        sendResponse({ success: true });
        break;
    }
    return true;
  });

  // Initialize
  async function init() {
    // Load state first so config values are available when creating UI
    const resumeType = await loadState();

    // Now create UI with loaded config values
    createUI();

    if (resumeType === 'listings') {
      if (isJobListingPage()) {
        log(`Found active listing session (page ${state.currentPage})`, 'success');
        updateUI();
        setTimeout(() => resumeListings(), 500);
      } else {
        log('Session was for listings but not on listing page', 'error');
        await clearState();
        updateUI();
      }
    } else if (resumeType === 'details') {
      if (isJobDetailPage()) {
        log(`Found active detail session (${state.detailIndex + 1}/${detailQueue.length})`, 'success');
        updateUI();
        setTimeout(() => resumeDetails(), 500);
      } else {
        log('Session was for details but not on detail page', 'error');
        await clearState();
        updateUI();
      }
    } else {
      log('Extension loaded', 'success');
      updateUI();
    }
  }

  init();

})();
