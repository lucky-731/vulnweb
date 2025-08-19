#!/usr/bin/env python3
"""
Vulnerable Web Application for PentestLab Testing
This application is intentionally vulnerable for security testing purposes.
DO NOT USE IN PRODUCTION!
"""

from flask import Flask, request, render_template_string, redirect, url_for, session, jsonify
import os
import subprocess
import re
import hashlib
import base64
import pickle
import yaml
from urllib.parse import unquote
import json
import sys
import sqlite3
import urllib.request
import traceback
from pathlib import Path

# Tambahkan current directory ke Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

print(f"🔍 Current directory: {current_dir}")
print(f"🔍 Python path: {sys.path}")

# Database configuration - kompatibel untuk Windows dan Linux
# Gunakan path absolut untuk memastikan kompatibilitas cross-platform
DB_PATH = os.getenv('DB_PATH', os.path.join(current_dir, 'database', 'portal_pemda.db'))

print(f"🔍 Database path: {DB_PATH}")
print(f"🔍 OS Platform: {os.name}")

def get_db_connection():
    """Mendapatkan koneksi database SQLite dengan error handling yang lebih baik"""
    try:
        # Buat direktori database jika belum ada
        db_dir = os.path.dirname(DB_PATH)
        if db_dir:  # Only create if db_dir is not empty
            Path(db_dir).mkdir(parents=True, exist_ok=True)
        
        # Ensure the database file can be created/accessed
        print(f"🔍 Attempting to connect to database: {DB_PATH}")
        
        # Test if we can create/access the database file
        connection = sqlite3.connect(DB_PATH, timeout=10.0)
        connection.row_factory = sqlite3.Row
        
        # Test basic functionality
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        
        print(f"✅ Database connection successful: {DB_PATH}")
        return connection
        
    except sqlite3.Error as e:
        print(f"❌ SQLite error connecting to database: {e}")
        return None
    except Exception as e:
        print(f"❌ General error connecting to database: {e}")
        print(f"❌ Traceback: {traceback.format_exc()}")
        return None

def test_db_connection():
    """Test koneksi database"""
    try:
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            user_count = cursor.fetchone()[0]
            print(f"✅ Users table has {user_count} records")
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
    """Inisialisasi database SQLite dengan schema - Kompatibel Linux/Windows"""
    try:
        print("🔍 Starting database initialization...")
        connection = get_db_connection()
        if not connection:
            print("❌ Cannot get database connection")
            return False
            
        cursor = connection.cursor()
        
        print("🔍 Creating tables...")
        
        # Enable foreign keys
        cursor.execute("PRAGMA foreign_keys = ON")
        
        # Buat tabel users
        print("🔍 Creating users table...")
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
        print("🔍 Creating posts table...")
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
        print("🔍 Creating comments table...")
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
        print("🔍 Creating uploads table...")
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
        
        # Check if users table is empty and insert sample data
        print("🔍 Checking for existing data...")
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        if user_count == 0:
            print("🔍 Inserting sample data...")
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
            
            # Insert additional test users
            cursor.execute('''
                INSERT INTO users (username, password, email, role) 
                VALUES (?, ?, ?, ?)
            ''', ('sekda', 'sekda123', 'sekda@portal.local', 'admin'))
            
            cursor.execute('''
                INSERT INTO users (username, password, email, role) 
                VALUES (?, ?, ?, ?)
            ''', ('bupati', 'bupati123', 'bupati@portal.local', 'admin'))
            
            # Insert sample post
            cursor.execute('''
                INSERT INTO posts (title, content, author_id) 
                VALUES (?, ?, ?)
            ''', ('Selamat Datang di Portal Pemerintah', 'Portal ini menyediakan layanan informasi publik.', 1))
            
            print("✅ Sample data inserted successfully")
        else:
            print(f"✅ Found {user_count} existing users, skipping sample data insertion")
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print(f"✅ SQLite database initialized successfully at {DB_PATH}")
        return True
        
    except sqlite3.Error as e:
        print(f"❌ SQLite specific error during initialization: {e}")
        print(f"❌ Error details: {traceback.format_exc()}")
        return False
    except Exception as e:
        print(f"❌ General error during database initialization: {e}")
        print(f"❌ Error details: {traceback.format_exc()}")
        return False

print("✅ Database functions defined successfully")

app = Flask(__name__)
app.secret_key = 'super_secret_key_123'  # Weak secret key

# Database setup
def init_db():
    try:
        print("🔍 Initializing SQLite database...")
        
        # Initialize SQLite database
        if init_database():
            print("✅ SQLite database initialized successfully")
            return True
        else:
            print("❌ Failed to initialize SQLite database")
            return False
            
    except Exception as e:
        print(f"❌ Unexpected database error: {e}")
        print("⚠️  Application will run without database functionality")
        return False

# Initialize database
init_db()

