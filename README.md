# SPS Business System (Rebuilt)

A clean rebuild for Stanley Parking Solutions.

## Features
- Admin login
- Customers
- Employees
- Jobs
- Job assignments
- Timesheets
- Work orders
- Purchase orders
- Expenses
- Cash payment tracking
- Job costing report
- Wave estimate/invoice number storage

## Default Login
- Username: `CSTANLEY`
- Password: `ASPHALT`

## Environment Variables
- `SECRET_KEY`
- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`
- `DATABASE_URL` (optional, if using managed database)
- `SEED_SAMPLE_DATA` (`true` or `false`)

## Local Run
```bash
pip install -r requirements.txt
python app.py
```

## DigitalOcean App Platform
- Resource type: Web Service
- Build command: `pip install -r requirements.txt`
- Run command: `gunicorn app:app`
- HTTP port: `8080`
- Health check path: `/health`

## First-Time Setup
Open `/setup` one time after deployment if tables do not exist.
