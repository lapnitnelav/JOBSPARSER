"""
Job Description Summarizer Service
Uses a local LLM to extract key tasks and requirements from job descriptions.
"""
import sqlite3
import json
import requests
from typing import Dict, List, Optional
from datetime import datetime
import time

# Local LLM configuration
# Supports: Ollama (recommended), LM Studio, or any OpenAI-compatible API
#
# Ollama setup:
#   1. Install: https://ollama.ai
#   2. Pull a model: ollama pull llama3.2:3b  (or mistral, qwen2.5, etc.)
#   3. Ollama runs automatically on port 11434
#
# LM Studio setup:
#   1. Download LM Studio
#   2. Load a model and start local server (port 1234)

LLM_CONFIG = {
    'provider': 'ollama',  # 'ollama' or 'lmstudio' or 'openai-compatible'
    'base_url': 'http://localhost:11434',  # Ollama default
    # 'base_url': 'http://localhost:1234/v1',  # LM Studio default
    #'model': 'lfm2.5-thinking:latest',  # Your installed model
    'model': 'ministral-3:3b',  # Your installed model
    'max_tokens': 1024,
    'temperature': 0.3
}

SYSTEM_PROMPT = """You are a job description analyst. Your task is to read job descriptions and extract a concise summary of:

1. **Key Responsibilities** - The main tasks and duties the role requires
2. **Required Skills** - Technical skills, tools, and competencies needed
3. **Nice-to-Have** - Optional qualifications that would be beneficial

Be concise and use bullet points. Focus on actionable, specific items rather than generic statements.
Format your response as a structured summary."""

USER_PROMPT_TEMPLATE = """Analyze this job description and provide a structured summary:

Title: {title}
Company: {company}

Description:
{description}

Provide a concise summary with Key Responsibilities, Required Skills, and Nice-to-Have sections."""


