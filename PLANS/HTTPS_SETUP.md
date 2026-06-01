# HTTPS Server Setup

The server now runs with HTTPS to avoid "mixed content" errors when the browser script runs on HTTPS websites like jobs.ie.

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This includes `pyopenssl` for SSL certificate generation.

### 2. Start the Server

```bash
python scraper_server.py
```

**What happens:**
- Server automatically generates SSL certificates (cert.pem, key.pem) if they don't exist
- Server starts on https://localhost:5000

### 3. Trust the Certificate (First Time Only)

Open https://localhost:5000 in your browser.

You'll see a security warning:

**Chrome/Edge:**
- Click "Advanced"
- Click "Proceed to localhost (unsafe)"

**Firefox:**
- Click "Advanced"
- Click "Accept the Risk and Continue"

**Safari:**
- Click "Show Details"
- Click "visit this website"

This warning appears because the certificate is self-signed (not from a trusted authority). **This is safe** - it's your own local server on your own machine.

### 4. Verify Connection

The dashboard should load at https://localhost:5000

You should see:
- 🤖 Job Scraper Server
- Setup Instructions
- Live Stats (all showing 0 initially)

### 5. Run the Browser Script

Now open jobs.ie and run the browser script:

1. Navigate to https://www.jobs.ie/jobs/in-dublin
2. Press F12 (DevTools)
3. Go to Console tab
4. Copy/paste entire contents of `browser_extract.js`
5. Press Enter

The script will now successfully connect via HTTPS!

## Why HTTPS?

**The Problem:**
- jobs.ie uses HTTPS (secure connection)
- Browsers block HTTP requests from HTTPS pages (mixed content security policy)
- With HTTP-only server, the browser script couldn't connect

**The Solution:**
- Run local server with HTTPS
- Browser allows HTTPS → HTTPS connections
- Self-signed certificate is fine for localhost

## Files Created

When you run the server, these files are auto-generated:

- **cert.pem** - SSL certificate (public)
- **key.pem** - Private key (keep secure)

These files are valid for 1 year. To regenerate:

```bash
python generate_cert.py
```

## Troubleshooting

### Certificate Warning Won't Go Away

**Solution:** Accept the certificate permanently:
1. Open https://localhost:5000
2. Click the padlock/warning icon in address bar
3. View certificate details
4. Install/Trust the certificate (varies by browser)

### "Connection Refused" Error

**Problem:** Server isn't running

**Solution:**
```bash
# Check if server is running
curl -k https://localhost:5000/api/status

# If not, start it
python scraper_server.py
```

### pyopenssl Not Installed

**Problem:** Missing SSL library

**Solution:**
```bash
pip install pyopenssl
```

Or manually install from requirements.txt:
```bash
pip install -r requirements.txt
```

### Certificate Already Exists Error

If you want to regenerate certificates:
```bash
rm cert.pem key.pem
python scraper_server.py
```

## Testing the HTTPS Connection

Open [test_connection.html](test_connection.html) in your browser (now updated for HTTPS).

All three tests should pass:
- ✓ Basic Connection
- ✓ CORS Test
- ✓ POST Request

## Security Notes

**Is this secure?**
- ✅ Connection is encrypted (HTTPS)
- ✅ Only accessible from your machine (localhost)
- ⚠️ Browser warns because certificate is self-signed (not from CA)
- ✅ Safe for local development

**Can others access this?**
- ❌ No - server only listens on localhost (127.0.0.1)
- ❌ Not accessible from network/internet
- ✅ Only you can connect from your own machine

## Advanced: Custom Certificate

If you want to avoid browser warnings, you can:

1. Install mkcert: https://github.com/FiloSottile/mkcert
2. Generate trusted local certificates:
   ```bash
   mkcert -install
   mkcert localhost 127.0.0.1 ::1
   ```
3. Update `scraper_server.py` to use the generated files

But for this scraper, accepting the self-signed cert is simpler and works fine.

## Next Steps

Once HTTPS is working:

1. ✓ Server runs on https://localhost:5000
2. ✓ Dashboard accessible in browser
3. ✓ Browser script connects successfully
4. ✓ Ready to scrape jobs.ie!

See [BROWSER_SCRAPER_GUIDE.md](BROWSER_SCRAPER_GUIDE.md) for full scraping instructions.
