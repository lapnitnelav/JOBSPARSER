// Popup script for Jobs.ie Scraper extension

const DEFAULT_CONFIG = {
  serverUrl: 'https://localhost:5000'
};

let config = { ...DEFAULT_CONFIG };

// Load saved config
async function loadConfig() {
  const stored = await chrome.storage.local.get(['serverUrl']);
  config.serverUrl = stored.serverUrl || DEFAULT_CONFIG.serverUrl;

  document.getElementById('server-url').value = config.serverUrl;
}

// Save config
async function saveConfig() {
  config.serverUrl = document.getElementById('server-url').value;

  await chrome.storage.local.set({
    serverUrl: config.serverUrl
  });

  // Notify content script of config change
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab?.id && tab.url?.includes('jobs.ie')) {
    chrome.tabs.sendMessage(tab.id, { type: 'CONFIG_UPDATE', config });
  }

  // Re-check server status with new URL
  checkServerStatus();
}

// Check server status
async function checkServerStatus() {
  const statusEl = document.getElementById('server-status');

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 3000);

    const response = await fetch(`${config.serverUrl}/api/status`, {
      signal: controller.signal
    });

    clearTimeout(timeoutId);

    if (response.ok) {
      statusEl.textContent = 'Connected ✓';
      statusEl.className = 'value success';
      return true;
    } else {
      throw new Error('Server error');
    }
  } catch (e) {
    statusEl.textContent = 'Offline ✗';
    statusEl.className = 'value error';
    return false;
  }
}

// Open dashboard
function openDashboard() {
  chrome.tabs.create({ url: config.serverUrl });
}

// Initialize popup
document.addEventListener('DOMContentLoaded', async () => {
  await loadConfig();
  await checkServerStatus();

  document.getElementById('dashboard-btn').addEventListener('click', openDashboard);
  document.getElementById('save-settings').addEventListener('click', saveConfig);

  // Refresh server status every 5 seconds
  setInterval(checkServerStatus, 5000);
});
