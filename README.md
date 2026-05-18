# Subscription Tracker

A Django REST backend with a small Streamlit interface for tracking paid subscriptions. The application supports manual subscription management and document-based extraction of possible subscription payments from receipts or bank statements.

## Main features

- JWT authentication
- Per-user subscription storage
- Monthly and yearly spending summary
- Trial and renewal tracking
- Receipt or bank statement upload
- Transaction extraction from uploaded documents
- Reviewable subscription candidates
- Subscription-focused assistant

## Backend setup

```bash
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-ai.txt
python manage.py migrate
python manage.py create_demo_user --username demo --password demo12345 --superuser
python manage.py runserver
```

Backend API:

```text
http://127.0.0.1:8000/api
```

## Frontend setup

```bash
cd frontend_streamlit
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Frontend:

```text
http://localhost:8501
```

## Test document

Use:

```text
demo/demo_bank_statement_realistic_may.csv
```

Expected flow:

```text
login -> upload document -> review candidates -> accept candidate -> check summary -> ask assistant
```

## Useful endpoints

```text
POST /api/token/
POST /api/token/refresh/
GET  /api/subscriptions/
POST /api/subscriptions/
GET  /api/summary/
POST /api/ai/upload/
GET  /api/ai/documents/
GET  /api/ai/candidates/
POST /api/ai/candidates/<id>/accept/
POST /api/ai/candidates/<id>/reject/
GET  /api/ai/insights/
POST /api/ai/chat/
GET  /api/ai/agent-runs/
```
