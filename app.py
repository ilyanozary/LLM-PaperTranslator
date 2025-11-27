#!/usr/bin/env python3
"""Flask application for PDF Translation Admin Panel"""
import os
import logging
from flask import Flask, request, redirect, url_for, flash, send_from_directory, render_template_string, jsonify
from flask_admin import Admin, expose
from flask_admin.contrib.sqla import ModelView
from flask_admin.base import BaseView
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta, timezone

# Import services and config
from services.translation_service import TranslationService
from config import SECRET_KEY, SQLALCHEMY_DATABASE_URI, UPLOAD_FOLDER, MAX_CONTENT_LENGTH

app = Flask(__name__)
app.config['SECRET_KEY'] = SECRET_KEY
app.config['SQLALCHEMY_DATABASE_URI'] = SQLALCHEMY_DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

db = SQLAlchemy(app)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Create upload folder
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Database Model
class TranslationJob(db.Model):
    """Translation job model"""
    __tablename__ = 'translation_job'
    
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    source_language = db.Column(db.String(10), default='en')
    target_language = db.Column(db.String(10), default='fa')
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = db.Column(db.DateTime, nullable=True)
    output_file = db.Column(db.String(255), nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    chunks_total = db.Column(db.Integer, default=0)
    chunks_completed = db.Column(db.Integer, default=0)
    start_time = db.Column(db.DateTime, nullable=True)
    
    # Relationship to logs
    logs = db.relationship('TranslationJobLog', backref='job', lazy='dynamic', cascade='all, delete-orphan', order_by='TranslationJobLog.created_at')
    
    @property
    def progress_percent(self):
        """Calculate progress percentage"""
        if self.chunks_total > 0:
            return int((self.chunks_completed / self.chunks_total) * 100)
        return 0
    
    @property
    def elapsed_time(self):
        """Get elapsed time as string"""
        if self.start_time:
            delta = datetime.now(timezone.utc) - self.start_time
            return str(delta).split('.')[0]
        return None
    
    @property
    def elapsed_time_seconds(self):
        """Get elapsed time in seconds"""
        if self.start_time:
            return int((datetime.now(timezone.utc) - self.start_time).total_seconds())
        return 0
    
    @property
    def estimated_remaining(self):
        """Estimate remaining time"""
        if self.status == 'processing' and self.chunks_completed > 0 and self.start_time:
            elapsed = (datetime.now(timezone.utc) - self.start_time).total_seconds()
            rate = self.chunks_completed / elapsed if elapsed > 0 else 0
            if rate > 0:
                remaining_chunks = self.chunks_total - self.chunks_completed
                remaining_seconds = remaining_chunks / rate
                return str(timedelta(seconds=int(remaining_seconds)))
        return None
    
    @property
    def estimated_remaining_seconds(self):
        """Estimate remaining time in seconds"""
        if self.status == 'processing' and self.chunks_completed > 0 and self.start_time:
            elapsed = (datetime.now(timezone.utc) - self.start_time).total_seconds()
            rate = self.chunks_completed / elapsed if elapsed > 0 else 0
            if rate > 0:
                remaining_chunks = self.chunks_total - self.chunks_completed
                return int(remaining_chunks / rate)
        return 0


class TranslationJobLog(db.Model):
    """Translation job log entries"""
    __tablename__ = 'translation_job_log'
    
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey('translation_job.id'), nullable=False)
    level = db.Column(db.String(20), nullable=False)  # info, error, warning
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    def __repr__(self):
        return f'<TranslationJobLog {self.id}: {self.level}>'

