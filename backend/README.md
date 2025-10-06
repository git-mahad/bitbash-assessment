# Job Board Backend

Flask REST API for managing job listings with web scraping capabilities.

## Quick Start

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the server**
   ```bash
   py -m flask --app app run --debug
   ```

Server runs on `http://localhost:5000`

## API Endpoints

- `GET /api/jobs` - List all jobs
- `POST /api/jobs` - Create job
- `PUT /api/jobs/<id>` - Update job  
- `DELETE /api/jobs/<id>` - Delete job
- `POST /api/scrape` - Scrape jobs from ActuaryList.com

## Tech Stack

- **Flask 2.3.3** - Web framework
- **SQLAlchemy 2.0.43** - Database ORM
- **Selenium 4.15.2** - Web scraping
- **PostgreSQL/MySQL** - Database support

## Project Structure

```
backend/
├── app.py          # Flask app entry point
├── routes.py       # API endpoints
├── models.py       # Database models
├── database.py     # Database utilities
├── scraper.py      # Web scraper
├── config.py       # Configuration
└── requirements.txt
```

## Environment

The app uses these environment variables:
- `DB_USER` - Database username (default: root)
- `DB_PASS` - Database password (default: 12345)
- `DATABASE_URL` - Full database connection string