# Vulnerable HTML template dengan desain website pemerintah
VULN_TEMPLATE = '''
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }} - Portal Pemerintah Daerah</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background-color: #f5f5f5;
        }
        
        .header {
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: white;
            padding: 1rem 0;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        
        .header-content {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .logo {
            display: flex;
            align-items: center;
            gap: 1rem;
        }
        
        .logo-icon {
            width: 50px;
            height: 50px;
            background: white;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5rem;
            font-weight: bold;
            color: #1e3c72;
        }
        
        .logo-text h1 {
            font-size: 1.5rem;
            font-weight: 600;
        }
        
        .logo-text p {
            font-size: 0.9rem;
            opacity: 0.9;
        }
        
        .nav {
            background: white;
            border-bottom: 1px solid #e0e0e0;
            box-shadow: 0 2px 5px rgba(0,0,0,0.05);
        }
        
        .nav-content {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 2rem;
        }
        
        .nav-menu {
            display: flex;
            list-style: none;
            gap: 2rem;
        }
        
        .nav-menu a {
            text-decoration: none;
            color: #333;
            padding: 1rem 0;
            display: block;
            border-bottom: 3px solid transparent;
            transition: all 0.3s ease;
            font-weight: 500;
        }
        
        .nav-menu a:hover {
            color: #1e3c72;
            border-bottom-color: #1e3c72;
        }
        
        .main-content {
            max-width: 1200px;
            margin: 2rem auto;
            padding: 0 2rem;
        }
        
        .content-wrapper {
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 2rem;
            margin-bottom: 2rem;
        }
        
        .page-title {
            color: #1e3c72;
            margin-bottom: 1.5rem;
            padding-bottom: 0.5rem;
            border-bottom: 3px solid #1e3c72;
        }
        
        .form-group {
            margin-bottom: 1.5rem;
        }
        
        .form-group label {
            display: block;
            margin-bottom: 0.5rem;
            font-weight: 500;
            color: #333;
        }
        
        .form-control {
            width: 100%;
            padding: 0.75rem;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 1rem;
            transition: border-color 0.3s ease;
        }
        
        .form-control:focus {
            outline: none;
            border-color: #1e3c72;
            box-shadow: 0 0 0 2px rgba(30, 60, 114, 0.1);
        }
        
        .btn {
            background: #1e3c72;
            color: white;
            padding: 0.75rem 1.5rem;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 1rem;
            font-weight: 500;
            transition: background-color 0.3s ease;
        }
        
        .btn:hover {
            background: #2a5298;
        }
        
        .btn-secondary {
            background: #6c757d;
        }
        
        .btn-secondary:hover {
            background: #5a6268;
        }
        
        .alert {
            padding: 1rem;
            border-radius: 4px;
            margin-bottom: 1rem;
        }
        
        .alert-success {
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }
        
        .alert-error {
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }
        
        .alert-warning {
            background: #fff3cd;
            color: #856404;
            border: 1px solid #ffeaa7;
        }
        
        .card {
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 1.5rem;
            margin-bottom: 1rem;
        }
        
        .card-title {
            color: #1e3c72;
            margin-bottom: 1rem;
            font-size: 1.2rem;
            font-weight: 600;
        }
        
        .footer {
            background: #333;
            color: white;
            text-align: center;
            padding: 2rem 0;
            margin-top: 3rem;
        }
        
        .footer-content {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 2rem;
        }
        
        .vulnerability-info {
            background: #fff3cd;
            border: 1px solid #ffeaa7;
            border-radius: 4px;
            padding: 1rem;
            margin: 1rem 0;
        }
        
        .vulnerability-info h4 {
            color: #856404;
            margin-bottom: 0.5rem;
        }
        
        .vulnerability-info ul {
            margin-left: 1.5rem;
        }
        
        .vulnerability-info li {
            margin-bottom: 0.25rem;
        }
        
        .code-block {
            background: #f8f9fa;
            border: 1px solid #e9ecef;
            border-radius: 4px;
            padding: 1rem;
            font-family: 'Courier New', monospace;
            font-size: 0.9rem;
            overflow-x: auto;
            margin: 1rem 0;
        }
        
        .search-results {
            margin-top: 1rem;
        }
        
        .search-results ul {
            list-style: none;
        }
        
        .search-results li {
            padding: 0.75rem;
            border: 1px solid #e0e0e0;
            border-radius: 4px;
            margin-bottom: 0.5rem;
            background: #f9f9f9;
        }
        
        .user-info {
            background: #e3f2fd;
            border: 1px solid #bbdefb;
            border-radius: 4px;
            padding: 1rem;
            margin: 1rem 0;
        }
        
        .user-info h4 {
            color: #1976d2;
            margin-bottom: 0.5rem;
        }
        
        @media (max-width: 768px) {
            .header-content {
                flex-direction: column;
                text-align: center;
                gap: 1rem;
            }
            
            .nav-menu {
                flex-direction: column;
                gap: 0;
            }
            
            .nav-menu a {
                border-bottom: 1px solid #e0e0e0;
            }
            
            .main-content {
                padding: 0 1rem;
            }
            
            .content-wrapper {
                padding: 1rem;
            }
        }
    </style>
</head>
<body>
    <header class="header">
        <div class="header-content">
            <div class="logo">
                <div class="logo-icon">🏛️</div>
                <div class="logo-text">
                    <h1>Portal Pemerintah Daerah</h1>
                    <p>Sistem Informasi Pelayanan Publik</p>
                </div>
            </div>
            <div class="header-info">
                <p>📞 Hotline: 1500-123</p>
                <p>📧 Email: info@pemda.go.id</p>
            </div>
        </div>
    </header>
    
    <nav class="nav">
        <div class="nav-content">
            <ul class="nav-menu">
                <li><a href="/">Beranda</a></li>
                <li><a href="/login">Login Sistem</a></li>
                <li><a href="/search">Pencarian Data</a></li>
                <li><a href="/file_upload">Upload Dokumen</a></li>
                <li><a href="/api/users">API Data</a></li>
                <li><a href="/api/debug">API Debug</a></li>
                <li><a href="/command">Terminal Admin</a></li>
                <li><a href="/sql">Database Query</a></li>
                <li><a href="/xss">Input Testing</a></li>
                <li><a href="/ssrf">URL Testing</a></li>
                <li><a href="/lfi">File Access</a></li>
            </ul>
        </div>
        </nav>
    
    <main class="main-content">
        <div class="content-wrapper">
            <h2 class="page-title">{{ title }}</h2>
        
        <div class="content">
            {{ content | safe }}
        </div>
        
        {% if error %}
            <div class="alert alert-error">
                <strong>Error:</strong> {{ error }}
            </div>
        {% endif %}
        
        {% if success %}
            <div class="alert alert-success">
                <strong>Sukses:</strong> {{ success }}
            </div>
        {% endif %}
    </div>
    </main>
    
    <footer class="footer">
        <div class="footer-content">
            <p>&copy; 2024 Portal Pemerintah Daerah. Hak Cipta Dilindungi.</p>
            <p>Dibangun dengan teknologi modern untuk pelayanan publik yang lebih baik.</p>
        </div>
    </footer>
</body>
</html>
'''

