// Service worker for Jobs.ie Scraper extension

// Forward messages between popup and content scripts
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  // Log messages for debugging
  console.log('[Service Worker] Message:', message.type, 'from:', sender.tab ? 'content' : 'popup');

  // Forward state updates from content script to popup
  if (message.type === 'STATE_UPDATE' && sender.tab) {
    // Broadcast to all extension pages (popup)
    chrome.runtime.sendMessage(message).catch(() => {
      // Popup might not be open, ignore error
    });
  }

  return false; // Don't keep message channel open
});

// Handle extension install/update
chrome.runtime.onInstalled.addListener((details) => {
  console.log('[Service Worker] Extension installed:', details.reason);

  // Set default config on install
  if (details.reason === 'install') {
    chrome.storage.local.set({
      serverUrl: 'https://localhost:5000',
      pageDelay: 2000,
      lastBatchSize: 50
    });
  }
});

// Log when service worker starts
console.log('[Service Worker] Jobs.ie Scraper service worker started');
