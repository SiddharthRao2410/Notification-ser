# TestMate Notification Service

<p align="center">
  <strong>Production-grade notification microservice for the TestMate AI Testing Platform</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.12-blue?style=flat-square&logo=python" alt="Python 3.12">
  <img src="https://img.shields.io/badge/FastAPI-0.115-green?style=flat-square&logo=fastapi" alt="FastAPI">
  <img src="https://img.shields.io/badge/architecture-Clean-orange?style=flat-square" alt="Clean Architecture">
  <img src="https://img.shields.io/badge/status-Architecture%20Only-yellow?style=flat-square" alt="Architecture Only">
</p>

---

## Overview

The Notification Service is responsible for sending professional email notifications when test executions on the TestMate platform reach terminal states. It fetches execution details from the TestMate backend, renders customized HTML emails using Jinja2 templates, and dispatches them via SMTP.

### Workflow

```
Backend calls POST /notify/{executionId}
    ↓
Notification Service fetches execution details from backend API
    ↓
Selects email template based on execution status
    ↓
Renders professional HTML email with Jinja2
    ↓
Sends email via SMTP
    ↓
Logs notification for audit
```

### Execution Statuses

| Status | Template | Description |
|--------|----------|-------------|
| `COMPLETED` | `success.html` | All test cases passed |
| `FAILED` | `failure.html` | Critical test cases failed |
| `PARTIAL_SUCCESS` | `partial_success.html` | Mixed pass/fail results |
| `CANCELLED` | `cancelled.html` | Manually cancelled by user |

---

## Architecture

This project follows **Clean Architecture** with clear separation of concerns:

```
app/
├── main.py                    # FastAPI application factory
├── config/
│   └── settings.py            # Pydantic Settings (env vars)
├── controllers/
│   └── notification_controller.py  # API route handlers
├── services/
│   ├── notification_service.py     # Main orchestrator
│   ├── execution_service.py        # Execution data retrieval
│   ├── email_service.py            # SMTP email dispatch
│   ├── template_service.py         # Jinja2 template rendering
│   └── attachment_service.py       # Report attachment generation
├── clients/
│   └── backend_client.py      # TestMate backend API client
├── models/
│   ├── execution.py           # Execution domain model
│   ├── notification.py        # Notification domain model
│   ├── attachment.py          # Attachment domain model
│   ├── failure_summary.py     # Failure summary model
│   └── user.py                # User domain model
├── schemas/
│   ├── notification_schema.py # API request/response schemas
│   └── execution_schema.py    # Backend API response schemas
├── templates/
│   ├── success.html           # Completed execution email
│   ├── failure.html           # Failed execution email
│   ├── cancelled.html         # Cancelled execution email
│   └── partial_success.html   # Partial success email
├── static/                    # Static assets (logos, icons)
└── utils/
    └── logger.py              # Loguru logging configuration
```

---

## Tech Stack

| Technology | Purpose |
|-----------|---------|
| **Python 3.12** | Runtime |
| **FastAPI** | Web framework |
| **Pydantic** | Data validation & settings |
| **Jinja2** | Email template rendering |
| **httpx** | Async HTTP client |
| **Loguru** | Structured logging |
| **python-dotenv** | Environment variable loading |
| **pytest** | Testing framework |
| **Docker** | Containerization |

---

## Quick Start

### Prerequisites

- Python 3.12+
- pip
- Docker & Docker Compose (optional)

### Local Development

```bash
# Clone the repository
git clone <repository-url>
cd Notification-ser

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # macOS/Linux

# Install dependencies
make install
# or: pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your configuration

# Start development server
make dev
# or: uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Docker

```bash
# Build and start
docker-compose up -d

# View logs
docker-compose logs -f notification-service

# Stop
docker-compose down
```

### Access

- **API Docs (Swagger):** http://localhost:8000/docs
- **API Docs (ReDoc):** http://localhost:8000/redoc
- **Health Check:** http://localhost:8000/health
- **MailHog (Dev Email):** http://localhost:8025

---

## API Endpoints

### Trigger Notification

```http
POST /api/v1/notify/{execution_id}
Content-Type: application/json

{
  "priority": "normal",
  "include_attachments": true,
  "custom_message": null
}
```

**Response:** `202 Accepted`

### Check Notification Status

```http
GET /api/v1/notify/{notification_id}/status
```

### Retry Failed Notification

```http
POST /api/v1/notify/{notification_id}/retry
```

---

## Testing

```bash
# Run all tests
make test

# Run unit tests only
make test-unit

# Run integration tests only
make test-integration

# Run with coverage
make test-cov
```

---

## Code Quality

```bash
# Lint
make lint

# Auto-format
make format

# Type check
make type-check

# All quality checks
make quality
```

---

## Configuration

All configuration is via environment variables. See [`.env.example`](.env.example) for the full list.

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_ENV` | `development` | Environment (development/staging/production) |
| `BACKEND_BASE_URL` | `http://localhost:3000` | TestMate backend API URL |
| `BACKEND_BEARER_TOKEN` | — | Bearer token for backend auth |
| `SMTP_HOST` | `smtp.gmail.com` | SMTP server hostname |
| `SMTP_PORT` | `587` | SMTP server port |
| `SMTP_USERNAME` | — | SMTP authentication username |
| `SMTP_PASSWORD` | — | SMTP authentication password |
| `NOTIFICATION_RETRY_COUNT` | `3` | Max delivery retries |
| `COMPANY_LOGO_URL` | — | Logo URL for email branding |
| `LOG_LEVEL` | `INFO` | Log level (DEBUG/INFO/WARNING/ERROR) |

---

## Project Status

> ⚠️ **Architecture Only** — This project contains the complete architectural scaffold with interfaces, models, schemas, and method stubs. Business logic implementation is pending.

### Implementation Checklist

- [x] Project structure & configuration
- [x] Domain models (Execution, Notification, Attachment, FailureSummary, User)
- [x] API schemas (request/response validation)
- [x] Controller endpoints (POST /notify/{executionId})
- [x] Service interfaces & stubs
- [x] Backend client interface
- [x] Jinja2 email templates (success, failure, cancelled, partial_success)
- [x] Loguru logging setup
- [x] Docker & Docker Compose
- [x] Test structure & fixtures
- [ ] Backend client implementation (HTTP calls)
- [ ] Execution service implementation (data mapping)
- [ ] Template service implementation (Jinja2 rendering)
- [ ] Email service implementation (SMTP delivery)
- [ ] Attachment service implementation (report generation)
- [ ] Notification orchestration (full pipeline)
- [ ] Retry logic with exponential backoff
- [ ] Error handling & circuit breaker
- [ ] Database persistence (notification audit log)
- [ ] Slack/webhook notification channels

---

## License

Proprietary — TestMate Engineering
