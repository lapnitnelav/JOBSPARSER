"""
Generate self-signed SSL certificate for local HTTPS server
"""
from OpenSSL import crypto
import os

def generate_self_signed_cert(cert_file='cert.pem', key_file='key.pem'):
    """Generate self-signed certificate"""

    # Create key pair
    key = crypto.PKey()
    key.generate_key(crypto.TYPE_RSA, 2048)

    # Create certificate
    cert = crypto.X509()
    cert.get_subject().C = "IE"
    cert.get_subject().ST = "Dublin"
    cert.get_subject().L = "Dublin"
    cert.get_subject().O = "Local Job Scraper"
    cert.get_subject().OU = "Development"
    cert.get_subject().CN = "localhost"

    # Add Subject Alternative Names for localhost
    cert.add_extensions([
        crypto.X509Extension(b"subjectAltName", False,
            b"DNS:localhost,DNS:127.0.0.1,IP:127.0.0.1")
    ])

    cert.set_serial_number(1000)
    cert.gmtime_adj_notBefore(0)
    cert.gmtime_adj_notAfter(365*24*60*60)  # Valid for 1 year
    cert.set_issuer(cert.get_subject())
    cert.set_pubkey(key)
    cert.sign(key, 'sha256')

    # Write certificate
    with open(cert_file, 'wb') as f:
        f.write(crypto.dump_certificate(crypto.FILETYPE_PEM, cert))

    # Write private key
    with open(key_file, 'wb') as f:
        f.write(crypto.dump_privatekey(crypto.FILETYPE_PEM, key))

    print(f"Certificate generated: {cert_file}")
    print(f"Private key generated: {key_file}")
    print("\nThese files allow the server to run with HTTPS.")
    print("Note: Browser will show security warning for self-signed certs.")


if __name__ == '__main__':
    # Get the directory where this script is located
    server_dir = os.path.dirname(os.path.abspath(__file__))
    cert_file = os.path.join(server_dir, 'cert.pem')
    key_file = os.path.join(server_dir, 'key.pem')

    if os.path.exists(cert_file) and os.path.exists(key_file):
        response = input("Certificate files already exist. Regenerate? (y/n): ")
        if response.lower() != 'y':
            print("Using existing certificates.")
            exit(0)

    print("Generating self-signed SSL certificate...")
    generate_self_signed_cert(cert_file, key_file)

    print("\n" + "="*80)
    print("NEXT STEPS:")
    print("="*80)
    print("1. Run the server: python server/scraper_server.py")
    print("2. Server will now run on https://localhost:5000")
    print("3. When you first visit, browser will show security warning")
    print("4. Click 'Advanced' -> 'Proceed to localhost (unsafe)'")
    print("5. This is safe - it's your own local server")
    print("6. Now run the browser script on jobs.ie")
