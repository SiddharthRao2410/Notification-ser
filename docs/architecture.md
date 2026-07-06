# TestMate Notification Service — Architecture Design

This document details the high-level architecture, design patterns, domain models, and error-handling hierarchies of the TestMate Notification Service.

## Service Role & Overview

The Notification Service is a specialized microservice within the TestMate AI Software Testing Platform. Its primary role is to orchestrate the generation and delivery of multi-channel reports and alerts when execution runs reach a terminal state.

```
+------------------+                   +----------------------+
| TestMate Backend | --(HTTP API)----> | Notification Service |
+------------------+                   +----------------------+
                                           |
                                           +---> Email (SMTP / SendGrid)
                                           +---> Local PDF/CSV/HTML Reports
```

---

## Architectural Patterns

The service is built on principles of **Clean Architecture (Ports & Adapters)** and **Domain-Driven Design (DDD)**, ensuring testability, maintainability, and loose coupling.

```
       +---------------------------------------------+
       | Adapters (Controllers, Clients, SMTP)       |
       |     +---------------------------------+     |
       |     | Application (Services, Schemas) |     |
       |     |     +---------------------+     |     |
       |     |     | Domain (Models)     |     |     |
       |     |     +---------------------+     |     |
       |     +---------------------------------+     |
       +---------------------------------------------+
```

### 1. Layers of Concern
* **Domain Layer (`app/models/`)**: Pure business objects and rules, free of framework dependencies.
* **Application Layer (`app/services/`, `app/schemas/`)**: Orchestration logic, validation constraints, and interface definitions.
* **Interface Adapters (`app/controllers/`, `app/clients/`)**: HTTP endpoints (FastAPI), external HTTP clients (httpx), and external gateways.
* **Infrastructure / Configuration (`app/config/`, `app/utils/`)**: Setting schemas (Pydantic Settings), logging (Loguru), and runtime setup.

### 2. Dependency Injection
Collaborating components are injected via constructor initialization, managed largely through FastAPI's dependency injection mechanics. All external components (like HTTP Clients) are defined behind abstract interfaces (`IBackendClient`) to facilitate seamless mocking in the test suites.

### 3. Single Responsibility Principle (SRP)
The system divides its workflow into highly specialized, single-purpose service modules:
* `NotificationService`: Main pipeline coordinator.
* `ExecutionService`: Fetches and maps raw execution data.
* `TemplateService`: Loads and compiles Jinja2 email templates.
* `EmailService`: Configures SMTP transports and dispatches messages.
* `AttachmentService`: Compiles and exports PDF, CSV, and HTML reports.

---

## Domain Model Schema

Below are the central entities that govern the notification lifecycle:

### Execution (`app/models/execution.py`)
Encapsulates details about a single browser execution run.
* **Fields**: `id`, `project_name`, `status`, `total_test_cases`, `passed`, `failed`, `skipped`, `duration_seconds`, `triggered_by`, `environment`, `browser`, `dashboard_url`, etc.

### Notification (`app/models/notification.py`)
Tracks the delivery, retry lifecycle, and audit logs of a single notification request.
* **Fields**: `id`, `execution_id`, `recipient`, `channel`, `status` (`PENDING`, `SENT`, `FAILED`), `retry_count`, `last_attempt_at`, `error_message`.

### Attachment (`app/models/attachment.py`)
Represents an auxiliary report file generated and sent with notifications.
* **Fields**: `id`, `filename`, `content_type`, `path`, `size_bytes`, `attachment_type` (`PDF`, `CSV`, `HTML`).

### FailureSummary (`app/models/failure_summary.py`)
Describes a specific test case failure, embedded in failure-state emails.
* **Fields**: `id`, `test_case_name`, `module_name`, `error_message`, `severity` (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), `step_number`.

---

## Domain Exceptions Hierarchy

Custom exceptions are isolated under `app/exceptions/` to prevent framework-leakage and enable structured error-catching blocks:

```
                  Exception
                      |
              BackendException
             /        |       \
BackendClientError   ...   BackendTimeoutError
                      |
                EmailException
               /      |       \
EmailDeliveryError   ...   SMTPAuthenticationError
                      |
             NotificationException
             /        |       \
NotificationNotFoundError    TemplateRenderError
                      |
              AttachmentException
             /        |       \
AttachmentGenerationError    UnsupportedAttachmentTypeError
```

---

## Cross-Cutting Concerns

### Structured Logging
We use `Loguru` configured for JSON serialization in non-development environments. Logs include thread identifiers, timestamps, levels, and runtime trace information to enable seamless integration with ELK or AWS CloudWatch.

### Resilience & Fault Tolerance
* **Retries**: Retries are modeled inside the orchestration pipeline utilizing exponential backoff with jitter.
* **Timeouts**: Strictly enforced timeouts on backend HTTP requests (`BACKEND_REQUEST_TIMEOUT`) and SMTP socket connections.