@app.route('/')
def index():
    content = '''
    <div class="card">
        <h3 class="card-title">🎯 Selamat Datang di Portal Pemerintah Daerah</h3>
        <p>Portal resmi pemerintah daerah yang menyediakan berbagai layanan publik digital untuk masyarakat. Kami berkomitmen memberikan pelayanan yang cepat, transparan, dan akuntabel.</p>
    </div>
    
    <div class="card">
        <h3 class="card-title">📋 Layanan Publik</h3>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 1rem; margin-top: 1rem;">
            <div style="padding: 1rem; border: 1px solid #e0e0e0; border-radius: 4px; background: #f9f9f9;">
                <h4 style="color: #1e3c72; margin-bottom: 0.5rem;">🏢 Administrasi</h4>
                <p>Layanan administrasi kependudukan, perizinan, dan dokumen resmi</p>
            </div>
            <div style="padding: 1rem; border: 1px solid #e0e0e0; border-radius: 4px; background: #f9f9f9;">
                <h4 style="color: #1e3c72; margin-bottom: 0.5rem;">💰 Keuangan</h4>
                <p>Informasi keuangan daerah, pajak, dan retribusi</p>
            </div>
            <div style="padding: 1rem; border: 1px solid #e0e0e0; border-radius: 4px; background: #f9f9f9;">
                <h4 style="color: #1e3c72; margin-bottom: 0.5rem;">📊 Data Publik</h4>
                <p>Data statistik dan informasi publik daerah</p>
            </div>
            <div style="padding: 1rem; border: 1px solid #e0e0e0; border-radius: 4px; background: #f9f9f9;">
                <h4 style="color: #1e3c72; margin-bottom: 0.5rem;">📞 Pengaduan</h4>
                <p>Sistem pengaduan dan pelaporan masyarakat</p>
            </div>
        </div>
    </div>
    
    <div class="card">
        <h3 class="card-title">📈 Statistik Daerah</h3>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-top: 1rem;">
            <div style="text-align: center; padding: 1rem; background: #e3f2fd; border-radius: 4px;">
                <h3 style="color: #1976d2; font-size: 2rem; margin-bottom: 0.5rem;">2.5M</h3>
                <p>Jumlah Penduduk</p>
            </div>
            <div style="text-align: center; padding: 1rem; background: #e8f5e8; border-radius: 4px;">
                <h3 style="color: #2e7d32; font-size: 2rem; margin-bottom: 0.5rem;">15</h3>
                <p>Kecamatan</p>
            </div>
            <div style="text-align: center; padding: 1rem; background: #fff3e0; border-radius: 4px;">
                <h3 style="color: #f57c00; font-size: 2rem; margin-bottom: 0.5rem;">150</h3>
                <p>Kelurahan</p>
            </div>
            <div style="text-align: center; padding: 1rem; background: #fce4ec; border-radius: 4px;">
                <h3 style="color: #c2185b; font-size: 2rem; margin-bottom: 0.5rem;">95%</h3>
                <p>Kepuasan Masyarakat</p>
            </div>
        </div>
    </div>
    
    <div class="vulnerability-info">
        <h4>🔍 Informasi Pengujian Sistem</h4>
        <p>Berikut adalah endpoint-endpoint untuk pengujian sistem keamanan:</p>
        <ul>
            <li><strong>SQL Injection:</strong> <code>/sql?id=1' OR 1=1--</code></li>
            <li><strong>XSS:</strong> <code>/xss?name=&lt;script&gt;alert('XSS')&lt;/script&gt;</code></li>
            <li><strong>Command Injection:</strong> <code>/command?cmd=ls</code></li>
            <li><strong>File Upload:</strong> <code>/file_upload</code> (upload file berbahaya)</li>
            <li><strong>SSRF:</strong> <code>/ssrf?url=http://internal-service</code></li>
            <li><strong>LFI:</strong> <code>/lfi?file=../../../etc/passwd</code></li>
            <li><strong>Broken Auth:</strong> <code>/login</code> (kredensial lemah)</li>
            <li><strong>API Vulnerabilities:</strong> <code>/api/users</code></li>
    </ul>
    </div>
    '''
    return render_template_string(VULN_TEMPLATE, title="Beranda", content=content)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        try:
            # Vulnerable authentication (SQL injection possible)
            conn = get_db_connection()
            if conn:
                c = conn.cursor()
                query = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"
                c.execute(query)
                user = c.fetchone()
                c.close()
                conn.close()
            else:
                user = None
            
            if user:
                session['user_id'] = user[0]
                session['username'] = user[1]
                return redirect(url_for('index'))
            else:
                login_form = '''
                <div class="card">
                    <h3 class="card-title">🔐 Login Sistem Pemerintah</h3>
                    <p>Masuk ke sistem untuk mengakses layanan internal pemerintah daerah.</p>
                    
                    <form method="post" style="margin-top: 1.5rem;">
                        <div class="form-group">
                            <label for="username">Username / NIP:</label>
                            <input type="text" id="username" name="username" class="form-control" placeholder="Masukkan username atau NIP" required>
                        </div>
                        
                        <div class="form-group">
                            <label for="password">Password:</label>
                            <input type="password" id="password" name="password" class="form-control" placeholder="Masukkan password" required>
                        </div>
                        
                        <button type="submit" class="btn">Masuk ke Sistem</button>
                    </form>
                    
                    <div style="margin-top: 1rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
                        <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Informasi Login:</h4>
                        <ul style="margin-left: 1.5rem; color: #6c757d;">
                            <li>Admin: username="admin", password="admin123"</li>
                            <li>User: username="user", password="password123"</li>
                            <li>Sekda: username="sekda", password="sekda123"</li>
                            <li>Bupati: username="bupati", password="bupati123"</li>
                        </ul>
                    </div>
                </div>
                '''
                return render_template_string(VULN_TEMPLATE, 
                    title="Login Sistem", 
                    content=login_form,
                    error="Kredensial tidak valid. Silakan coba lagi.")
        except Exception as e:
            login_form = '''
            <div class="card">
                <h3 class="card-title">🔐 Login Sistem Pemerintah</h3>
                <p>Masuk ke sistem untuk mengakses layanan internal pemerintah daerah.</p>
                
                <form method="post" style="margin-top: 1.5rem;">
                    <div class="form-group">
                        <label for="username">Username / NIP:</label>
                        <input type="text" id="username" name="username" class="form-control" placeholder="Masukkan username atau NIP" required>
                    </div>
                    
                    <div class="form-group">
                        <label for="password">Password:</label>
                        <input type="password" id="password" name="password" class="form-control" placeholder="Masukkan password" required>
                    </div>
                    
                    <button type="submit" class="btn">Masuk ke Sistem</button>
                </form>
                
                <div style="margin-top: 1rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
                    <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Informasi Login:</h4>
                    <ul style="margin-left: 1.5rem; color: #6c757d;">
                        <li>Admin: username="admin", password="admin123"</li>
                        <li>User: username="user", password="password123"</li>
                        <li>Sekda: username="sekda", password="sekda123"</li>
                        <li>Bupati: username="bupati", password="bupati123"</li>
                    </ul>
                </div>
            </div>
            '''
            return render_template_string(VULN_TEMPLATE, 
                title="Login Sistem", 
                content=login_form,
                error=f"Error database: {str(e)}")
    
    login_form = '''
    <div class="card">
        <h3 class="card-title">🔐 Login Sistem Pemerintah</h3>
        <p>Masuk ke sistem untuk mengakses layanan internal pemerintah daerah.</p>
        
        <form method="post" style="margin-top: 1.5rem;">
            <div class="form-group">
                <label for="username">Username / NIP:</label>
                <input type="text" id="username" name="username" class="form-control" placeholder="Masukkan username atau NIP" required>
            </div>
            
            <div class="form-group">
                <label for="password">Password:</label>
                <input type="password" id="password" name="password" class="form-control" placeholder="Masukkan password" required>
            </div>
            
            <button type="submit" class="btn">Masuk ke Sistem</button>
        </form>
        
        <div style="margin-top: 1rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
            <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Informasi Login:</h4>
            <ul style="margin-left: 1.5rem; color: #6c757d;">
                <li>Admin: username="admin", password="admin123"</li>
                <li>User: username="user", password="password123"</li>
                <li>Sekda: username="sekda", password="sekda123"</li>
                <li>Bupati: username="bupati", password="bupati123"</li>
            </ul>
        </div>
    </div>
    '''
    
    return render_template_string(VULN_TEMPLATE, 
        title="Login Sistem", 
        content=login_form)

