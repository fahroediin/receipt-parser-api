# config.py
import os
from dotenv import load_dotenv

# Memuat variabel dari file .env ke environment
load_dotenv()

# Mengambil API Key Gemini dari environment variable
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Mengambil Secret Key untuk API dari environment variable
API_SECRET_KEY = os.getenv("API_SECRET_KEY")

# Nama file database SQLite
DB_NAME = "receipts.db"

# Validasi bahwa key penting sudah diatur
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY tidak ditemukan. Pastikan sudah diatur di file .env")
if not API_SECRET_KEY:
    raise ValueError("API_SECRET_KEY tidak ditemukan. Pastikan sudah diatur di file .env")