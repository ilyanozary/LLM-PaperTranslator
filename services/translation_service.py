"""Translation Service - Handles translation jobs"""
import os
import logging
import threading
from pathlib import Path
from datetime import datetime, timezone
from services.pdf_translator import translate_pdf, extract_text, split_text, translate_chunk

logger = logging.getLogger(__name__)


def add_job_log(job, level, message):
    """Add a log entry to the job"""
    try:
        from app import TranslationJobLog, db
        log = TranslationJobLog(
            job_id=job.id,
            level=level,
            message=message
        )
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        logger.warning(f"Could not add log entry: {e}")


class TranslationService:
    """Service for managing translation jobs"""
    
    @staticmethod
    def process_job(job, filepath, upload_folder):
        """
        Process a translation job in background
        
        Args:
            job: TranslationJob instance
            filepath: Path to uploaded PDF file
            upload_folder: Folder to save output files
        """
        # Capture job_id before thread starts
        job_id = job.id
        
        def process():
            # Import here to avoid circular import
            from app import app, db, TranslationJob
            with app.app_context():
                try:
                    # Reload job from database in this thread context
                    job = db.session.get(TranslationJob, job_id)
                    if not job:
                        logger.error(f"[Job {job_id}] Job not found in database")
                        return
                    
                    # Update job status
                    job.status = 'processing'
                    job.start_time = datetime.now(timezone.utc)
                    db.session.commit()
                    logger.info(f"[Job {job.id}] Started processing: {job.filename}")
                    add_job_log(job, 'info', f'شروع پردازش فایل: {job.filename}')
                    
                    # Extract text
                    logger.info(f"[Job {job.id}] Extracting text from PDF...")
                    add_job_log(job, 'info', 'در حال استخراج متن از PDF...')
                    text = extract_text(filepath)
                    if not text:
                        job.status = 'failed'
                        job.error_message = 'No text extracted from PDF'
                        db.session.commit()
                        logger.error(f"[Job {job.id}] Failed: No text extracted from PDF")
                        add_job_log(job, 'error', 'خطا: امکان استخراج متن از PDF وجود ندارد')
                        return
                    
                    # Split into chunks
                    chunks = split_text(text)
                    job.chunks_total = len(chunks)
                    db.session.commit()
                    logger.info(f"[Job {job.id}] Extracted {len(text)} characters, split into {len(chunks)} chunks")
                    add_job_log(job, 'info', f'متن استخراج شد: {len(text)} کاراکتر، تقسیم به {len(chunks)} بخش')
                    
                    # Translate chunks
                    translated_text = ""
                    start_time = datetime.now(timezone.utc)
                    for i, chunk in enumerate(chunks, start=1):
                        try:
                            chunk_start = datetime.now(timezone.utc)
                            logger.info(f"[Job {job.id}] Translating chunk {i}/{len(chunks)}...")
                            add_job_log(job, 'info', f'در حال ترجمه بخش {i}/{len(chunks)}...')
                            
                            translated_chunk = translate_chunk(chunk, job.source_language, job.target_language)
                            translated_text += translated_chunk + "\n\n"
                            
                            # Update progress
                            job.chunks_completed = i
                            db.session.commit()
                            
                            # Log progress
                            chunk_time = (datetime.now(timezone.utc) - chunk_start).total_seconds()
                            progress = int((i / len(chunks)) * 100)
                            elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
                            avg_time_per_chunk = elapsed / i
                            remaining_chunks = len(chunks) - i
                            estimated_remaining = avg_time_per_chunk * remaining_chunks
                            
                            logger.info(f"[Job {job.id}] Chunk {i}/{len(chunks)} completed ({progress}%) - "
                                      f"Time: {chunk_time:.1f}s - "
                                      f"Elapsed: {elapsed:.1f}s - "
                                      f"Estimated remaining: {estimated_remaining:.1f}s")
                            
                            log_msg = f'بخش {i}/{len(chunks)} تکمیل شد ({progress}%) - زمان: {chunk_time:.1f}ث - زمان باقی‌مانده: ~{int(estimated_remaining)}ث'
                            add_job_log(job, 'info', log_msg)
                            
                        except Exception as e:
                            job.status = 'failed'
                            job.error_message = f"Error in chunk {i}: {str(e)}"
                            db.session.commit()
                            logger.error(f"[Job {job.id}] Failed at chunk {i}/{len(chunks)}: {str(e)}")
                            add_job_log(job, 'error', f'خطا در بخش {i}: {str(e)}')
                            return
                    
                    # Save output
                    logger.info(f"[Job {job.id}] All chunks translated, saving file...")
                    add_job_log(job, 'info', 'همه بخش‌ها ترجمه شد، در حال ذخیره فایل...')
                    out_name = f"translated_{Path(job.filename).stem}.txt"
                    output_path = os.path.join(upload_folder, out_name)
                    with open(output_path, "w", encoding="utf-8") as f:
                        f.write(translated_text.strip())
                    
                    # Update job status
                    job.output_file = out_name
                    job.status = 'completed'
                    job.completed_at = datetime.now(timezone.utc)
                    total_time = (job.completed_at - job.start_time).total_seconds()
                    db.session.commit()
                    
                    logger.info(f"[Job {job.id}] ✓ Completed successfully in {total_time:.1f} seconds - Output: {out_name}")
                    add_job_log(job, 'info', f'✓ تکمیل شد! زمان کل: {int(total_time)} ثانیه - فایل خروجی: {out_name}')
                    
                except Exception as e:
                    try:
                        job = db.session.get(TranslationJob, job_id)
                        if job:
                            job.status = 'failed'
                            job.error_message = str(e)
                            db.session.commit()
                            logger.error(f"[Job {job_id}] ✗ Failed with error: {str(e)}")
                            add_job_log(job, 'error', f'✗ خطا: {str(e)}')
                        else:
                            logger.error(f"[Job {job_id}] ✗ Failed with error (job not found): {str(e)}")
                    except Exception as db_error:
                        logger.error(f"[Job {job_id}] ✗ Failed with error: {str(e)} | DB error: {str(db_error)}")
        
        # Start background thread
        thread = threading.Thread(target=process, name=f"TranslationJob-{job_id}")
        thread.daemon = True
        thread.start()
        logger.info(f"[Job {job_id}] Background thread started for file: {job.filename}")