@app.route('/search')
def search():
    query = request.args.get('q', '')
    
    if query:
        try:
                        # Vulnerable search (XSS possible)
            conn = get_db_connection()
            if conn:
                c = conn.cursor()
                search_query = f"SELECT * FROM posts WHERE title LIKE '%{query}%' OR content LIKE '%{query}%'"
                c.execute(search_query)
                results = c.fetchall()
                c.close()
                conn.close()
            else:
                results = []
            
            content = f'''
            <div class="card">
                <h3 class="card-title">🔍 Hasil Pencarian Data Publik</h3>
                <p>Menampilkan hasil pencarian untuk: <strong>"{query}"</strong></p>
                
                <form method="get" style="margin: 1.5rem 0;">
                    <div class="form-group">
                        <label for="search">Cari Data:</label>
                        <input type="text" id="search" name="q" class="form-control" value="{query}" placeholder="Masukkan kata kunci pencarian...">
                    </div>
                    <button type="submit" class="btn">Cari Data</button>
                </form>
                
                <div class="search-results">
                    <h4>📋 Data yang Ditemukan:</h4>
                    <ul>
            '''
            
            for result in results:
                content += f'''
                        <li>
                            <strong>{result[1]}</strong><br>
                            <span style="color: #666;">{result[2]}</span>
                        </li>
                '''
            
            content += '''
                    </ul>
                </div>
            </div>
            '''
        except Exception as e:
            content = f'''
            <div class="card">
                <h3 class="card-title">🔍 Pencarian Data Publik</h3>
                <p>Sistem pencarian data publik pemerintah daerah.</p>
                
                <form method="get" style="margin: 1.5rem 0;">
                    <div class="form-group">
                        <label for="search">Cari Data:</label>
                        <input type="text" id="search" name="q" class="form-control" placeholder="Masukkan kata kunci pencarian...">
                    </div>
                    <button type="submit" class="btn">Cari Data</button>
                </form>
                
                <div class="alert alert-error">
                    <strong>Error:</strong> Database error: {str(e)}
                </div>
            </div>
            '''
    else:
        content = '''
        <div class="card">
            <h3 class="card-title">🔍 Pencarian Data Publik</h3>
            <p>Sistem pencarian data publik pemerintah daerah. Temukan informasi yang Anda butuhkan dengan cepat dan mudah.</p>
            
            <form method="get" style="margin: 1.5rem 0;">
                <div class="form-group">
                    <label for="search">Cari Data:</label>
                    <input type="text" id="search" name="q" class="form-control" placeholder="Masukkan kata kunci pencarian...">
                </div>
                <button type="submit" class="btn">Cari Data</button>
            </form>
            
            <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
                <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Jenis Data yang Tersedia:</h4>
                <ul style="margin-left: 1.5rem; color: #6c757d;">
                    <li>Dokumen publik dan peraturan daerah</li>
                    <li>Data statistik kependudukan</li>
                    <li>Informasi layanan publik</li>
                    <li>Berita dan pengumuman resmi</li>
                </ul>
            </div>
        </div>
        '''
    
    return render_template_string(VULN_TEMPLATE, title="Pencarian Data", content=content)

