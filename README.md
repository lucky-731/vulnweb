# Vulnerable Web App - Portal Pemerintah Daerah

Aplikasi web yang sengaja dibuat vulnerable untuk testing penetration testing.

## 🚀 Quick Start

### Prerequisites
- Docker
- Docker Compose

### Run Application
```bash
# Start aplikasi
./start.sh

# Atau manual
docker-compose up --build -d
```

### Access Application
- **Main URL**: http://localhost (port 80)
- **Direct Flask**: http://localhost:40000

### Stop Application
```bash
# Stop aplikasi
./stop.sh

# Atau manual
docker-compose down
```

## 🏗️ Architecture

```
Internet → Port 80 → Nginx Proxy → Port 40000 → Flask App
```

- **Nginx**: Reverse proxy di port 80
- **Flask App**: Aplikasi vulnerable di port 40000
- **Database**: SQLite embedded (otomatis)

## 🔍 Vulnerabilities Available

- SQL Injection: `/sql?id=1' OR 1=1--`
- XSS: `/xss?name=<script>alert('XSS')</script>`
- Command Injection: `/command?cmd=ls`
- File Upload: `/file_upload`
- SSRF: `/ssrf?url=http://internal-service`
- LFI: `/lfi?file=../../../etc/passwd`
- Broken Auth: `/login`
- API Vulnerabilities: `/api/users`

## 📁 File Structure

```
├── app.py                 # Flask application
├── docker-compose.yml     # Docker services
├── Dockerfile            # Flask app container
├── nginx.conf            # Nginx configuration
├── start.sh              # Start script
├── stop.sh               # Stop script
├── requirements.txt      # Python dependencies
└── database/             # SQLite database files
```

## 🐛 Troubleshooting

### View Logs
```bash
# View all logs
docker-compose logs -f

# View specific service
docker-compose logs -f vulnerable-web-app
docker-compose logs -f nginx
```

### Restart Services
```bash
# Restart specific service
docker-compose restart vulnerable-web-app
docker-compose restart nginx

# Full restart
docker-compose down && docker-compose up --build -d
```

## ⚠️ Security Warning

**PERINGATAN**: Aplikasi ini sengaja dibuat vulnerable untuk testing keamanan. 
JANGAN gunakan di production environment!

