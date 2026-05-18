# API Specification — Subscription Tracker

Base URL for local development:

```text
http://127.0.0.1:8000/api
```

All application endpoints require authentication.

## Authentication

### POST `/token/`

Request:

```json
{
  "username": "demo",
  "password": "demo12345"
}
```

Response:

```json
{
  "refresh": "...",
  "access": "..."
}
```

### POST `/token/refresh/`

Request:

```json
{
  "refresh": "..."
}
```

Response:

```json
{
  "access": "..."
}
```

Use the access token as:

```text
Authorization: Bearer <access_token>
```

## Subscriptions

### GET `/subscriptions/`

Returns current user's subscriptions.

### POST `/subscriptions/`

Creates a subscription.

```json
{
  "name": "Netflix",
  "price": "15.99",
  "currency": "EUR",
  "billing_period": "monthly",
  "next_payment_date": "2026-06-01",
  "is_active": true,
  "has_trial": false,
  "auto_renews": true
}
```

### GET `/summary/`

Returns monthly total, yearly total, and active subscription count.

## Document processing

### POST `/ai/upload/`

Multipart form upload. Field name: `file`.

Accepted local demo input:

```text
demo/demo_bank_statement_realistic_may.csv
```

Response includes extracted text, document summary, extracted transactions, and subscription candidates.

### GET `/ai/documents/`

Returns uploaded documents for the current user.

### GET `/ai/candidates/`

Returns subscription candidates extracted from uploaded documents.

### POST `/ai/candidates/<id>/accept/`

Converts a candidate into a saved subscription.

### POST `/ai/candidates/<id>/reject/`

Marks a candidate as rejected.

## Assistant and logs

### GET `/ai/insights/`

Returns cost, upcoming-payment, and candidate-review insights.

### POST `/ai/chat/`

Request:

```json
{
  "question": "What is my monthly subscription cost?"
}
```

Response:

```json
{
  "answer": "Your active subscriptions cost about 15.99 EUR per month."
}
```

### GET `/ai/agent-runs/`

Returns processing and assistant execution logs for the current user.