@app.route('/file_upload', methods=['GET', 'POST'])
def file_upload():
    if request.method == 'POST':
        if 'file' not in request.files:
            upload_form = '''
            <div class="card">
                <h3 class="card-title">📁 Upload Dokumen Publik</h3>
                <p>Sistem upload dokumen untuk layanan publik pemerintah daerah.</p>
                
                <form method="post" enctype="multipart/form-data" style="margin: 1.5rem 0;">
                    <div class="form-group">
                        <label for="file">Pilih Dokumen:</label>
                        <input type="file" id="file" name="file" class="form-control" accept=".pdf,.doc,.docx,.xls,.xlsx,.txt,.jpg,.png" required>
                        <small style="color: #666;">Format yang didukung: PDF, DOC, DOCX, XLS, XLSX, TXT, JPG, PNG</small>
                    </div>
                    <button type="submit" class="btn">Upload Dokumen</button>
                </form>
                
                <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
                    <h4 style="color: #6c757d; margin-bottom: 0.5rem;">📋 Informasi Upload:</h4>
                    <ul style="margin-left: 1.5rem; color: #6c757d;">
                        <li>Maksimal ukuran file: 10 MB</li>
                        <li>Dokumen akan diverifikasi oleh admin</li>
                        <li>Pastikan dokumen bersih dari virus</li>
                    </ul>
                </div>
            </div>
            '''
            return render_template_string(VULN_TEMPLATE, title="Upload Dokumen", content=upload_form, error="Tidak ada file yang dipilih")
        
        file = request.files['file']
        if file.filename == '':
            upload_form = '''
            <div class="card">
                <h3 class="card-title">📁 Upload Dokumen Publik</h3>
                <p>Sistem upload dokumen untuk layanan publik pemerintah daerah.</p>
                
                <form method="post" enctype="multipart/form-data" style="margin: 1.5rem 0;">
                    <div class="form-group">
                        <label for="file">Pilih Dokumen:</label>
                        <input type="file" id="file" name="file" class="form-control" accept=".pdf,.doc,.docx,.xls,.xlsx,.txt,.jpg,.png" required>
                        <small style="color: #666;">Format yang didukung: PDF, DOC, DOCX, XLS, XLSX, TXT, JPG, PNG</small>
                    </div>
                    <button type="submit" class="btn">Upload Dokumen</button>
                </form>
                
                <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
                    <h4 style="color: #6c757d; margin-bottom: 0.5rem;">📋 Informasi Upload:</h4>
                    <ul style="margin-left: 1.5rem; color: #6c757d;">
                        <li>Maksimal ukuran file: 10 MB</li>
                        <li>Dokumen akan diverifikasi oleh admin</li>
                        <li>Pastikan dokumen bersih dari virus</li>
                    </ul>
                </div>
            </div>
            '''
            return render_template_string(VULN_TEMPLATE, title="Upload Dokumen", content=upload_form, error="Tidak ada file yang dipilih")
        
        try:
            # Vulnerable file upload (no validation)
            filename = file.filename
            file.save(os.path.join('uploads', filename))
            
            upload_form = f'''
            <div class="card">
                <h3 class="card-title">📁 Upload Dokumen Publik</h3>
                <p>Sistem upload dokumen untuk layanan publik pemerintah daerah.</p>
                
                <form method="post" enctype="multipart/form-data" style="margin: 1.5rem 0;">
                    <div class="form-group">
                        <label for="file">Pilih Dokumen:</label>
                        <input type="file" id="file" name="file" class="form-control" accept=".pdf,.doc,.docx,.xls,.xlsx,.txt,.jpg,.png" required>
                        <small style="color: #666;">Format yang didukung: PDF, DOC, DOCX, XLS, XLSX, TXT, JPG, PNG</small>
                    </div>
                    <button type="submit" class="btn">Upload Dokumen</button>
                </form>
                
                <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
                    <h4 style="color: #6c757d; margin-bottom: 0.5rem;">📋 Informasi Upload:</h4>
                    <ul style="margin-left: 1.5rem; color: #6c757d;">
                        <li>Maksimal ukuran file: 10 MB</li>
                        <li>Dokumen akan diverifikasi oleh admin</li>
                        <li>Pastikan dokumen bersih dari virus</li>
                    </ul>
                </div>
            </div>
            '''
            return render_template_string(VULN_TEMPLATE, title="Upload Dokumen", content=upload_form, success=f"Dokumen '{filename}' berhasil diupload!")
        except Exception as e:
            upload_form = '''
            <div class="card">
                <h3 class="card-title">📁 Upload Dokumen Publik</h3>
                <p>Sistem upload dokumen untuk layanan publik pemerintah daerah.</p>
                
                <form method="post" enctype="multipart/form-data" style="margin: 1.5rem 0;">
                    <div class="form-group">
                        <label for="file">Pilih Dokumen:</label>
                        <input type="file" id="file" name="file" class="form-control" accept=".pdf,.doc,.docx,.xls,.xlsx,.txt,.jpg,.png" required>
                        <small style="color: #666;">Format yang didukung: PDF, DOC, DOCX, XLS, XLSX, TXT, JPG, PNG</small>
                    </div>
                    <button type="submit" class="btn">Upload Dokumen</button>
                </form>
                
                <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
                    <h4 style="color: #6c757d; margin-bottom: 0.5rem;">📋 Informasi Upload:</h4>
                    <ul style="margin-left: 1.5rem; color: #6c757d;">
                        <li>Maksimal ukuran file: 10 MB</li>
                        <li>Dokumen akan diverifikasi oleh admin</li>
                        <li>Pastikan dokumen bersih dari virus</li>
                    </ul>
                </div>
            </div>
            '''
            return render_template_string(VULN_TEMPLATE, title="Upload Dokumen", content=upload_form, error=f"Error upload: {str(e)}")
    
    upload_form = '''
    <div class="card">
        <h3 class="card-title">📁 Upload Dokumen Publik</h3>
        <p>Sistem upload dokumen untuk layanan publik pemerintah daerah.</p>
        
        <form method="post" enctype="multipart/form-data" style="margin: 1.5rem 0;">
            <div class="form-group">
                <label for="file">Pilih Dokumen:</label>
                <input type="file" id="file" name="file" class="form-control" accept=".pdf,.doc,.docx,.xls,.xlsx,.txt,.jpg,.png" required>
                <small style="color: #666;">Format yang didukung: PDF, DOC, DOCX, XLS, XLSX, TXT, JPG, PNG</small>
            </div>
            <button type="submit" class="btn">Upload Dokumen</button>
        </form>
        
        <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
            <h4 style="color: #6c757d; margin-bottom: 0.5rem;">📋 Informasi Upload:</h4>
            <ul style="margin-left: 1.5rem; color: #6c757d;">
                <li>Maksimal ukuran file: 10 MB</li>
                <li>Dokumen akan diverifikasi oleh admin</li>
                <li>Pastikan dokumen bersih dari virus</li>
            </ul>
        </div>
    </div>
    '''
    
    return render_template_string(VULN_TEMPLATE, title="Upload Dokumen", content=upload_form)

@app.route('/api/users')
def api_users():
    """API endpoint untuk mengambil data users - Vulnerable untuk SQL injection testing"""
    print("🔍 API /api/users called")
    
    try:
        user_id = request.args.get('id')
        print(f"🔍 API request for user_id: {user_id}")
        
        # Test database connection first
        conn = get_db_connection()
        if not conn:
            print("❌ Database connection failed in api_users")
            return jsonify({"error": "Database connection failed"}), 500
        
        print("✅ Database connection successful in api_users")
        
        cursor = conn.cursor()
        
        try:
            if user_id is not None and user_id != "":
                # Basic validation for numeric input
                try:
                    uid = int(user_id)
                    print(f"🔍 Querying for user ID: {uid}")
                    cursor.execute("SELECT id, username, email, role FROM users WHERE id = ?", (uid,))
                except ValueError:
                    print(f"❌ Invalid user ID format: {user_id}")
                    return jsonify({"error": "Invalid user ID format"}), 400
            else:
                print("🔍 Querying all users")
                cursor.execute("SELECT id, username, email, role FROM users")
            
            rows = cursor.fetchall()
            print(f"🔍 Found {len(rows)} rows")
            
            # Convert rows to dictionaries for JSON serialization
            result = []
            for row in rows:
                if hasattr(row, 'keys'):  # sqlite3.Row object
                    result.append(dict(row))
                else:  # tuple
                    user_dict = {
                        "id": row[0], 
                        "username": row[1], 
                        "email": row[2] if len(row) > 2 else None, 
                        "role": row[3] if len(row) > 3 else "user"
                    }
                    result.append(user_dict)
            
            print(f"✅ API returning {len(result)} users")
            return jsonify(result)
            
        except sqlite3.Error as db_error:
            print(f"❌ SQLite error in api_users: {db_error}")
            return jsonify({"error": f"Database query error: {str(db_error)}"}), 500
            
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
            
    except Exception as e:
        print(f"❌ General error in api_users: {e}")
        print(f"❌ Traceback: {traceback.format_exc()}")
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500

