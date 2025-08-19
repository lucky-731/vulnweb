#!/usr/bin/env python3
"""
Konfigurasi database SQLite untuk Portal Pemerintah Daerah
"""

import sqlite3
import os
from pathlib import Path

# Path untuk database SQLite - gunakan path relatif untuk Windows
current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.getenv('DB_PATH', os.path.join(current_dir, 'portal_pemda.db'))

def get_db_connection():
    """
    Mendapatkan koneksi database SQLite
    """
    try:
        # Buat direktori database jika belum ada
        db_dir = os.path.dirname(DB_PATH)
        Path(db_dir).mkdir(parents=True, exist_ok=True)
        
        connection = sqlite3.connect(DB_PATH)
        connection.row_factory = sqlite3.Row  # Untuk akses kolom seperti dictionary
        return connection
    except Exception as e:
        print(f"❌ Error connecting to SQLite: {e}")
        return None

def test_db_connection():
    """
    Test koneksi database
    """
    try:
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            
            # Test query users
            cursor.execute("SELECT COUNT(*) FROM users")
            user_count = cursor.fetchone()[0]
            print(f"✅ Users table has {user_count} records")
            
            # Test query posts
            cursor.execute("SELECT COUNT(*) FROM posts")
            post_count = cursor.fetchone()[0]
            print(f"✅ Posts table has {post_count} records")
            
            cursor.close()
            connection.close()
            return True
        else:
            print("❌ Failed to connect to database")
            return False
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def init_database():
    """
    Inisialisasi database SQLite dengan schema
    """
    try:
        connection = get_db_connection()
        if not connection:
            return False
            
        cursor = connection.cursor()
        
        # Buat tabel users
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                email TEXT,
                role TEXT DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Buat tabel posts
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT,
                author_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (author_id) REFERENCES users (id)
            )
        ''')
        
        # Buat tabel comments
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                post_id INTEGER,
                user_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (post_id) REFERENCES posts (id),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Buat tabel uploads
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_size INTEGER,
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Insert sample data jika tabel kosong
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            # Insert admin user
            cursor.execute('''
                INSERT INTO users (username, password, email, role) 
                VALUES (?, ?, ?, ?)
            ''', ('admin', 'admin123', 'admin@portal.local', 'admin'))
            
            # Insert regular user
            cursor.execute('''
                INSERT INTO users (username, password, email, role) 
                VALUES (?, ?, ?, ?)
            ''', ('user', 'password123', 'user@portal.local', 'user'))
            
            # Insert sample post
            cursor.execute('''
                INSERT INTO posts (title, content, author_id) 
                VALUES (?, ?, ?)
            ''', ('Selamat Datang di Portal Pemerintah', 'Portal ini menyediakan layanan informasi publik.', 1))
            
            print("✅ Sample data inserted successfully")
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print(f"✅ SQLite database initialized successfully at {DB_PATH}")
        return True
        
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Testing SQLite Database Connection...")
    init_database()
