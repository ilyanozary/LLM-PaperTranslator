#!/usr/bin/env python3
import os
import json
import subprocess
from pathlib import Path
from config import API_KEY, BASE_URL, MODEL, CHUNK_SIZE

def extract_text(pdf_path: str) -> str:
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

def translate_chunk(chunk: str, source_lang="en", target_lang="fa") -> str:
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
        response = json.loads(result.stdout)
        return response["choices"][0]["message"]["content"].strip()
    except Exception as e:
        raise RuntimeError(f"Translation error: {e}")

def split_text(text: str, chunk_size=CHUNK_SIZE):
    return [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]

def main():
    print("\n📘 PDF Translator - Liara AI\n")

    pdfs = [f for f in os.listdir('.') if f.lower().endswith('.pdf')]
    if not pdfs:
        print("No PDF files found in current directory.")
        return

    for i, f in enumerate(pdfs, start=1):
        print(f"{i}. {f}")

    try:
        idx = int(input("\nSelect file number: ")) - 1
        pdf_path = pdfs[idx]
    except (ValueError, IndexError):
        print("Invalid selection.")
        return

    print("\n1. English → Persian\n2. Persian → English")
    lang_opt = input("Choose: ").strip()

    if lang_opt == "2":
        src, tgt = "fa", "en"
    else:
        src, tgt = "en", "fa"

    print(f"\nExtracting text from {pdf_path} ...")
    text = extract_text(pdf_path)
    if not text:
        print("No text extracted from the PDF.")
        return

    chunks = split_text(text)
    print(f"Document split into {len(chunks)} chunks.\n")

    translated_text = ""
    for i, chunk in enumerate(chunks, start=1):
        print(f"Translating chunk {i}/{len(chunks)} ...")
        try:
            translated_text += translate_chunk(chunk, src, tgt) + "\n\n"
        except Exception as e:
            print(f"⚠️ Error in chunk {i}: {e}")
            continue

    out_name = f"translated_{Path(pdf_path).stem}.txt"
    with open(out_name, "w", encoding="utf-8") as f:
        f.write(translated_text.strip())

    print(f"\n✅ Translation complete.\nOutput file: {out_name}")

if __name__ == "__main__":
    main()
