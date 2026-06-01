"""
Local server to receive job data from browser script
Run this first, then run the browser script
"""
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import os

from database import DatabaseManager
from config import Config
from summarizer import JobSummarizer
from queue_manager import QueueManager
from summary_worker import start_worker, get_worker


app = Flask(__name__)
CORS(app)  # Allow browser requests

db = DatabaseManager(Config.DATABASE_PATH)
queue_manager = QueueManager(Config.DATABASE_PATH)

# Start background worker on server startup
start_worker(Config.DATABASE_PATH)

# Track scraping state
scraping_state = {
    'is_running': False,
    'current_page': 1,
    'total_jobs': 0,
    'new_jobs': 0,
    'should_continue': True
}

@app.route('/api/jobs', methods=['POST'])
def receive_jobs():
    """Receive job data from browser"""
    data = request.json
    jobs = data.get('jobs', [])
    page = data.get('page', 1)

    scraping_state['current_page'] = page

    new_count = 0
    for job in jobs:
        job_id = job.get('id')
        if not job_id:
            continue

        if not db.job_exists(job_id):
            # Store basic info for now
            job_data = {
                'job_id': job_id,
                'title': job.get('title', ''),
                'company': job.get('company', ''),
                'location': job.get('location', ''),
                'salary': job.get('salary', ''),
                'job_type': job.get('type', ''),
                'posted_date': job.get('posted', ''),
                'description': job.get('description', ''),
                'requirements': job.get('requirements', []),
                'benefits': job.get('benefits', []),
                'url': job.get('url', ''),
                'scrape_status': 'success'
            }
            db.insert_job(job_data)
            new_count += 1

    scraping_state['total_jobs'] += len(jobs)
    scraping_state['new_jobs'] += new_count

    print(f"Page {page}: Received {len(jobs)} jobs, {new_count} new")

    # Send instructions back to browser
    response = {
        'success': True,
        'new_jobs': new_count,
        'total_jobs': scraping_state['total_jobs'],
        'command': 'continue' if scraping_state['should_continue'] else 'stop',
        'next_page': page + 1
    }

    return jsonify(response)


@app.route('/api/status', methods=['GET'])
def get_status():
    """Get current scraping status"""
    stats = db.get_stats()
    return jsonify({
        **scraping_state,
        'database_stats': stats
    })


@app.route('/api/control', methods=['POST'])
def control():
    """Control scraping (pause/resume/stop)"""
    action = request.json.get('action')

    if action == 'stop':
        scraping_state['should_continue'] = False
    elif action == 'resume':
        scraping_state['should_continue'] = True

    return jsonify({'success': True, 'state': scraping_state})