@app.route('/api/debug')
def api_debug():
    """Debug endpoint untuk troubleshooting database"""
    try:
        debug_info = {
            "status": "OK",
            "database_path": DB_PATH,
            "current_directory": current_dir,
            "database_exists": os.path.exists(DB_PATH),
            "python_version": sys.version.split()[0],
            "sqlite_version": sqlite3.sqlite_version
        }
        
        # Check database file
        if os.path.exists(DB_PATH):
            debug_info["database_size"] = os.path.getsize(DB_PATH)
        else:
            debug_info["database_size"] = 0
        
        # Test database connection
        try:
            conn = get_db_connection()
            if conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM users")
                user_count = cursor.fetchone()[0]
                debug_info["user_count"] = user_count
                debug_info["database_connection"] = "SUCCESS"
                
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row[0] for row in cursor.fetchall()]
                debug_info["tables"] = tables
                
                cursor.close()
                conn.close()
            else:
                debug_info["database_connection"] = "FAILED"
                debug_info["user_count"] = 0
                debug_info["tables"] = []
        except Exception as db_error:
            debug_info["database_connection"] = f"ERROR: {str(db_error)}"
            debug_info["user_count"] = 0
            debug_info["tables"] = []
        
        return jsonify(debug_info), 200
        
    except Exception as e:
        return jsonify({
            "status": "ERROR",
            "error": str(e),
            "traceback": traceback.format_exc() if 'traceback' in globals() else "traceback not available"
        }), 500

@app.route('/api/test')
def api_test():
    """Simple test endpoint"""
    return jsonify({
        "status": "OK", 
        "message": "API is working",
        "timestamp": str(os.popen('date').read().strip() if os.name != 'nt' else 'N/A')
    }), 200
    
@app.route('/command')
def command():
    cmd = request.args.get('cmd', '')
    output = ''
    
    if cmd:
        # Vulnerable command execution
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
            output = result.stdout
            if result.stderr:
                output += f"\nError: {result.stderr}"
        except Exception as e:
            output = f"Error: {str(e)}"
    
    content = '''
    <div class="card">
        <h3 class="card-title">💻 Terminal Administrasi Sistem</h3>
        <p>Interface terminal untuk administrasi sistem pemerintah daerah. Hanya untuk administrator yang berwenang.</p>
        
        <form method="get" style="margin: 1.5rem 0;">
            <div class="form-group">
                <label for="command">Perintah Sistem:</label>
                <input type="text" id="command" name="cmd" class="form-control" value="''' + cmd + '''" placeholder="Masukkan perintah sistem (contoh: ls, pwd, whoami)">
            </div>
            <button type="submit" class="btn">Jalankan Perintah</button>
        </form>
        
        ''' + ('''
        <div class="code-block">
            <h4>📋 Output Perintah:</h4>
            <pre style="background: #000; color: #0f0; padding: 1rem; border-radius: 4px; overflow-x: auto;">''' + output + '''</pre>
        </div>
        ''' if output else '') + '''
        
        <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
            <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Perintah Umum:</h4>
            <ul style="margin-left: 1.5rem; color: #6c757d;">
                <li><code>ls</code> - Lihat daftar file</li>
                <li><code>pwd</code> - Tampilkan direktori saat ini</li>
                <li><code>whoami</code> - Tampilkan user saat ini</li>
                <li><code>ps aux</code> - Lihat proses yang berjalan</li>
            </ul>
        </div>
    </div>
    '''
    
    return render_template_string(VULN_TEMPLATE, title="Terminal Admin", content=content)

@app.route('/sql')
def sql_injection():
    user_id = request.args.get('id', '1')
    
    try:
        # Vulnerable SQL query untuk SQLite
        conn = get_db_connection()
        if conn:
            c = conn.cursor()
            query = f"SELECT * FROM users WHERE id = {user_id}"
            c.execute(query)
            user = c.fetchone()
            c.close()
            conn.close()
        else:
            user = None
        
        content = '''
        <div class="card">
            <h3 class="card-title">🗄️ Database Query System</h3>
            <p>Sistem query database untuk mengakses data pegawai pemerintah daerah.</p>
            
            <form method="get" style="margin: 1.5rem 0;">
                <div class="form-group">
                    <label for="user_id">ID Pegawai:</label>
                    <input type="text" id="user_id" name="id" class="form-control" value="''' + user_id + '''" placeholder="Masukkan ID pegawai">
                </div>
                <button type="submit" class="btn">Cari Data Pegawai</button>
            </form>
            
            <div class="code-block">
                <h4>📋 Query SQL:</h4>
                <pre>''' + query + '''</pre>
            </div>
            
            <div class="user-info">
                <h4>👤 Data Pegawai:</h4>
                <p><strong>ID:</strong> ''' + str(user[0] if user else 'Tidak ditemukan') + '''</p>
                <p><strong>Username:</strong> ''' + str(user[1] if user else 'Tidak ditemukan') + '''</p>
                <p><strong>Email:</strong> ''' + str(user[3] if user else 'Tidak ditemukan') + '''</p>
            </div>
            
            <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
                <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Contoh Query:</h4>
                <ul style="margin-left: 1.5rem; color: #6c757d;">
                    <li><code>?id=1</code> - Cari pegawai dengan ID 1</li>
                    <li><code>?id=1' OR 1=1--</code> - Tampilkan semua data</li>
                    <li><code>?id=1' UNION SELECT 1,2,3,4--</code> - Union injection</li>
                </ul>
            </div>
        </div>
        '''
    except Exception as e:
        content = '''
        <div class="card">
            <h3 class="card-title">🗄️ Database Query System</h3>
            <p>Sistem query database untuk mengakses data pegawai pemerintah daerah.</p>
            
            <form method="get" style="margin: 1.5rem 0;">
                <div class="form-group">
                    <label for="user_id">ID Pegawai:</label>
                    <input type="text" id="user_id" name="id" class="form-control" value="''' + user_id + '''" placeholder="Masukkan ID pegawai">
                </div>
                <button type="submit" class="btn">Cari Data Pegawai</button>
            </form>
            
            <div class="alert alert-error">
                <strong>Error Database:</strong> ''' + str(e) + '''
            </div>
            
            <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
                <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Contoh Query:</h4>
                <ul style="margin-left: 1.5rem; color: #6c757d;">
                    <li><code>?id=1</code> - Cari pegawai dengan ID 1</li>
                    <li><code>?id=1' OR 1=1--</code> - Tampilkan semua data</li>
                    <li><code>?id=1' UNION SELECT 1,2,3,4--</code> - Union injection</li>
                </ul>
            </div>
        </div>
        '''
    
    return render_template_string(VULN_TEMPLATE, title="Database Query", content=content)

