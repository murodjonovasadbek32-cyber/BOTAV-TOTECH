import sqlite3
import time

DB_NAME = "avtotech.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    phone TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    username TEXT,
                    photo_status TEXT DEFAULT 'none',
                    rating_status TEXT DEFAULT 'none',
                    waiting_for TEXT,
                    joined_at REAL
                )''')
    # Updated Schema with Language
    try:
        c.execute("ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'uz'")
    except:
        pass # Column might exist

    # History table
    c.execute('''CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    phone TEXT,
                    photo_status TEXT,
                    rating_status TEXT,
                    archived_at REAL
                )''')
    conn.commit()
    conn.close()

def set_user_language(user_id, lang):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET language=? WHERE user_id=?", (lang, user_id))
    conn.commit()
    conn.close()

def clear_all_data():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM users")
    c.execute("DELETE FROM history")
    conn.commit()
    conn.close()

def archive_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get current data
    c.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    user = c.fetchone()
    
    if user:
        # Move to history
        c.execute("INSERT INTO history (user_id, phone, photo_status, rating_status, archived_at) VALUES (?, ?, ?, ?, ?)",
                  (user[0], user[1], user[5], user[6], time.time()))
        
        # Reset current status
        c.execute("UPDATE users SET photo_status='none', rating_status='none', waiting_for='none' WHERE user_id=?", (user_id,))
        conn.commit()
        
    conn.close()

def add_user(user_id, phone, first_name, last_name, username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("INSERT OR IGNORE INTO users (user_id, phone, first_name, last_name, username, joined_at, language) VALUES (?, ?, ?, ?, ?, ?, ?)",
                  (user_id, phone, first_name, last_name, username, time.time(), 'uz'))
        # Update if exists (re-registration or updating info)
        c.execute("UPDATE users SET phone=?, first_name=?, last_name=?, username=? WHERE user_id=?",
                  (phone, first_name, last_name, username, user_id))
        conn.commit()
    except Exception as e:
        print(f"DB Error: {e}")
    finally:
        conn.close()

def get_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def update_user_status(user_id, key, value):
    # key: 'photo_status', 'rating_status', 'waiting_for'
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    query = f"UPDATE users SET {key}=? WHERE user_id=?"
    c.execute(query, (value, user_id))
    conn.commit()
    conn.close()

def get_all_users():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT user_id FROM users")
    users = [row[0] for row in c.fetchall()]
    conn.close()
    return users

def get_user_count():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    count = c.fetchone()[0]
    conn.close()
    return count
