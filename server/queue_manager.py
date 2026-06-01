"""
Summary Queue Manager
Handles the queue of jobs waiting for summarization
"""
import sqlite3
from typing import Dict, List, Optional
from datetime import datetime


class QueueManager:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def add_to_queue(self, job_ids: List[str], retry_failed: bool = True) -> Dict:
        """Add jobs to the summary queue (with option to retry failed jobs)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        added = 0
        skipped = 0

        for job_id in job_ids:
            try:
                # Check if job exists and needs summarization
                cursor.execute('''
                    SELECT description FROM jobs
                    WHERE job_id = ? AND description IS NOT NULL AND description != ''
                ''', (job_id,))

                if not cursor.fetchone():
                    skipped += 1
                    continue

                # Check if job is already in queue
                cursor.execute('SELECT status, attempts FROM summary_queue WHERE job_id = ?', (job_id,))
                existing = cursor.fetchone()

                if existing:
                    status, attempts = existing
                    # If job is failed or completed, reset it for retry
                    if retry_failed and status in ('failed', 'completed'):
                        cursor.execute('''
                            UPDATE summary_queue
                            SET status = 'queued',
                                attempts = 0,
                                error_message = NULL,
                                queued_at = ?
                            WHERE job_id = ?
                        ''', (datetime.now().isoformat(), job_id))
                        added += 1
                    else:
                        # Already queued or processing
                        skipped += 1
                else:
                    # Add new job to queue
                    cursor.execute('''
                        INSERT INTO summary_queue (job_id, status, queued_at)
                        VALUES (?, 'queued', ?)
                    ''', (job_id, datetime.now().isoformat()))
                    added += 1

            except sqlite3.Error as e:
                print(f"Error adding {job_id} to queue: {e}")
                skipped += 1

        conn.commit()
        conn.close()

        return {
            'added': added,
            'skipped': skipped,
            'total': len(job_ids)
        }

    def get_next_job(self) -> Optional[Dict]:
        """Get the next job to process from the queue"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Get oldest queued job that hasn't exceeded max attempts
        cursor.execute('''
            SELECT q.*, j.title, j.description
            FROM summary_queue q
            JOIN jobs j ON q.job_id = j.job_id
            WHERE q.status = 'queued' AND q.attempts < q.max_attempts
            ORDER BY q.queued_at ASC
            LIMIT 1
        ''')

        row = cursor.fetchone()
        conn.close()

        if row:
            return dict(row)
        return None

    def mark_processing(self, job_id: str) -> bool:
        """Mark a job as currently being processed"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE summary_queue
            SET status = 'processing',
                started_at = ?,
                attempts = attempts + 1
            WHERE job_id = ? AND status = 'queued'
        ''', (datetime.now().isoformat(), job_id))

        updated = cursor.rowcount > 0
        conn.commit()
        conn.close()

        return updated

    def mark_completed(self, job_id: str) -> bool:
        """Mark a job as successfully completed"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE summary_queue
            SET status = 'completed',
                completed_at = ?,
                error_message = NULL
            WHERE job_id = ?
        ''', (datetime.now().isoformat(), job_id))

        updated = cursor.rowcount > 0
        conn.commit()
        conn.close()

        return updated

    def mark_failed(self, job_id: str, error_message: str = None) -> bool:
        """Mark a job as failed (will retry if attempts < max_attempts)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Check if we've hit max attempts
        cursor.execute('''
            SELECT attempts, max_attempts FROM summary_queue WHERE job_id = ?
        ''', (job_id,))

        row = cursor.fetchone()
        if not row:
            conn.close()
            return False

        attempts, max_attempts = row

        # If we've exceeded max attempts, mark as failed permanently
        if attempts >= max_attempts:
            new_status = 'failed'
        else:
            new_status = 'queued'  # Retry

        cursor.execute('''
            UPDATE summary_queue
            SET status = ?,
                error_message = ?
            WHERE job_id = ?
        ''', (new_status, error_message, job_id))

        updated = cursor.rowcount > 0
        conn.commit()
        conn.close()

        return updated

    def reset_job_to_queued(self, job_id: str) -> bool:
        """Reset a job to queued status without incrementing attempts (for connection errors)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE summary_queue
            SET status = 'queued',
                started_at = NULL,
                error_message = 'LLM service temporarily unavailable'
            WHERE job_id = ?
        ''', (job_id,))

        updated = cursor.rowcount > 0
        conn.commit()
        conn.close()

        return updated

    def get_queue_status(self) -> Dict:
        """Get overall queue statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN status = 'queued' THEN 1 ELSE 0 END) as queued,
                SUM(CASE WHEN status = 'processing' THEN 1 ELSE 0 END) as processing,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed
            FROM summary_queue
        ''')

        row = cursor.fetchone()
        conn.close()

        return {
            'total': row[0] or 0,
            'queued': row[1] or 0,
            'processing': row[2] or 0,
            'completed': row[3] or 0,
            'failed': row[4] or 0
        }

    def get_queue_jobs(self, status: str = None, limit: int = 50) -> List[Dict]:
        """Get jobs in the queue with optional status filter"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        if status:
            cursor.execute('''
                SELECT q.*, j.title, j.company
                FROM summary_queue q
                JOIN jobs j ON q.job_id = j.job_id
                WHERE q.status = ?
                ORDER BY q.queued_at DESC
                LIMIT ?
            ''', (status, limit))
        else:
            cursor.execute('''
                SELECT q.*, j.title, j.company
                FROM summary_queue q
                JOIN jobs j ON q.job_id = j.job_id
                ORDER BY q.queued_at DESC
                LIMIT ?
            ''', (limit,))

        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def clear_completed(self) -> int:
        """Remove completed jobs from the queue"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM summary_queue WHERE status = 'completed'")
        deleted = cursor.rowcount

        conn.commit()
        conn.close()

        return deleted

    def clear_all(self) -> int:
        """Clear all jobs from the queue (all statuses)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM summary_queue")
        deleted = cursor.rowcount

        conn.commit()
        conn.close()

        return deleted

    def clear_by_status(self, status: str) -> int:
        """Remove jobs with specific status from the queue"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM summary_queue WHERE status = ?", (status,))
        deleted = cursor.rowcount

        conn.commit()
        conn.close()

        return deleted

    def reset_stuck_jobs(self, timeout_minutes: int = 10) -> int:
        """Reset jobs stuck in 'processing' state back to 'queued'"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE summary_queue
            SET status = 'queued'
            WHERE status = 'processing'
            AND datetime(started_at) < datetime('now', '-' || ? || ' minutes')
        ''', (timeout_minutes,))

        reset_count = cursor.rowcount
        conn.commit()
        conn.close()

        return reset_count
