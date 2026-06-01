/**
 * Simple Puppeteer script to navigate through jobs.ie pages.
 * Run: node navigate_demo.js
 */

const puppeteer = require('puppeteer');

async function main() {
  // Launch browser (set headless: true to run without UI)
  const browser = await puppeteer.launch({ headless: false });
  const page = await browser.newPage();

  // Navigation path
  const urls = [
    { name: 'Home', url: 'https://www.jobs.ie/' },
    { name: 'Sitemap', url: 'https://www.jobs.ie/about/sitemap' },
    { name: 'Jobs by Location', url: 'https://www.jobs.ie/about/sitemap-jobs-by-location' },
    { name: 'Dublin Jobs', url: 'https://www.jobs.ie/jobs/in-dublin' },
  ];

  for (const { name, url } of urls) {
    console.log(`Navigating to: ${name}`);
    await page.goto(url, { waitUntil: 'domcontentloaded' });
    console.log(`  URL: ${page.url()}`);
    console.log(`  Title: ${await page.title()}`);
    await new Promise(r => setTimeout(r, 2000)); // Brief pause to observe
  }

  console.log('\nNavigation complete!');
  console.log('Press Ctrl+C to close browser...');

  // Keep browser open until manually closed
  await new Promise(() => {});
}

main().catch(console.error);
