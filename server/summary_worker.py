"""
Background Worker for Job Summarization
Runs independently from Flask server, processing the summary queue
"""
import threading
import time
from typing import Optional
from queue_manager import QueueManager
from summarizer import JobSummarizer
from config import Config


class SummaryWorker:
    def __init__(self, db_path: str, poll_interval: int = 5, health_check_interval: int = 30):
        self.db_path = db_path
        self.poll_interval = poll_interval
        self.health_check_interval = health_check_interval
        self.queue_manager = QueueManager(db_path)
        self.summarizer = JobSummarizer(db_path)
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.llm_healthy = True
        self.last_health_check = 0
        self.stats = {
            'processed': 0,
            'succeeded': 0,
            'failed': 0,
            'last_processed': None,
            'llm_status': 'unknown'
        }

    def start(self):
        """Start the background worker thread"""
        if self.running:
            print("Worker already running")
            return

        self.running = True
        self.thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.thread.start()
        print(f"Summary worker started (polling every {self.poll_interval}s)")

    def stop(self):
        """Stop the background worker thread"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=10)
        print("Summary worker stopped")

    def _check_llm_health(self) -> bool:
        """Check if LLM service is healthy (with caching to avoid too many checks)"""
        current_time = time.time()

        # Only check health every N seconds to avoid hammering the service
        if current_time - self.last_health_check < self.health_check_interval:
            return self.llm_healthy

        self.last_health_check = current_time
        was_healthy = self.llm_healthy
        self.llm_healthy = self.summarizer.check_health()

        # Log status changes
        if was_healthy and not self.llm_healthy:
            print(f"\n⚠️  LLM service is OFFLINE - pausing job processing")
            print(f"   Will retry health check in {self.health_check_interval}s")
            self.stats['llm_status'] = 'offline'
        elif not was_healthy and self.llm_healthy:
            print(f"\n✓ LLM service is back ONLINE - resuming job processing")
            self.stats['llm_status'] = 'online'
        else:
            self.stats['llm_status'] = 'online' if self.llm_healthy else 'offline'

        return self.llm_healthy

    def _worker_loop(self):
        """Main worker loop - polls queue and processes jobs"""
        # Reset any stuck jobs on startup
        stuck_count = self.queue_manager.reset_stuck_jobs(timeout_minutes=10)
        if stuck_count > 0:
            print(f"Reset {stuck_count} stuck jobs on startup")

        while self.running:
            try:
                # Check LLM health before processing
                if not self._check_llm_health():
                    # LLM is offline, wait longer before checking again
                    time.sleep(self.poll_interval)
                    continue

                # Check for next job
                job = self.queue_manager.get_next_job()

                if job:
                    self._process_job(job)
                else:
                    # No jobs in queue, wait before checking again
                    time.sleep(self.poll_interval)

            except Exception as e:
                print(f"Worker error: {e}")
                time.sleep(self.poll_interval)

    def _process_job(self, job: dict):
        """Process a single job from the queue"""
        job_id = job['job_id']
        title = job.get('title', 'Unknown')

        try:
            print(f"\n[Worker] Processing: {title[:50]}...")

            # Mark as processing
            if not self.queue_manager.mark_processing(job_id):
                print(f"  Failed to mark {job_id} as processing (may have been taken)")
                return

            # Generate summary using the summarizer
            summary = self.summarizer.summarize_job(job)

            if summary:
                # Save the summary
                self.summarizer.save_summary(job_id, summary)

                # Mark as completed
                self.queue_manager.mark_completed(job_id)

                self.stats['succeeded'] += 1
                self.stats['processed'] += 1
                self.stats['last_processed'] = job_id

                print(f"  ✓ Summary generated ({len(summary)} chars)")

            else:
                # Mark as failed (will retry if attempts < max)
                self.queue_manager.mark_failed(job_id, "Failed to generate summary")

                self.stats['failed'] += 1
                self.stats['processed'] += 1

                print(f"  ✗ Failed to generate summary")

        except (ConnectionError, TimeoutError) as e:
            # Connection errors - don't count as job failure, reset to queued
            error_msg = f"LLM service unavailable: {str(e)}"
            print(f"  ⚠️  Connection error: {error_msg}")
            print(f"  Returning job to queue for retry...")

            # Reset job back to queued status (don't increment attempts)
            self.queue_manager.reset_job_to_queued(job_id)

            # Mark LLM as unhealthy to trigger health check
            self.llm_healthy = False
            self.last_health_check = 0

        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            print(f"  Error processing {job_id}: {error_msg}")

            # Check if it's a service/model availability error (not a job-specific error)
            is_service_error = (
                'ConnectionError' in error_msg or
                'HTTPConnectionPool' in error_msg or
                'model' in error_msg.lower() and 'not found' in error_msg.lower() or
                '404' in error_msg or
                'Model not found' in error_msg
            )

            if is_service_error:
                if 'model' in error_msg.lower() and 'not found' in error_msg.lower():
                    print(f"  ⚠️  Model not available - please ensure model is pulled")
                    print(f"  Run: ollama pull ministral-3:3b")
                else:
                    print(f"  ⚠️  Service error detected - returning to queue")

                self.queue_manager.reset_job_to_queued(job_id)
                self.llm_healthy = False
                self.last_health_check = 0
            else:
                # Other errors - mark as failed
                self.queue_manager.mark_failed(job_id, error_msg)
                self.stats['failed'] += 1
                self.stats['processed'] += 1

        # Small delay between jobs
        time.sleep(2)

    def get_stats(self) -> dict:
        """Get worker statistics"""
        queue_status = self.queue_manager.get_queue_status()

        return {
            'worker_running': self.running,
            'processed_total': self.stats['processed'],
            'succeeded': self.stats['succeeded'],
            'failed': self.stats['failed'],
            'last_processed': self.stats['last_processed'],
            'llm_status': self.stats.get('llm_status', 'unknown'),
            'llm_healthy': self.llm_healthy,
            'queue': queue_status
        }


# Global worker instance
_worker_instance: Optional[SummaryWorker] = None


def get_worker(db_path: str = None) -> SummaryWorker:
    """Get or create the global worker instance"""
    global _worker_instance

    if _worker_instance is None:
        if db_path is None:
            db_path = Config.DATABASE_PATH
        _worker_instance = SummaryWorker(db_path)

    return _worker_instance


def start_worker(db_path: str = None):
    """Start the global worker"""
    worker = get_worker(db_path)
    worker.start()
    return worker


def stop_worker():
    """Stop the global worker"""
    global _worker_instance
    if _worker_instance:
        _worker_instance.stop()
