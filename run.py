#!/usr/bin/env python3
"""Run the Flask admin application"""
from app import app, init_db

if __name__ == '__main__':
    init_db()
    print("\n🚀 Starting PDF Translator Admin Panel...")
    print("📍 Access at: http://localhost:5000/admin")
    print("📝 No authentication required - Open Source Project\n")
    app.run(debug=True, host='0.0.0.0', port=5000)