@app.route('/api/wipe', methods=['POST'])
def wipe_database():
    """Clear all jobs from database"""
    try:
        db.wipe_all_jobs()
        # Reset scraping state
        scraping_state['total_jobs'] = 0
        scraping_state['new_jobs'] = 0
        scraping_state['current_page'] = 1
        return jsonify({'success': True, 'message': 'Database wiped'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/clear-descriptions', methods=['POST'])
def clear_descriptions():
    """Clear all job descriptions to allow re-scraping"""
    try:
        affected = db.clear_descriptions()
        return jsonify({'success': True, 'message': f'Cleared {affected} descriptions'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/summarize', methods=['POST'])
def summarize_jobs():
    """Add jobs to the summarization queue"""
    try:
        limit = request.json.get('limit', 1000) if request.json else 1000

        # Get jobs needing summarization
        summarizer = JobSummarizer(Config.DATABASE_PATH)
        jobs = summarizer.get_jobs_needing_summary(limit)
        print(f"Found {len(jobs)} jobs needing summary")

        if not jobs:
            return jsonify({'success': True, 'message': 'No jobs need summarization', 'queued': 0})

        # Debug: print job details
        for job in jobs[:3]:
            desc_len = len(job.get('description', ''))
            print(f"  - {job['job_id']}: {job.get('title', 'No title')[:50]} (desc: {desc_len} chars)")

        # Add jobs to queue
        job_ids = [job['job_id'] for job in jobs]
        print(f"Adding {len(job_ids)} jobs to queue: {job_ids[:5]}")
        result = queue_manager.add_to_queue(job_ids)
        print(f"Queue result: added={result['added']}, skipped={result['skipped']}")

        return jsonify({
            'success': True,
            'message': f'Added {result["added"]} jobs to queue',
            'queued': result['added'],
            'skipped': result['skipped'],
            'total': result['total']
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/queue/status', methods=['GET'])
def get_queue_status():
    """Get summarization queue status"""
    try:
        worker = get_worker()
        worker_stats = worker.get_stats()
        return jsonify({'success': True, **worker_stats})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/queue/jobs', methods=['GET'])
def get_queue_jobs():
    """Get jobs in the queue"""
    try:
        status = request.args.get('status', None)
        limit = request.args.get('limit', 50, type=int)
        jobs = queue_manager.get_queue_jobs(status=status, limit=limit)
        return jsonify({'success': True, 'jobs': jobs, 'count': len(jobs)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/queue/clear-completed', methods=['POST'])
def clear_completed_queue():
    """Clear completed jobs from queue"""
    try:
        deleted = queue_manager.clear_completed()
        return jsonify({'success': True, 'deleted': deleted})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/queue/clear-all', methods=['POST'])
def clear_all_queue():
    """Clear all jobs from queue (all statuses)"""
    try:
        deleted = queue_manager.clear_all()
        return jsonify({'success': True, 'deleted': deleted, 'message': f'Cleared {deleted} jobs from queue'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/queue/clear-failed', methods=['POST'])
def clear_failed_queue():
    """Clear failed jobs from queue"""
    try:
        deleted = queue_manager.clear_by_status('failed')
        return jsonify({'success': True, 'deleted': deleted, 'message': f'Cleared {deleted} failed jobs'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/jobs-list', methods=['GET'])
def get_jobs_list():
    """Get paginated list of all jobs"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    status = request.args.get('status', 'all')
    job_status = request.args.get('job_status', 'all')

    result = db.get_all_jobs(page=page, per_page=per_page, status_filter=status, job_status_filter=job_status)
    return jsonify(result)

@app.route('/api/jobs-needing-details', methods=['GET'])
def get_jobs_needing_details():
    """Get jobs that need detail scraping"""
    limit = request.args.get('limit', 50, type=int)
    jobs = db.get_jobs_needing_details(limit)
    return jsonify({
        'success': True,
        'jobs': jobs,
        'count': len(jobs)
    })

@app.route('/api/job-details', methods=['POST'])
def receive_job_details():
    """Receive detailed job data from browser extension"""
    job = request.json

    job_id = job.get('id')
    if not job_id:
        return jsonify({'success': False, 'error': 'No job ID'}), 400

    # Update existing job with details
    job_data = {
        'job_id': job_id,
        'title': job.get('title', ''),
        'company': job.get('company', ''),
        'location': job.get('location', ''),
        'salary': job.get('salary', ''),
        'job_type': job.get('type', ''),
        'posted_date': job.get('posted', ''),
        'description': job.get('description', ''),
        'requirements': job.get('requirements', []),
        'benefits': job.get('benefits', []),
        'url': job.get('url', ''),
        'scrape_status': 'details_scraped'
    }

    # Update or insert
    if db.job_exists(job_id):
        db.update_job(job_id, job_data)
        print(f"Updated details for: {job.get('title', job_id)[:50]}")
    else:
        db.insert_job(job_data)
        print(f"Inserted with details: {job.get('title', job_id)[:50]}")

    return jsonify({'success': True, 'job_id': job_id})


@app.route('/api/jobs/<job_id>/status', methods=['PUT'])
def set_job_status(job_id):
    """Update job status (star/ignore/neutral)"""
    try:
        status = request.json.get('status')
        if not status:
            return jsonify({'success': False, 'error': 'No status provided'}), 400
        
        if db.set_job_status(job_id, status):
            return jsonify({'success': True, 'job_id': job_id, 'status': status})
        else:
            return jsonify({'success': False, 'error': 'Invalid status value'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/')
def index():
    """Simple monitoring UI"""
    return render_template('index.html')


if __name__ == '__main__':
    # Get the directory where this script is located
    server_dir = os.path.dirname(os.path.abspath(__file__))

    # Check for SSL certificates
    cert_file = os.path.join(server_dir, 'cert.pem')
    key_file = os.path.join(server_dir, 'key.pem')

    if not os.path.exists(cert_file) or not os.path.exists(key_file):
        print("=" * 80)
        print("SSL Certificates Not Found")
        print("=" * 80)
        print("\nGenerating self-signed SSL certificates...")
        print("(This is needed to avoid mixed content errors with HTTPS sites)\n")

        try:
            from generate_cert import generate_self_signed_cert
            generate_self_signed_cert(cert_file, key_file)
            print("\nCertificates generated successfully!\n")
        except Exception as e:
            print(f"\nError generating certificates: {e}")
            print("\nTry running manually: python generate_cert.py")
            print("Or install pyopenssl: pip install pyopenssl\n")
            exit(1)

    print("=" * 80)
    print("Job Scraper Server Starting (HTTPS)")
    print("=" * 80)
    print("\n1. Server running at: https://localhost:5000")
    print("2. Open this URL in your browser to see the monitoring dashboard")
    print("3. Your browser will show a security warning (this is normal)")
    print("4. Click 'Advanced' -> 'Proceed to localhost (unsafe)' - it's safe, it's your own server")
    print("5. Then open jobs.ie and run the browser script from browser_extract.js")
    print("\nPress Ctrl+C to stop\n")

    # Run with SSL
    ssl_context = (cert_file, key_file)
    app.run(debug=True, port=5000, ssl_context=ssl_context)
