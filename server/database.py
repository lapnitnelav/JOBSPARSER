"""
Database manager for storing and retrieving job data
"""
import sqlite3
import json
from typing import Dict, List, Set, Optional
from datetime import datetime


class DatabaseManager:
    def __init__(self, db_path: str = "jobs.db"):
        self.db_path = db_path
        self.init_database()

    def init_database(self) -> None:
        """Create database tables if they don't exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                title TEXT,
                company TEXT,
                location TEXT,
                salary TEXT,
                job_type TEXT,
                posted_date TEXT,
                description TEXT,
                requirements TEXT,
                benefits TEXT,
                url TEXT,
                scrape_status TEXT DEFAULT 'pending',
                job_status TEXT DEFAULT 'neutral',
                error_message TEXT,
                scraped_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('CREATE INDEX IF NOT EXISTS idx_scrape_status ON jobs(scrape_status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_job_id ON jobs(job_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_company ON jobs(company)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_scraped_at ON jobs(scraped_at)')

        # Summary queue table for background processing
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS summary_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT NOT NULL UNIQUE,
                status TEXT DEFAULT 'queued',
                attempts INTEGER DEFAULT 0,
                max_attempts INTEGER DEFAULT 3,
                error_message TEXT,
                queued_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                started_at TIMESTAMP,
                completed_at TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs(job_id)
            )
        ''')

        cursor.execute('CREATE INDEX IF NOT EXISTS idx_queue_status ON summary_queue(status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_queue_job_id ON summary_queue(job_id)')

        conn.commit()
        conn.close()

    def job_exists(self, job_id: str) -> bool:
        """Check if job exists in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT 1 FROM jobs WHERE job_id = ?', (job_id,))
        exists = cursor.fetchone() is not None
        conn.close()
        return exists

    def wipe_all_jobs(self) -> None:
        """Delete all jobs from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM jobs')
        conn.commit()
        conn.close()

    def clear_descriptions(self) -> int:
        """Clear all job descriptions and reset status to 'success' for re-scraping"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE jobs
            SET description = NULL,
                scrape_status = 'success'
            WHERE scrape_status = 'details_scraped'
        ''')
        affected = cursor.rowcount
        conn.commit()
        conn.close()
        return affected

    def get_existing_job_ids(self) -> Set[str]:
        """Get all job IDs currently in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT job_id FROM jobs')
        job_ids = {row[0] for row in cursor.fetchall()}
        conn.close()
        return job_ids

    def bulk_insert_job_ids(self, job_ids: List[str]) -> None:
        """Insert multiple job IDs with pending status"""
        if not job_ids:
            return

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        data = [(job_id,) for job_id in job_ids]
        cursor.executemany(
            'INSERT OR IGNORE INTO jobs (job_id) VALUES (?)',
            data
        )

        conn.commit()
        conn.close()

    def insert_job(self, job_data: Dict) -> None:
        """Insert or update job with full details"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Serialize lists to JSON
        requirements = json.dumps(job_data.get('requirements', []))
        benefits = json.dumps(job_data.get('benefits', []))

        cursor.execute('''
            INSERT OR REPLACE INTO jobs
            (job_id, title, company, location, salary, job_type,
             posted_date, description, requirements, benefits, url,
             scrape_status, scraped_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            job_data['job_id'],
            job_data.get('title'),
            job_data.get('company'),
            job_data.get('location'),
            job_data.get('salary'),
            job_data.get('job_type'),
            job_data.get('posted_date'),
            job_data.get('description'),
            requirements,
            benefits,
            job_data.get('url'),
            'success',
            datetime.now().isoformat(),
            datetime.now().isoformat()
        ))

        conn.commit()
        conn.close()

    def update_job(self, job_id: str, job_data: Dict) -> None:
        """Update existing job with new data"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Serialize lists to JSON
        requirements = json.dumps(job_data.get('requirements', []))
        benefits = json.dumps(job_data.get('benefits', []))

        # Handle job_type that might be a list
        job_type = job_data.get('job_type', '')
        if isinstance(job_type, list):
            job_type = ', '.join(job_type)

        cursor.execute('''
            UPDATE jobs
            SET title = ?, company = ?, location = ?, salary = ?, job_type = ?,
                posted_date = ?, description = ?, requirements = ?, benefits = ?,
                url = ?, scrape_status = ?, updated_at = ?
            WHERE job_id = ?
        ''', (
            job_data.get('title'),
            job_data.get('company'),
            job_data.get('location'),
            job_data.get('salary'),
            job_type,
            job_data.get('posted_date'),
            job_data.get('description'),
            requirements,
            benefits,
            job_data.get('url'),
            job_data.get('scrape_status', 'success'),
            datetime.now().isoformat(),
            job_id
        ))

        conn.commit()
        conn.close()

    def mark_job_failed(self, job_id: str, error: str) -> None:
        """Mark job as failed with error message"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE jobs
            SET scrape_status = 'failed',
                error_message = ?,
                updated_at = ?
            WHERE job_id = ?
        ''', (error, datetime.now().isoformat(), job_id))

        conn.commit()
        conn.close()

    def set_job_status(self, job_id: str, status: str) -> bool:
        """Set job status (star/ignore/neutral)"""
        if status not in ('star', 'ignore', 'neutral'):
            return False
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE jobs
            SET job_status = ?,
                updated_at = ?
            WHERE job_id = ?
        ''', (status, datetime.now().isoformat(), job_id))

        conn.commit()
        conn.close()
        return True

    def get_job_status(self, job_id: str) -> Optional[str]:
        """Get job status for a specific job"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT job_status FROM jobs WHERE job_id = ?', (job_id,))
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else None

    def get_unscraped_jobs(self) -> List[str]:
        """Get job IDs with pending status"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT job_id FROM jobs WHERE scrape_status = 'pending'")
        job_ids = [row[0] for row in cursor.fetchall()]
        conn.close()
        return job_ids

    def get_failed_jobs(self) -> List[str]:
        """Get job IDs that failed"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT job_id FROM jobs WHERE scrape_status = 'failed'")
        job_ids = [row[0] for row in cursor.fetchall()]
        conn.close()
        return job_ids

    def get_jobs_needing_details(self, limit: int = 50) -> List[Dict]:
        """Get jobs that need detail scraping (not yet scraped for details)"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Get jobs that have 'success' status (listing scraped) but not 'details_scraped'
        cursor.execute("""
            SELECT job_id, title, company, location, url
            FROM jobs
            WHERE scrape_status = 'success'
               OR (scrape_status != 'details_scraped' AND description IS NULL)
               OR (scrape_status != 'details_scraped' AND description = '')
            ORDER BY created_at ASC
            LIMIT ?
        """, (limit,))

        jobs = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jobs

    def get_all_jobs(self, page: int = 1, per_page: int = 50, status_filter: str = None, job_status_filter: str = None) -> Dict:
        """Get paginated list of all jobs"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Build query based on filters
        where_clause = ""
        params = []
        if status_filter and status_filter != 'all':
            where_clause = "WHERE scrape_status = ?"
            params.append(status_filter)
        
        if job_status_filter and job_status_filter != 'all':
            if where_clause:
                where_clause += " AND job_status = ?"
            else:
                where_clause = "WHERE job_status = ?"
            params.append(job_status_filter)

        # Get total count
        cursor.execute(f'SELECT COUNT(*) FROM jobs {where_clause}', params)
        total = cursor.fetchone()[0]

        # Calculate pagination
        offset = (page - 1) * per_page
        total_pages = (total + per_page - 1) // per_page

        # Get jobs
        cursor.execute(f'''
            SELECT job_id, title, company, location, salary, job_type,
                   posted_date, description, requirements, url, scrape_status, job_status, scraped_at, updated_at
            FROM jobs
            {where_clause}
            ORDER BY updated_at DESC
            LIMIT ? OFFSET ?
        ''', params + [per_page, offset])

        jobs = []
        for row in cursor.fetchall():
            job = dict(row)
            # Truncate description for display
            if job.get('description'):
                job['description_preview'] = job['description'][:200] + '...' if len(job['description']) > 200 else job['description']
            else:
                job['description_preview'] = ''
            # Extract summary from requirements JSON (can be list or dict)
            if job.get('requirements'):
                try:
                    req_data = json.loads(job['requirements'])
                    if isinstance(req_data, dict):
                        job['summary'] = req_data.get('summary', '')
                    else:
                        job['summary'] = ''
                except json.JSONDecodeError:
                    job['summary'] = ''
            else:
                job['summary'] = ''
            jobs.append(job)

        conn.close()

        return {
            'jobs': jobs,
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': total_pages
        }

    def get_stats(self) -> Dict:
        """Get scraping statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) FROM jobs')
        total = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM jobs WHERE scrape_status = 'success'")
        listings_only = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM jobs WHERE scrape_status = 'details_scraped'")
        with_details = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM jobs WHERE scrape_status = 'pending'")
        pending = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM jobs WHERE scrape_status = 'failed'")
        failed = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM jobs WHERE requirements LIKE '%\"summary\":%'")
        with_summary = cursor.fetchone()[0]

        # Get some sample recent jobs
        cursor.execute("""
            SELECT title, company, location
            FROM jobs
            WHERE scrape_status IN ('success', 'details_scraped')
            ORDER BY updated_at DESC
            LIMIT 5
        """)
        recent = [{'title': r[0], 'company': r[1], 'location': r[2]} for r in cursor.fetchall()]

        conn.close()

        return {
            'total': total,
            'listings_only': listings_only,
            'with_details': with_details,
            'pending': pending,
            'failed': failed,
            'with_summary': with_summary,
            'recent': recent
        }

    def export_to_csv(self, output_file: str) -> None:
        """Export all successful jobs to CSV"""
        import csv

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT job_id, title, company, location, salary, job_type,
                   posted_date, description, url, scraped_at
            FROM jobs
            WHERE scrape_status = 'success'
        """)

        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['job_id', 'title', 'company', 'location', 'salary',
                           'job_type', 'posted_date', 'description', 'url', 'scraped_at'])
            writer.writerows(cursor.fetchall())

        conn.close()

    def export_to_json(self, output_file: str) -> None:
        """Export all successful jobs to JSON"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT job_id, title, company, location, salary, job_type,
                   posted_date, description, requirements, benefits, url, scraped_at
            FROM jobs
            WHERE scrape_status = 'success'
        """)

        jobs = []
        for row in cursor.fetchall():
            job_dict = dict(row)
            # Deserialize JSON fields
            job_dict['requirements'] = json.loads(job_dict.get('requirements', '[]'))
            job_dict['benefits'] = json.loads(job_dict.get('benefits', '[]'))
            jobs.append(job_dict)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(jobs, f, indent=2, ensure_ascii=False)

        conn.close()
