"""Configuration settings for PDF Translator"""
import os
from pathlib import Path

# Load environment variables from .env file if exists
_env_file = Path('.env')
if _env_file.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass  # python-dotenv is optional

# API Configuration - Liara AI
API_KEY = os.environ.get('LIARA_API_KEY', 
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJrZXkiOiI2OTA1ZWZmOWI0M2U0ZTFmOTdkNGY5YmIiLCJ0eXBlIjoiYWlfa2V5IiwiaWF0IjoxNzYxOTk2NzkzfQ.MOJIFB2u696CcnP1RH63mofvnTf-XX0n_XCZgGWSRUI")
BASE_URL = os.environ.get('LIARA_BASE_URL', 
    "https://ai.liara.ir/api/6905efdecff1b902db902bda/v1")
MODEL = os.environ.get('LIARA_MODEL', "openai/gpt-4o-mini")
CHUNK_SIZE = int(os.environ.get('TRANSLATION_CHUNK_SIZE', 2000))

# Flask Configuration
SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///translations.db')
UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', 'uploads')
MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 50 * 1024 * 1024))  # 50MB