@app.route('/xss')
def xss():
    name = request.args.get('name', '')
    
    content = '''
    <div class="card">
        <h3 class="card-title">📝 Form Input Testing</h3>
        <p>Sistem testing input form untuk validasi data pengguna pemerintah daerah.</p>
        
        <form method="get" style="margin: 1.5rem 0;">
            <div class="form-group">
                <label for="name">Nama Lengkap:</label>
                <input type="text" id="name" name="name" class="form-control" value="''' + name + '''" placeholder="Masukkan nama lengkap Anda">
            </div>
            <button type="submit" class="btn">Submit Data</button>
        </form>
        
        ''' + ('''
        <div class="user-info">
            <h4>👋 Pesan Selamat Datang:</h4>
            <p>Selamat datang, ''' + name + '''!</p>
            <p>Terima kasih telah menggunakan layanan pemerintah daerah.</p>
        </div>
        ''' if name else '') + '''
        
        <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
            <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Contoh Input Testing:</h4>
            <ul style="margin-left: 1.5rem; color: #6c757d;">
                <li><code>?name=John Doe</code> - Input normal</li>
                <li><code>?name=&lt;script&gt;alert('XSS')&lt;/script&gt;</code> - XSS test</li>
                <li><code>?name=&lt;img src=x onerror=alert(1)&gt;</code> - Image XSS</li>
                <li><code>?name=&lt;svg onload=alert(1)&gt;</code> - SVG XSS</li>
            </ul>
        </div>
    </div>
    '''
    
    return render_template_string(VULN_TEMPLATE, title="Input Testing", content=content)

@app.route('/ssrf')
def ssrf():
    url = request.args.get('url', '')
    content = ''
    
    if url:
        # Vulnerable SSRF (no validation)
        try:
            import urllib.request
            response = urllib.request.urlopen(url, timeout=5)
            response_content = response.read().decode()
            content = '''
            <div class="card">
                <h3 class="card-title">🌐 URL Testing System</h3>
                <p>Sistem testing URL untuk validasi konektivitas layanan pemerintah daerah.</p>
                
                <form method="get" style="margin: 1.5rem 0;">
                    <div class="form-group">
                        <label for="url">URL Target:</label>
                        <input type="text" id="url" name="url" class="form-control" value="''' + url + '''" placeholder="Masukkan URL yang akan ditest">
                    </div>
                    <button type="submit" class="btn">Test URL</button>
                </form>
                
                <div class="user-info">
                    <h4>📡 Status Koneksi:</h4>
                    <p><strong>URL Target:</strong> ''' + url + '''</p>
                    <p><strong>Status:</strong> <span style="color: green;">✓ Berhasil terhubung</span></p>
                </div>
                
                <div class="code-block">
                    <h4>📋 Response Content:</h4>
                    <pre>''' + response_content + '''</pre>
                </div>
            </div>
            '''
        except Exception as e:
            content = '''
            <div class="card">
                <h3 class="card-title">🌐 URL Testing System</h3>
                <p>Sistem testing URL untuk validasi konektivitas layanan pemerintah daerah.</p>
                
                <form method="get" style="margin: 1.5rem 0;">
                    <div class="form-group">
                        <label for="url">URL Target:</label>
                        <input type="text" id="url" name="url" class="form-control" value="''' + url + '''" placeholder="Masukkan URL yang akan ditest">
                    </div>
                    <button type="submit" class="btn">Test URL</button>
                </form>
                
                <div class="alert alert-error">
                    <h4>❌ Error Koneksi:</h4>
                    <p><strong>URL Target:</strong> ''' + url + '''</p>
                    <p><strong>Error:</strong> ''' + str(e) + '''</p>
                </div>
            </div>
            '''
    else:
        content = '''
        <div class="card">
            <h3 class="card-title">🌐 URL Testing System</h3>
            <p>Sistem testing URL untuk validasi konektivitas layanan pemerintah daerah.</p>
            
            <form method="get" style="margin: 1.5rem 0;">
                <div class="form-group">
                    <label for="url">URL Target:</label>
                    <input type="text" id="url" name="url" class="form-control" placeholder="Masukkan URL yang akan ditest">
                </div>
                <button type="submit" class="btn">Test URL</button>
            </form>
            
            <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
                <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Contoh URL Testing:</h4>
                <ul style="margin-left: 1.5rem; color: #6c757d;">
                    <li><code>?url=http://localhost:8080</code> - Test local service</li>
                    <li><code>?url=http://127.0.0.1:80</code> - Test localhost</li>
                    <li><code>?url=file:///etc/passwd</code> - Test file access</li>
                    <li><code>?url=http://internal-service</code> - Test internal service</li>
                </ul>
            </div>
        </div>
        '''
    
    return render_template_string(VULN_TEMPLATE, title="URL Testing", content=content)

