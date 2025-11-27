# LLM Paper Translator

A Flask-based web application for translating academic PDF documents using Large Language Models (LLMs) through the Liara AI API. The application provides an admin panel for managing translation jobs with real-time progress tracking and background processing.

## Features

- 📄 **PDF Text Extraction**: Automatically extracts text from PDF documents
- 🌐 **Multi-language Support**: Translate between multiple languages (default: English to Persian/Farsi)
- 🔄 **Background Processing**: Asynchronous translation jobs with real-time status updates
- 📊 **Admin Dashboard**: Built-in Flask-Admin panel for managing translation jobs
- 📈 **Progress Tracking**: Monitor translation progress with detailed logs and chunk-by-chunk updates
- 💾 **Job History**: SQLite database to store translation job history and status
- 🔍 **Text Chunking**: Intelligent text splitting to handle large documents
- 📝 **Output Management**: Automatic saving of translated text files

## Technology Stack

- **Backend**: Flask (Python web framework)
- **Database**: SQLAlchemy with SQLite
- **Admin Panel**: Flask-Admin
- **PDF Processing**: PyPDF2
- **LLM API**: Liara AI (OpenAI GPT-4o-mini)
- **Background Jobs**: Python threading

## Prerequisites

- Python 3.7 or higher
- pip (Python package manager)
- curl (for API requests)

## Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/ilyanozary/LLM-PaperTranslator.git
   cd LLM-PaperTranslator
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables** (optional):
   Create a `.env` file in the project root:
   ```env
   LIARA_API_KEY=your_api_key_here
   LIARA_BASE_URL=https://ai.liara.ir/api/your_endpoint/v1
   LIARA_MODEL=openai/gpt-4o-mini
   TRANSLATION_CHUNK_SIZE=2000
   SECRET_KEY=your-secret-key-here
   DATABASE_URL=sqlite:///translations.db
   UPLOAD_FOLDER=uploads
   MAX_CONTENT_LENGTH=52428800
   ```

   > **Note**: If you don't create a `.env` file, the application will use default values from `config.py`

## Usage

1. **Start the application**:
   ```bash
   python run.py
   ```

2. **Access the admin panel**:
   Open your browser and navigate to:
   ```
   http://localhost:5000/admin
   ```

3. **Upload and translate PDFs**:
   - Click on "Translation Jobs" in the admin menu
   - Click "Create" to start a new translation job
   - Upload a PDF file and select source/target languages
   - The translation will process in the background
   - Monitor progress in real-time from the job details page

## Project Structure

```
LLM-PaperTranslator/
├── app.py                      # Main Flask application
├── run.py                      # Application entry point
├── config.py                   # Configuration settings
├── requirements.txt            # Python dependencies
├── models/                     # Database models
│   └── __init__.py
├── services/                   # Business logic
│   ├── __init__.py
│   ├── pdf_translator.py      # Core PDF translation logic
│   └── translation_service.py # Translation job service
├── templates/                  # HTML templates
│   └── admin/
│       └── upload.html        # Upload form template
├── uploads/                    # Uploaded PDF files
└── instance/                   # SQLite database location
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LIARA_API_KEY` | API key for Liara AI service | Pre-configured demo key |
| `LIARA_BASE_URL` | Base URL for Liara AI API | `https://ai.liara.ir/api/...` |
| `LIARA_MODEL` | LLM model to use | `openai/gpt-4o-mini` |
| `TRANSLATION_CHUNK_SIZE` | Text chunk size for translation | `2000` |
| `SECRET_KEY` | Flask secret key | `dev-secret-key-change-in-production` |
| `DATABASE_URL` | Database connection string | `sqlite:///translations.db` |
| `UPLOAD_FOLDER` | Folder for uploaded files | `uploads` |
| `MAX_CONTENT_LENGTH` | Maximum upload size in bytes | `52428800` (50MB) |

### Customizing Translation

To change the default languages or model parameters, modify the following in `config.py`:

- **Chunk Size**: Adjust `CHUNK_SIZE` to control how text is split (smaller chunks = more API calls but better accuracy)
- **Model**: Change `MODEL` to use different LLM models available from Liara AI
- **Languages**: Set source and target languages when creating a translation job

## API Integration

The application uses the Liara AI API (OpenAI-compatible) for translations. The translation process:

1. Extracts text from PDF using PyPDF2
2. Splits text into manageable chunks
3. Sends each chunk to the LLM API with translation prompt
4. Combines translated chunks into final output
5. Saves translated text to file

## Database Schema

### TranslationJob

| Field | Type | Description |
|-------|------|-------------|
| `id` | Integer | Primary key |
| `filename` | String | Original PDF filename |
| `source_language` | String | Source language code |
| `target_language` | String | Target language code |
| `status` | String | Job status (pending/processing/completed/failed) |
| `created_at` | DateTime | Job creation timestamp |
| `start_time` | DateTime | Processing start time |
| `completed_at` | DateTime | Completion timestamp |
| `output_file` | String | Path to translated output file |
| `chunks_total` | Integer | Total number of text chunks |
| `chunks_completed` | Integer | Number of completed chunks |
| `error_message` | Text | Error message if failed |

### TranslationJobLog

| Field | Type | Description |
|-------|------|-------------|
| `id` | Integer | Primary key |
| `job_id` | Integer | Foreign key to TranslationJob |
| `level` | String | Log level (info/warning/error) |
| `message` | Text | Log message |
| `timestamp` | DateTime | Log timestamp |

## Features in Detail

### Background Processing
Translation jobs run in separate threads, allowing the web interface to remain responsive while processing large documents.

### Progress Tracking
Real-time updates show:
- Current chunk being translated
- Progress percentage
- Estimated time remaining
- Detailed logs in Persian

### Error Handling
Comprehensive error handling with:
- API error messages
- PDF extraction failures
- Timeout handling
- Detailed error logging

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This is an open-source project. No authentication is required to use the application.

## Troubleshooting

### Common Issues

**Problem**: PDF text extraction fails
- **Solution**: Ensure the PDF contains actual text (not scanned images). Use OCR tools for scanned PDFs first.

**Problem**: Translation API timeouts
- **Solution**: Reduce `CHUNK_SIZE` in config to send smaller chunks to the API.

**Problem**: Database errors
- **Solution**: Delete `instance/translations.db` and restart the application to recreate the database.

**Problem**: Upload size limit exceeded
- **Solution**: Increase `MAX_CONTENT_LENGTH` in config.py or compress your PDF.

## Development

To run in development mode:

```bash
python run.py
```

The application runs with debug mode enabled by default, providing detailed error messages and auto-reload on code changes.

## Security Notes

⚠️ **Important**: This is a development/demo configuration. For production use:

- Change the `SECRET_KEY` to a secure random value
- Use environment variables for sensitive configuration
- Implement user authentication
- Use a production-grade database (PostgreSQL, MySQL)
- Add rate limiting for API calls
- Implement file validation and sanitization
- Use HTTPS in production

## Acknowledgments

- Built with [Flask](https://flask.palletsprojects.com/)
- PDF processing using [PyPDF2](https://pypdf2.readthedocs.io/)
- Admin interface powered by [Flask-Admin](https://flask-admin.readthedocs.io/)
- LLM integration via [Liara AI](https://liara.ir/)

## Support

For issues, questions, or suggestions, please open an issue on the GitHub repository.

---

Made with ❤️ for academic research and translation by [ilyanozary](https://github.com/ilyanozary)
