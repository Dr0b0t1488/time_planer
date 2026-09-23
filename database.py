import sqlite3
import os
import json

DB_PATH = os.path.join(os.path.dirname(__file__), "planner.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)''')
    # Добавляем таблицу для заметок к урокам
    c.execute('''CREATE TABLE IF NOT EXISTS notes (date TEXT, subject TEXT, note_text TEXT, PRIMARY KEY(date, subject))''')
    conn.commit()
    conn.close()

def save_headers(headers_dict):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT OR REPLACE INTO settings (key, value) VALUES ('mesh_headers', ?)''', (json.dumps(headers_dict),))
    conn.commit()
    conn.close()

def get_headers():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''SELECT value FROM settings WHERE key='mesh_headers' ''')
    row = c.fetchone()
    conn.close()
    if row:
        return json.loads(row[0])
    return None

def save_note(date, subject, text):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT OR REPLACE INTO notes (date, subject, note_text) VALUES (?, ?, ?)''', (date, subject, text))
    conn.commit()
    conn.close()

def get_note(date, subject):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''SELECT note_text FROM notes WHERE date=? AND subject=?''', (date, subject))
    row = c.fetchone()
    conn.close()
    return row[0] if row else ""
