#!/usr/bin/env python3
"""PDF Translation Service - Core translation logic"""
import os
import json
import subprocess
import logging
from pathlib import Path
from config import API_KEY, BASE_URL, MODEL, CHUNK_SIZE

logger = logging.getLogger(__name__)


def extract_text(pdf_path: str) -> str:
    """Extract text from PDF file"""
    try:
        import PyPDF2
        text = ""
        with open(pdf_path, "rb") as f:
            pdf = PyPDF2.PdfReader(f)
            for page in pdf.pages:
                text += page.extract_text() or ""
        return text.strip()
    except Exception as e:
        raise RuntimeError(f"Error reading PDF: {e}")


def translate_chunk(chunk: str, source_lang: str = "en", target_lang: str = "fa") -> str:
    """Translate a text chunk using Liara AI API"""
    prompt = f"Translate this academic text from {source_lang} to {target_lang}:\n\n{chunk}"

    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "max_tokens": 4000
    }

    cmd = [
        "curl", "-s", "-X", "POST",
        f"{BASE_URL}/chat/completions",
        "-H", f"Authorization: Bearer {API_KEY}",
        "-H", "Content-Type: application/json",
        "-d", json.dumps(payload)
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode != 0:
            raise RuntimeError(f"curl command failed: {result.stderr}")
        
        response_data = json.loads(result.stdout)
        
        # Check for API errors
        if "error" in response_data:
            error_msg = response_data["error"].get("message", "Unknown API error")
            raise RuntimeError(f"API error: {error_msg}")
        
        # Check for choices in response
        if "choices" not in response_data or not response_data["choices"]:
            logger.error(f"Unexpected API response: {result.stdout[:500]}")
            raise RuntimeError("No choices in API response")
        
        if "message" not in response_data["choices"][0] or "content" not in response_data["choices"][0]["message"]:
            logger.error(f"Unexpected API response structure: {result.stdout[:500]}")
            raise RuntimeError("Invalid response structure from API")
        
        return response_data["choices"][0]["message"]["content"].strip()
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse API response: {result.stdout[:500]}")
        raise RuntimeError(f"Invalid JSON response: {e}")
    except Exception as e:
        raise RuntimeError(f"Translation error: {e}")


def split_text(text: str, chunk_size: int = CHUNK_SIZE) -> list:
    """Split text into chunks of specified size"""
    return [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]


def translate_pdf(pdf_path: str, source_lang: str = "en", target_lang: str = "fa", 
                  output_path: str = None, progress_callback=None) -> str:
    """
    Translate a PDF file from source_lang to target_lang
    
    Args:
        pdf_path: Path to the PDF file
        source_lang: Source language code (default: 'en')
        target_lang: Target language code (default: 'fa')
        output_path: Optional output file path. If None, auto-generated
        progress_callback: Optional callback function(chunk_num, total_chunks, chunk_text)
    
    Returns:
        Path to the translated text file
    """
    # Extract text from PDF
    logger.info(f"Extracting text from {pdf_path}...")
    text = extract_text(pdf_path)
    if not text:
        raise RuntimeError("No text extracted from PDF")
    
    # Split into chunks
    chunks = split_text(text)
    logger.info(f"Document split into {len(chunks)} chunks")
    
    # Translate chunks
    translated_text = ""
    for i, chunk in enumerate(chunks, start=1):
        logger.info(f"Translating chunk {i}/{len(chunks)}...")
        
        if progress_callback:
            progress_callback(i, len(chunks), chunk)
        
        translated_chunk = translate_chunk(chunk, source_lang, target_lang)
        translated_text += translated_chunk + "\n\n"
    
    # Save output
    if output_path is None:
        output_path = f"translated_{Path(pdf_path).stem}.txt"
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(translated_text.strip())
    
    logger.info(f"Translation complete. Output saved to: {output_path}")
    return output_path

