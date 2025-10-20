
# Gize Psychiatry Centre - Render Deployment Guide (Final)

This project is prepared for deployment on Render.com (free tier) using PostgreSQL.

## Files included
- app.py (Flask application)
- requirements.txt
- Procfile, runtime.txt
- templates/ (views)
- .env.example (local development)

## Quick deploy (Render)
1. Create a GitHub repo and push this project.
2. Sign in to Render.com and create a new Web Service connected to the repo.
   - Build Command: pip install -r requirements.txt
   - Start Command: gunicorn app:app
3. Create a PostgreSQL (free) database on Render and copy the DATABASE_URL.
4. In your Web Service settings, add environment variable:
   - Key: DATABASE_URL
   - Value: <paste the DATABASE_URL>
   - Also set FLASK_SECRET to a secure random string.
5. Deploy. The app runs migrations and seeds example data on first request.

Seeded admin credentials
- Username: eyosi@gize
- Password: Admin@123

Notes:
- This is a functional skeleton with core features. Customize UI, validation, and security for production.
