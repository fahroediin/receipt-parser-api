# db_manager.py
import sqlite3
import json
from config import DB_NAME

def create_table():
    """Membuat tabel 'receipts' jika belum ada."""
    conn = None
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS receipts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                receipt_data TEXT NOT NULL
            )
        ''')
        conn.commit()
        print("Tabel 'receipts' berhasil dibuat atau sudah ada.")
    except sqlite3.Error as e:
        print(f"Error saat membuat tabel: {e}")
    finally:
        if conn:
            conn.close()

def insert_receipt(receipt_data: dict):
    """Menyimpan data struk ke database."""
    conn = None
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        receipt_json = json.dumps(receipt_data)
        cursor.execute("INSERT INTO receipts (receipt_data) VALUES (?)", (receipt_json,))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error as e:
        print(f"Error saat menyimpan struk: {e}")
        return None
    finally:
        if conn:
            conn.close()

def get_receipt_by_id(receipt_id: int):
    """Mengambil data struk berdasarkan ID."""
    conn = None
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT receipt_data FROM receipts WHERE id = ?", (receipt_id,))
        row = cursor.fetchone()
        if row:
            return json.loads(row[0])
        return None
    except sqlite3.Error as e:
        print(f"Error saat mengambil struk berdasarkan ID: {e}")
        return None
    finally:
        if conn:
            conn.close()

def delete_old_receipts():
    """Menghapus struk yang lebih tua dari 1 hari dari database."""
    conn = None
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM receipts WHERE timestamp < datetime('now', '-1 day')")
        deleted_count = cursor.rowcount
        conn.commit()
        if deleted_count > 0:
            print(f"Pembersihan otomatis: {deleted_count} struk yang lebih tua dari 1 hari telah dihapus.")
    except sqlite3.Error as e:
        print(f"Error saat menghapus struk lama: {e}")
    finally:
        if conn:
            conn.close()