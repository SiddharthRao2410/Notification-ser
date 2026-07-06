# TestMate Notification Service — Deployment Guide

This document describes how to deploy the TestMate Notification Service to local, staging, and production environments.

## Local Container Development

The workspace includes a standard configuration for multi-container development running the FastAPI application alongside **MailHog** for catching outgoing emails.

### Starting the Stack
Ensure you have Docker and Docker Compose installed:

```bash
# Build and run the stack in background
docker-compose up -d --build

# View real-time container log outputs
docker-compose logs -f
```

The stack exposes:
* **FastAPI Service**: `http://localhost:8000`
* **MailHog UI**: `http://localhost:8025` (Visit this to view all sent test emails).

---

## Production Deployment Blueprint

```
                     +-----------------------+
                     |  Application Gateway  |
                     +-----------------------+
                                 |
                     +-----------------------+
                     |  Internal ALB / K8s   |
                     +-----------------------+
                                 |
          +----------------------+----------------------+
          |                                             |
+---------------------+                       +---------------------+
|  Notification Pod1  |                       |  Notification Pod2  |
+---------------------+                       +---------------------+
  |                 |                           |                 |
  | (SMTP)          | (HTTPS)                   | (SMTP)          | (HTTPS)
  v                 v                           v                 v
+------+     +------------------+             +------+     +------------------+
| SES  |     | TestMate Backend |             | SES  |     | TestMate Backend |
+------+     +------------------+             +------+     +------------------+
```

For production, the service should be deployed as a stateless container using AWS ECS (Fargate), Google Cloud Run, or Kubernetes.

### 1. Docker Build Pipeline
The `Dockerfile` in the root workspace utilizes a **multi-stage build** optimization pattern:
* **Stage 1 (Builder)**: Installs build-time packages, compiles wheels, and installs project dependencies to a local folder.
* **Stage 2 (Runtime)**: Copies compiled dependencies, sets up a minimal Python 3.12 slim container (~120MB), and runs using a non-privileged system user (`appuser` with UID `10001`) for security hardening.

Building a production image:
```bash
docker build --target production -t testmate/notification-service:latest .
```

### 2. Network Layout Requirements
* **Private Subnet**: The service should run inside a private VPC subnet with no public IP.
* **Egress Paths**: Must be allowed to:
  * Reach the TestMate Backend API (`BACKEND_BASE_URL`).
  * Connect to SMTP Servers (Port 587/465) or HTTP Webhook APIs (like SendGrid API).
* **Ingress Paths**: Only allow traffic from the TestMate Backend server or an internal Application Load Balancer.

---

## Environment Variables Reference

Below is the configuration matrix that must be provisioned in the deployment pipeline:

| Environment Variable | Allowed Values | Production Default | Description |
|----------------------|----------------|-------------------|-------------|
| `APP_ENV` | `development`, `staging`, `production` | `production` | Dictates log format and strict settings. |
| `BACKEND_BASE_URL` | String URL | `https://api.testmate.internal` | Internal base URL for fetching execution runs. |
| `BACKEND_BEARER_TOKEN`| Secure String | *[Inject via Secrets Manager]*| Authorization token sent to the backend. |
| `SMTP_HOST` | Hostname | `email-smtp.us-east-1.amazonaws.com`| SMTP server host (e.g. AWS SES / SendGrid). |
| `SMTP_PORT` | `25`, `465`, `587`, `2525` | `587` | SMTP communication port. |
| `SMTP_USERNAME` | String | *[Inject via Secrets Manager]*| SMTP auth username. |
| `SMTP_PASSWORD` | Secure String | *[Inject via Secrets Manager]*| SMTP auth password. |
| `COMPANY_LOGO_URL` | String URL | `https://assets.testmate.ai/logo.png` | CDN asset path to the brand logo. |
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR` | `INFO` | Level of logging detail. |
| `LOG_FORMAT` | `text`, `json` | `json` | Structured JSON log outputs for log aggregators. |