@app.route('/lfi')
def lfi():
    file_path = request.args.get('file', '')
    content = ''
    
    if file_path:
        # Vulnerable LFI (no validation)
        try:
            with open(file_path, 'r') as f:
                file_content = f.read()
            content = '''
            <div class="card">
                <h3 class="card-title">📁 File Access System</h3>
                <p>Sistem akses file untuk membaca dokumen pemerintah daerah.</p>
                
                <form method="get" style="margin: 1.5rem 0;">
                    <div class="form-group">
                        <label for="file">Path File:</label>
                        <input type="text" id="file" name="file" class="form-control" value="''' + file_path + '''" placeholder="Masukkan path file yang akan dibaca">
                    </div>
                    <button type="submit" class="btn">Baca File</button>
                </form>
                
                <div class="user-info">
                    <h4>📄 Informasi File:</h4>
                    <p><strong>Path:</strong> ''' + file_path + '''</p>
                    <p><strong>Status:</strong> <span style="color: green;">✓ File berhasil dibaca</span></p>
                </div>
                
                <div class="code-block">
                    <h4>📋 File Content:</h4>
                    <pre>''' + file_content + '''</pre>
                </div>
            </div>
            '''
        except Exception as e:
            content = '''
            <div class="card">
                <h3 class="card-title">📁 File Access System</h3>
                <p>Sistem akses file untuk membaca dokumen pemerintah daerah.</p>
                
                <form method="get" style="margin: 1.5rem 0;">
                    <div class="form-group">
                        <label for="file">Path File:</label>
                        <input type="text" id="file" name="file" class="form-control" value="''' + file_path + '''" placeholder="Masukkan path file yang akan dibaca">
                    </div>
                    <button type="submit" class="btn">Baca File</button>
                </form>
                
                <div class="alert alert-error">
                    <h4>❌ Error File Access:</h4>
                    <p><strong>Path:</strong> ''' + file_path + '''</p>
                    <p><strong>Error:</strong> ''' + str(e) + '''</p>
                </div>
            </div>
            '''
    else:
        content = '''
        <div class="card">
            <h3 class="card-title">📁 File Access System</h3>
            <p>Sistem akses file untuk membaca dokumen pemerintah daerah.</p>
            
            <form method="get" style="margin: 1.5rem 0;">
                <div class="form-group">
                    <label for="file">Path File:</label>
                    <input type="text" id="file" name="file" class="form-control" placeholder="Masukkan path file yang akan dibaca">
                </div>
                <button type="submit" class="btn">Baca File</button>
            </form>
            
            <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
                <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Contoh File Access:</h4>
                <ul style="margin-left: 1.5rem; color: #6c757d;">
                    <li><code>?file=app.py</code> - Baca file aplikasi</li>
                    <li><code>?file=../../../etc/passwd</code> - Path traversal</li>
                    <li><code>?file=requirements.txt</code> - Baca dependencies</li>
                    <li><code>?file=../../../../etc/hosts</code> - Baca file sistem</li>
                </ul>
            </div>
        </div>
        '''
    
    return render_template_string(VULN_TEMPLATE, title="File Access", content=content)

@app.route('/deserialization')
def deserialization():
    data = request.args.get('data', '')
    result = ''
    
    if data:
        # Vulnerable deserialization
        try:
            decoded_data = base64.b64decode(data)
            result = pickle.loads(decoded_data)
        except Exception as e:
            result = f"Error: {str(e)}"
    
    content = '''
    <div class="card">
        <h3 class="card-title">🔓 Insecure Deserialization</h3>
        <p>Sistem deserialisasi data untuk testing keamanan aplikasi.</p>
        
        <form method="get" style="margin: 1.5rem 0;">
            <div class="form-group">
                <label for="data">Data (Base64):</label>
                <input type="text" id="data" name="data" class="form-control" value="''' + data + '''" placeholder="Masukkan data dalam format Base64">
            </div>
            <button type="submit" class="btn">Deserialize Data</button>
        </form>
        
        <div class="code-block">
            <h4>📋 Hasil Deserialisasi:</h4>
            <pre>''' + str(result) + '''</pre>
        </div>
        
        <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
            <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Contoh Data:</h4>
            <ul style="margin-left: 1.5rem; color: #6c757d;">
                <li><code>?data=Y2NvcHlfcmVnCl9yZWR1Y2UKYzBfX2J1aWx0aW5zX19cX29iamVjdF9fX3JlZHVjZV9fCnQwLg==</code> - Pickle payload</li>
            </ul>
        </div>
    </div>
    '''
    
    return render_template_string(VULN_TEMPLATE, title="Deserialization", content=content)

@app.route('/xxe')
def xxe():
    xml_data = request.args.get('xml', '')
    result = ''
    
    if xml_data:
        # Vulnerable XXE
        try:
            import xml.etree.ElementTree as ET
            root = ET.fromstring(xml_data)
            result = f"Parsed XML: {root.tag}"
        except Exception as e:
            result = f"Error: {str(e)}"
    
    content = '''
    <div class="card">
        <h3 class="card-title">📄 XXE (XML External Entity) Test</h3>
        <p>Sistem testing XML External Entity untuk validasi keamanan aplikasi.</p>
        
        <form method="get" style="margin: 1.5rem 0;">
            <div class="form-group">
                <label for="xml">XML Data:</label>
                <textarea id="xml" name="xml" class="form-control" rows="4" placeholder="Masukkan data XML">''' + xml_data + '''</textarea>
            </div>
            <button type="submit" class="btn">Parse XML</button>
        </form>
        
        <div class="code-block">
            <h4>📋 Hasil Parsing:</h4>
            <pre>''' + str(result) + '''</pre>
        </div>
        
        <div style="margin-top: 1.5rem; padding: 1rem; background: #f8f9fa; border-radius: 4px;">
            <h4 style="color: #6c757d; margin-bottom: 0.5rem;">💡 Contoh XXE Payload:</h4>
            <ul style="margin-left: 1.5rem; color: #6c757d;">
                <li><code>&lt;?xml version="1.0" encoding="ISO-8859-1"?&gt;&lt;!DOCTYPE foo [&lt;!ELEMENT foo ANY &gt;&lt;!ENTITY xxe SYSTEM "file:///etc/passwd" &gt;]&gt;&lt;foo&gt;&amp;xxe;&lt;/foo&gt;</code></li>
            </ul>
        </div>
    </div>
    '''
    
    return render_template_string(VULN_TEMPLATE, title="XXE Test", content=content)

if __name__ == '__main__':
    # Create uploads directory
    os.makedirs('uploads', exist_ok=True)
    
    print("Starting Vulnerable Web Application...")
    print("WARNING: This application is intentionally vulnerable!")
    print("Access the application at: http://localhost:40000")
    
    app.run(host='0.0.0.0', port=40000, debug=True)