# Admin Views
class UploadView(BaseView):
    @expose('/', methods=('GET', 'POST'))
    def index(self):
        if request.method == 'POST':
            if 'file' not in request.files:
                flash('No file uploaded', 'error')
                return redirect(url_for('upload.index'))
            
            file = request.files['file']
            source_lang = request.form.get('source_lang', 'en')
            target_lang = request.form.get('target_lang', 'fa')
            
            if file and file.filename.endswith('.pdf'):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                job = TranslationJob(
                    filename=filename,
                    source_language=source_lang,
                    target_language=target_lang,
                    status='pending'
                )
                db.session.add(job)
                db.session.commit()
                
                # Process translation using service
                TranslationService.process_job(job, filepath, app.config['UPLOAD_FOLDER'])
                
                flash(f'File uploaded and translation job #{job.id} started', 'success')
                return redirect(url_for('translationjob.index_view'))
            else:
                flash('Invalid file type. Please upload a PDF file.', 'error')
        
        try:
            return self.render('admin/upload.html')
        except:
            # Fallback HTML if template not found
            html = '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Upload PDF</title>
                <link rel="stylesheet" href="https://maxcdn.bootstrapcdn.com/bootstrap/3.3.7/css/bootstrap.min.css">
            </head>
            <body>
                <div class="container" style="margin-top: 50px;">
                    <h2>Upload PDF for Translation</h2>
                    <form method="post" enctype="multipart/form-data">
                        <div class="form-group">
                            <label>PDF File:</label>
                            <input type="file" name="file" accept=".pdf" required class="form-control">
                        </div>
                        <div class="form-group">
                            <label>Source Language:</label>
                            <select name="source_lang" class="form-control">
                                <option value="en">English</option>
                                <option value="fa">Persian</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Target Language:</label>
                            <select name="target_lang" class="form-control">
                                <option value="fa">Persian</option>
                                <option value="en">English</option>
                            </select>
                        </div>
                        <button type="submit" class="btn btn-primary">Upload and Translate</button>
                        <a href="/admin" class="btn btn-default">Cancel</a>
                    </form>
                </div>
            </body>
            </html>
            '''
            return render_template_string(html)

def format_time_duration(seconds):
    """Format seconds into human readable duration"""
    if not seconds or seconds == 0:
        return '<span style="color:#999;">-</span>'
    
    if seconds < 60:
        return f'<span style="color:#5cb85c;font-weight:bold;">{int(seconds)}ث</span>'
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f'<span style="color:#5cb85c;font-weight:bold;">{minutes}د {secs}ث</span>'
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f'<span style="color:#5cb85c;font-weight:bold;">{hours}س {minutes}د</span>'


def format_time_remaining(seconds):
    """Format remaining time into human readable format"""
    if not seconds or seconds == 0:
        return '<span style="color:#999;">-</span>'
    
    if seconds < 60:
        return f'<span style="color:#f0ad4e;font-weight:bold;">~{int(seconds)}ث</span>'
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f'<span style="color:#f0ad4e;font-weight:bold;">~{minutes}د {secs}ث</span>'
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f'<span style="color:#f0ad4e;font-weight:bold;">~{hours}س {minutes}د</span>'


class TranslationJobView(ModelView):
    can_create = False
    can_edit = True
    can_delete = True
    column_list = ['id', 'filename', 'source_language', 'target_language', 'status', 
                   'progress_percent', 'chunks_completed', 'chunks_total', 
                   'elapsed_time', 'estimated_remaining', 'created_at', 'output_file']
    column_labels = {
        'id': 'شناسه',
        'filename': 'نام فایل',
        'source_language': 'زبان مبدأ',
        'target_language': 'زبان مقصد',
        'status': 'وضعیت',
        'progress_percent': 'پیشرفت',
        'chunks_completed': 'انجام شده',
        'chunks_total': 'کل',
        'elapsed_time': 'زمان گذشته',
        'estimated_remaining': 'زمان باقی‌مانده',
        'created_at': 'تاریخ ایجاد',
        'output_file': 'فایل خروجی'
    }
    column_searchable_list = ['filename', 'status']
    column_filters = ['status', 'source_language', 'target_language', 'created_at']
    form_excluded_columns = ['created_at', 'completed_at', 'progress_percent', 'logs']
    column_default_sort = ('created_at', True)
    
    def _progress_formatter(view, context, model, name):
        if model.chunks_total > 0:
            percent = int((model.chunks_completed / model.chunks_total) * 100)
            if model.status == 'processing':
                return f'''
                <div style="width:220px;">
                    <div style="background:#5bc0de;height:25px;border-radius:5px;position:relative;overflow:hidden;">
                        <div style="background:#337ab7;color:white;height:100%;width:{percent}%;display:flex;align-items:center;justify-content:center;font-weight:bold;transition:width 0.3s;">
                            {percent}%
                        </div>
                    </div>
                    <small style="color:#666;">{model.chunks_completed}/{model.chunks_total} chunk</small>
                </div>
                '''
            elif model.status == 'completed':
                return f'<span style="color:#5cb85c;font-weight:bold;font-size:14px;">✓ {percent}%</span>'
            elif model.status == 'failed':
                return f'<span style="color:#d9534f;font-weight:bold;font-size:14px;">✗ خطا</span>'
            else:
                return f'<span style="color:#999;">{percent}%</span>'
        return '<span style="color:#999;">0%</span>'
    
    def _format_elapsed_time(view, context, model, name):
        if model.status == 'processing' and model.start_time:
            seconds = model.elapsed_time_seconds
            return format_time_duration(seconds)
        elif model.status == 'completed' and model.start_time and model.completed_at:
            seconds = int((model.completed_at - model.start_time).total_seconds())
            return format_time_duration(seconds)
        return '<span style="color:#999;">-</span>'
    
    def _format_remaining_time(view, context, model, name):
        if model.status == 'processing':
            seconds = model.estimated_remaining_seconds
            if seconds > 0:
                return format_time_remaining(seconds)
        return '<span style="color:#999;">-</span>'
    
    def _format_status(view, context, model, name):
        status_colors = {
            'pending': ('#999', '⏳ در انتظار'),
            'processing': ('#5bc0de', '⚙️ در حال پردازش'),
            'completed': ('#5cb85c', '✓ تکمیل شده'),
            'failed': ('#d9534f', '✗ خطا')
        }
        color, label = status_colors.get(model.status, ('#999', model.status))
        return f'<span style="color:{color};font-weight:bold;">{label}</span>'
    
    def _format_output_file(view, context, model, name):
        if model.output_file:
            return f'<a href="/admin/download/{model.id}" target="_blank" style="color:#337ab7;text-decoration:none;">📥 {model.output_file}</a>'
        return '<span style="color:#999;">-</span>'
    
    def _format_chunks(view, context, model, name):
        if name == 'chunks_completed':
            return f'<span style="color:#337ab7;font-weight:bold;">{model.chunks_completed}</span>'
        return str(getattr(model, name))
    
    column_formatters = {
        'output_file': _format_output_file,
        'progress_percent': _progress_formatter,
        'elapsed_time': _format_elapsed_time,
        'estimated_remaining': _format_remaining_time,
        'status': _format_status,
        'chunks_completed': _format_chunks,
        'chunks_total': _format_chunks
    }
    
    def _list_view(self, *args, **kwargs):
        self.column_formatters = self.column_formatters or {}
        return super()._list_view(*args, **kwargs)
    
    def _formatter_id(view, context, model, name):
        return f'<a href="/admin/translationjob/detail/{model.id}/" style="color:#337ab7;text-decoration:none;font-weight:bold;">#{model.id}</a>'
    
    column_formatters['id'] = _formatter_id
    
    @expose('/detail/<int:id>/')
    def detail_view(self, id):
        job = TranslationJob.query.get_or_404(id)
        logs = job.logs.order_by(TranslationJobLog.created_at.desc()).limit(200).all()
        
        # Format times
        elapsed_seconds = job.elapsed_time_seconds if job.start_time else 0
        remaining_seconds = job.estimated_remaining_seconds if job.status == 'processing' else 0
        
        # Format elapsed time
        if elapsed_seconds < 60:
            elapsed_str = f"{int(elapsed_seconds)}ث"
        elif elapsed_seconds < 3600:
            elapsed_str = f"{int(elapsed_seconds//60)}د {int(elapsed_seconds%60)}ث"
        else:
            elapsed_str = f"{int(elapsed_seconds//3600)}س {int((elapsed_seconds%3600)//60)}د"
        
        # Format remaining time
        remaining_str = ""
        if remaining_seconds > 0:
            if remaining_seconds < 60:
                remaining_str = f"~{int(remaining_seconds)}ث"
            elif remaining_seconds < 3600:
                remaining_str = f"~{int(remaining_seconds//60)}د {int(remaining_seconds%60)}ث"
            else:
                remaining_str = f"~{int(remaining_seconds//3600)}س {int((remaining_seconds%3600)//60)}د"
        
        # Status labels
        status_labels = {
            'pending': '⏳ در انتظار',
            'processing': '⚙️ در حال پردازش',
            'completed': '✓ تکمیل شده',
            'failed': '✗ خطا'
        }
        status_label = status_labels.get(job.status, job.status)
        
        # Build logs HTML
        logs_html = ""
        for log in reversed(logs):
            icon = {'info': 'ℹ️', 'error': '❌', 'warning': '⚠️'}.get(log.level, '📝')
            logs_html += f'''
                        <div class="log-entry log-{log.level}">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <div>
                                    <strong>{icon} {log.message}</strong>
                                </div>
                                <span class="log-time">{log.created_at.strftime("%H:%M:%S")}</span>
                            </div>
                        </div>
                        '''
        
        # Build optional rows
        remaining_row = f'<tr><td><strong>زمان باقی‌مانده:</strong></td><td><span class="time-badge remaining-badge">{remaining_str}</span></td></tr>' if remaining_seconds > 0 else ''
        completed_row = f'<tr><td><strong>تاریخ تکمیل:</strong></td><td>{job.completed_at.strftime("%Y-%m-%d %H:%M:%S")}</td></tr>' if job.completed_at else ''
        output_row = f'<tr><td><strong>فایل خروجی:</strong></td><td><a href="/admin/download/{job.id}" target="_blank">📥 {job.output_file}</a></td></tr>' if job.output_file else ''
        error_row = f'<tr><td><strong>خطا:</strong></td><td style="color:red;">{job.error_message}</td></tr>' if job.error_message else ''
        
        detail_html = f'''
        <!DOCTYPE html>
        <html dir="rtl">
        <head>
            <title>جزئیات Job #{job.id}</title>
            <link rel="stylesheet" href="https://maxcdn.bootstrapcdn.com/bootstrap/3.3.7/css/bootstrap.min.css">
            <style>
                body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f5f5; padding: 20px; }}
                .card {{ background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                .status-badge {{ padding: 5px 15px; border-radius: 20px; font-weight: bold; display: inline-block; }}
                .status-pending {{ background: #f0f0f0; color: #666; }}
                .status-processing {{ background: #d1ecf1; color: #0c5460; }}
                .status-completed {{ background: #d4edda; color: #155724; }}
                .status-failed {{ background: #f8d7da; color: #721c24; }}
                .log-entry {{ padding: 10px; margin: 5px 0; border-right: 3px solid; border-radius: 3px; }}
                .log-info {{ background: #e7f3ff; border-color: #337ab7; }}
                .log-error {{ background: #ffe7e7; border-color: #d9534f; }}
                .log-warning {{ background: #fff4e7; border-color: #f0ad4e; }}
                .time-badge {{ padding: 8px 15px; background: #5cb85c; color: white; border-radius: 5px; font-weight: bold; display: inline-block; margin: 5px; }}
                .remaining-badge {{ background: #f0ad4e; }}
                .progress-bar-custom {{ height: 30px; background: #e9ecef; border-radius: 15px; overflow: hidden; margin: 10px 0; }}
                .progress-fill {{ height: 100%; background: linear-gradient(90deg, #337ab7, #5bc0de); display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; transition: width 0.3s; }}
                .log-time {{ color: #999; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container-fluid">
                <h2>جزئیات Job #{job.id}</h2>
                
                <div class="card">
                    <h3>اطلاعات Job</h3>
                    <table class="table">
                        <tr><td><strong>نام فایل:</strong></td><td>{job.filename}</td></tr>
                        <tr><td><strong>زبان مبدأ:</strong></td><td>{job.source_language}</td></tr>
                        <tr><td><strong>زبان مقصد:</strong></td><td>{job.target_language}</td></tr>
                        <tr><td><strong>وضعیت:</strong></td><td><span class="status-badge status-{job.status}">{status_label}</span></td></tr>
                        <tr><td><strong>پیشرفت:</strong></td><td>
                            <div class="progress-bar-custom">
                                <div class="progress-fill" style="width: {job.progress_percent}%;">
                                    {job.progress_percent}%
                                </div>
                            </div>
                            <small>{job.chunks_completed}/{job.chunks_total} بخش</small>
                        </td></tr>
                        <tr><td><strong>زمان گذشته:</strong></td><td><span class="time-badge">{elapsed_str}</span></td></tr>
                        {remaining_row}
                        <tr><td><strong>تاریخ ایجاد:</strong></td><td>{job.created_at.strftime('%Y-%m-%d %H:%M:%S')}</td></tr>
                        {completed_row}
                        {output_row}
                        {error_row}
                    </table>
                </div>
                
                <div class="card">
                    <h3>لاگ‌ها ({len(logs)} مورد)</h3>
                    <div style="max-height: 600px; overflow-y: auto;">
                        {logs_html}
                    </div>
                </div>
                
                <a href="/admin/translationjob/" class="btn btn-default">← بازگشت</a>
            </div>
        </body>
        </html>
        '''
        return render_template_string(detail_html)

# Setup Admin
admin = Admin(app, name='PDF Translator Admin')
admin.add_view(TranslationJobView(TranslationJob, db.session, name='Translation Jobs', endpoint='translationjob'))
admin.add_view(UploadView(name='Upload PDF', endpoint='upload'))

# Routes
@app.route('/admin/download/<int:job_id>')
def download_file(job_id):
    job = TranslationJob.query.get_or_404(job_id)
    if job.output_file:
        return send_from_directory(app.config['UPLOAD_FOLDER'], job.output_file, as_attachment=True)
    flash('File not found', 'error')
    return redirect(url_for('translationjob.index_view'))

@app.route('/admin/api/job/<int:job_id>/status')
def job_status(job_id):
    job = TranslationJob.query.get_or_404(job_id)
    return jsonify({
        'id': job.id,
        'status': job.status,
        'filename': job.filename,
        'chunks_completed': job.chunks_completed,
        'chunks_total': job.chunks_total,
        'progress_percent': job.progress_percent,
        'elapsed_time': job.elapsed_time,
        'elapsed_time_seconds': job.elapsed_time_seconds,
        'estimated_remaining': job.estimated_remaining,
        'estimated_remaining_seconds': job.estimated_remaining_seconds,
        'error_message': job.error_message
    })

@app.route('/admin/api/job/<int:job_id>/logs')
def job_logs(job_id):
    job = TranslationJob.query.get_or_404(job_id)
    logs = job.logs.order_by(TranslationJobLog.created_at.desc()).limit(50).all()
    return jsonify({
        'logs': [{
            'id': log.id,
            'level': log.level,
            'message': log.message,
            'created_at': log.created_at.isoformat()
        } for log in logs]
    })

# Initialize database
def init_db():
    with app.app_context():
        db.create_all()
        
        # Add missing columns if table exists but column doesn't
        try:
            from sqlalchemy import inspect, text
            inspector = inspect(db.engine)
            
            # Check translation_job table
            try:
                columns = [col['name'] for col in inspector.get_columns('translation_job')]
                if 'start_time' not in columns:
                    logger.info("Adding missing 'start_time' column to translation_job table...")
                    with db.engine.connect() as conn:
                        conn.execute(text("ALTER TABLE translation_job ADD COLUMN start_time DATETIME"))
                        conn.commit()
                    logger.info("Column 'start_time' added successfully")
            except Exception as e:
                logger.warning(f"Could not check/add columns to translation_job: {e}")
        except Exception as e:
            logger.warning(f"Database inspection error: {e}")

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