class JobSummarizer:
    def __init__(self, db_path: str = "jobs.db"):
        self.db_path = db_path
        self._setup_llm_url()

    def _setup_llm_url(self):
        """Configure LLM endpoint based on provider"""
        provider = LLM_CONFIG.get('provider', 'ollama')
        base_url = LLM_CONFIG['base_url'].rstrip('/')

        if provider == 'ollama':
            # Ollama native API
            self.llm_url = f"{base_url}/api/chat"
            self.use_ollama_format = True
        else:
            # OpenAI-compatible (LM Studio, vLLM, etc.)
            if '/v1' not in base_url:
                base_url = f"{base_url}/v1"
            self.llm_url = f"{base_url}/chat/completions"
            self.use_ollama_format = False

    def get_jobs_needing_summary(self, limit: int = 10) -> List[Dict]:
        """Get jobs that have descriptions but no summary"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT job_id, title, company, description
            FROM jobs
            WHERE scrape_status = 'details_scraped'
              AND description IS NOT NULL
              AND description != ''
              AND (requirements IS NULL
                   OR requirements = '[]'
                   OR requirements NOT LIKE '%"summary":%')
            ORDER BY updated_at DESC
            LIMIT ?
        """, (limit,))

        jobs = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jobs

    def check_health(self) -> bool:
        """Quick health check to see if LLM service and model are available"""
        try:
            base_url = LLM_CONFIG['base_url'].rstrip('/')
            if self.use_ollama_format:
                # Ollama API - check if server is responding and model exists
                health_url = f"{base_url}/api/tags"
            else:
                # OpenAI-compatible
                health_url = f"{base_url}/models"

            response = requests.get(health_url, timeout=5)
            if response.status_code != 200:
                return False

            # For Ollama, also verify the specific model exists
            if self.use_ollama_format:
                models = self.check_models()
                model_name = LLM_CONFIG['model']
                if model_name not in models:
                    print(f"⚠️  Model '{model_name}' not found. Available: {models}")
                    print(f"   Run: ollama pull {model_name}")
                    return False

            return True
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            return False
        except Exception:
            return False

    def check_models(self) -> List[str]:
        """Check what models are available"""
        try:
            base_url = LLM_CONFIG['base_url'].rstrip('/')
            if self.use_ollama_format:
                # Ollama API
                models_url = f"{base_url}/api/tags"
            else:
                # OpenAI-compatible
                models_url = f"{base_url}/models"

            response = requests.get(models_url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if self.use_ollama_format:
                    # Ollama returns {"models": [...]}
                    models = [m.get('name', 'unknown') for m in data.get('models', [])]
                else:
                    # OpenAI format returns {"data": [...]}
                    models = [m.get('id', m.get('name', 'unknown')) for m in data.get('data', [])]
                return models
            return []
        except Exception as e:
            print(f"Could not fetch models: {e}")
            return []

    def call_llm(self, prompt: str, max_retries: int = 3) -> Optional[str]:
        """Call local LLM API with retry logic (supports Ollama and OpenAI-compatible)"""
        provider = LLM_CONFIG.get('provider', 'ollama')

        # Check available models once at the start
        available = self.check_models()
        if available:
            if LLM_CONFIG['model'] not in available and available:
                print(f"Warning: {LLM_CONFIG['model']} not found, using {available[0]}")
                LLM_CONFIG['model'] = available[0]

        # Build payload based on provider
        if self.use_ollama_format:
            # Ollama native format
            payload = {
                'model': LLM_CONFIG['model'],
                'messages': [
                    {'role': 'system', 'content': SYSTEM_PROMPT},
                    {'role': 'user', 'content': prompt}
                ],
                'stream': False,
                'options': {
                    'num_predict': LLM_CONFIG['max_tokens'],
                    'temperature': LLM_CONFIG['temperature']
                }
            }
        else:
            # OpenAI-compatible format
            payload = {
                'model': LLM_CONFIG['model'],
                'messages': [
                    {'role': 'system', 'content': SYSTEM_PROMPT},
                    {'role': 'user', 'content': prompt}
                ],
                'max_tokens': LLM_CONFIG['max_tokens'],
                'temperature': LLM_CONFIG['temperature'],
                'stream': False
            }

        last_error = None
        for attempt in range(1, max_retries + 1):
            try:
                print(f'[Attempt {attempt}/{max_retries}] Calling {provider} at {self.llm_url}')

                response = requests.post(
                    self.llm_url,
                    json=payload,
                    timeout=180  # Longer timeout for slower models
                )

                if response.status_code == 200:
                    data = response.json()
                    if self.use_ollama_format:
                        # Ollama format: {"message": {"content": "..."}}
                        content = data.get('message', {}).get('content', '')
                    else:
                        # OpenAI format: {"choices": [{"message": {"content": "..."}}]}
                        content = data['choices'][0]['message']['content']

                    # Check for empty response
                    if not content or len(content.strip()) < 50:
                        print(f"  Warning: Empty or very short response ({len(content)} chars)")
                        if attempt < max_retries:
                            print(f"  Retrying in {attempt * 2} seconds...")
                            time.sleep(attempt * 2)
                            continue
                        return None

                    print(f"  Success: Got {len(content)} chars")
                    return content
                elif response.status_code == 404:
                    # Model not found - don't retry, raise exception
                    error_data = response.json() if response.text else {}
                    error_msg = error_data.get('error', 'Model not found')
                    raise RuntimeError(f"Model not found (404): {error_msg}")
                else:
                    last_error = f"HTTP {response.status_code}: {response.text[:200]}"
                    print(f"  LLM API error: {last_error}")

            except requests.exceptions.Timeout:
                last_error = "Request timed out"
                print(f"  Timeout on attempt {attempt}")
            except requests.exceptions.ConnectionError as e:
                last_error = f"Connection error: {e}"
                print(f"  Cannot connect to LLM server at {self.llm_url}")
            except Exception as e:
                last_error = f"{type(e).__name__}: {e}"
                print(f"  Error: {last_error}")

            # Wait before retry with exponential backoff
            if attempt < max_retries:
                wait_time = attempt * 3  # 3s, 6s, 9s
                print(f"  Waiting {wait_time}s before retry...")
                time.sleep(wait_time)

        print(f"  Failed after {max_retries} attempts. Last error: {last_error}")
        return None

    def strip_html(self, html: str) -> str:
        """Convert HTML to plain text for LLM processing"""
        import re
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', ' ', html)
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def summarize_job(self, job: Dict) -> Optional[str]:
        """Generate summary for a single job"""
        description = self.strip_html(job.get('description', ''))

        if not description or len(description) < 50:
            return None

        # Truncate very long descriptions
        if len(description) > 8000:
            description = description[:8000] + "..."

        prompt = USER_PROMPT_TEMPLATE.format(
            title=job.get('title', 'Unknown'),
            company=job.get('company', 'Unknown'),
            description=description
        )

        return self.call_llm(prompt)

    def save_summary(self, job_id: str, summary: str) -> None:
        """Save summary to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Store summary in the requirements field as JSON
        cursor.execute('''
            UPDATE jobs
            SET requirements = ?,
                updated_at = ?
            WHERE job_id = ?
        ''', (
            json.dumps({'summary': summary}),
            datetime.now().isoformat(),
            job_id
        ))

        conn.commit()
        conn.close()

    def process_jobs(self, limit: int = 10) -> Dict:
        """Process multiple jobs and generate summaries"""
        jobs = self.get_jobs_needing_summary(limit)

        if not jobs:
            return {'processed': 0, 'message': 'No jobs need summarization'}

        results = {
            'processed': 0,
            'success': 0,
            'failed': 0,
            'jobs': []
        }

        print(f"Processing {len(jobs)} jobs...")

        for i, job in enumerate(jobs, 1):
            print(f"\n[{i}/{len(jobs)}] {job['title'][:50]}...")

            summary = self.summarize_job(job)

            if summary:
                self.save_summary(job['job_id'], summary)
                results['success'] += 1
                results['jobs'].append({
                    'job_id': job['job_id'],
                    'title': job['title'],
                    'status': 'success'
                })
                print(f"  ✓ Summary generated ({len(summary)} chars)")
            else:
                results['failed'] += 1
                results['jobs'].append({
                    'job_id': job['job_id'],
                    'title': job['title'],
                    'status': 'failed'
                })
                print(f"  ✗ Failed to generate summary")

            results['processed'] += 1

            # Small delay between jobs to give LLM breathing room
            if i < len(jobs):
                time.sleep(2)

        return results

    def get_summary(self, job_id: str) -> Optional[str]:
        """Get stored summary for a job"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT requirements FROM jobs WHERE job_id = ?', (job_id,))
        row = cursor.fetchone()
        conn.close()

        if row and row[0]:
            try:
                data = json.loads(row[0])
                return data.get('summary')
            except json.JSONDecodeError:
                return None
        return None


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Summarize job descriptions using local LLM')
    parser.add_argument('--limit', type=int, default=5, help='Number of jobs to process')
    parser.add_argument('--db', type=str, default='jobs.db', help='Database path')
    parser.add_argument('--provider', type=str, default='ollama',
                        choices=['ollama', 'lmstudio', 'openai-compatible'],
                        help='LLM provider (default: ollama)')
    parser.add_argument('--url', type=str, default=None,
                        help='LLM API base URL (auto-detected based on provider)')
    parser.add_argument('--model', type=str, default='lfm2.5-thinking:latest',
                        help='Model name (default: lfm2.5-thinking:latest)')

    args = parser.parse_args()

    # Update config based on provider
    LLM_CONFIG['provider'] = args.provider
    if args.url:
        LLM_CONFIG['base_url'] = args.url
    elif args.provider == 'ollama':
        LLM_CONFIG['base_url'] = 'http://localhost:11434'
    elif args.provider == 'lmstudio':
        LLM_CONFIG['base_url'] = 'http://localhost:1234/v1'
    LLM_CONFIG['model'] = args.model

    print("=" * 60)
    print("Job Description Summarizer")
    print("=" * 60)
    print(f"Database: {args.db}")
    print(f"Provider: {LLM_CONFIG['provider']}")
    print(f"LLM URL: {LLM_CONFIG['base_url']}")
    print(f"Model: {LLM_CONFIG['model']}")
    print(f"Processing up to {args.limit} jobs")
    print("=" * 60)

    summarizer = JobSummarizer(args.db)

    # Test LLM connection
    print("\nTesting LLM connection...")
    test_response = summarizer.call_llm("Say 'OK' if you can hear me.")
    if test_response:
        print(f"LLM responded: {test_response[:50]}...")
    else:
        print("Failed to connect to LLM. Exiting.")
        return

    # Process jobs
    results = summarizer.process_jobs(args.limit)

    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Processed: {results['processed']}")
    print(f"Success: {results['success']}")
    print(f"Failed: {results['failed']}")


if __name__ == '__main__':
    main()
