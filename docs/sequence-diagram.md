# TestMate Notification Service — Sequence Diagrams

This document illustrates the execution workflows of the TestMate Notification Service using Mermaid sequence diagrams.

## Primary Workflow: End-to-End Notification Dispatch

This sequence diagram details the main pipeline execution triggered by a terminal execution status on the TestMate platform.

```mermaid
sequence-diagram
autonumber
actor User
participant Backend as TestMate Backend
participant Controller as NotificationController
participant Service as NotificationService
participant ExecService as ExecutionService
participant BEClient as BackendClient
participant TempService as TemplateService
participant AttachService as AttachmentService
participant EmailService as EmailService
participant SMTP as SMTP Server/Gateway

Backend ->> Controller: POST /api/v1/notify/{execution_id}
Note over Controller: Validates payload & DI resolution
Controller -->> Backend: 202 Accepted (processing started)

activate Controller
Controller ->> Service: process_notification(execution_id, request)
activate Service

Service ->> ExecService: get_execution_details(execution_id)
activate ExecService
ExecService ->> BEClient: get_execution_details(execution_id)
activate BEClient
BEClient ->> Backend: GET /api/v1/notifications/executions/{id}
Backend -->> BEClient: Return execution JSON payload
BEClient -->> ExecService: Map to ExecutionResponse DTO
deactivate BEClient
ExecService -->> Service: Return Domain Models (Execution, FailureSummary)
deactivate ExecService

Service ->> Service: _determine_template(status)
Note right of Service: Map status to template file\n(e.g., COMPLETED -> success.html)

Service ->> TempService: render_template(template_name, context)
activate TempService
Note over TempService: Jinja2 renders email HTML\n(combines base.html & child template)
TempService -->> Service: Return Rendered HTML String
deactivate TempService

alt Attachments Enabled (and execution failed/partial)
    Service ->> AttachService: generate_attachments(execution, failures)
    activate AttachService
    Note over AttachService: Generates PDF/CSV/HTML files\nin temp storage
    AttachService -->> Service: Return List of Attachments
    deactivate AttachService
end

Service ->> EmailService: send_email(recipients, subject, html_body, attachments)
activate EmailService
EmailService ->> SMTP: Connect & Authenticate (TLS)
SMTP -->> EmailService: Connection OK
EmailService ->> SMTP: Send MIME Message
SMTP -->> EmailService: Success
EmailService -->> Service: Email Delivered Status (True)
deactivate EmailService

alt Attachments Were Generated
    Service ->> AttachService: cleanup_temp_files()
    activate AttachService
    Note over AttachService: Remove temporary files\nfrom local disk
    AttachService -->> Service: Cleanup Complete
    deactivate AttachService
end

Service ->> Service: Log & Persist Notification Audit Record
deactivate Service
deactivate Controller
```

---

## Secondary Workflow: Retrying a Failed Notification

This workflow details what occurs when a user triggers a manual retry for a notification delivery that previously failed.

```mermaid
sequence-diagram
autonumber
actor Admin
participant Controller as NotificationController
participant Service as NotificationService
participant DB as Notification DB/Store
participant EmailService as EmailService
participant SMTP as SMTP Server/Gateway

Admin ->> Controller: POST /api/v1/notify/{notification_id}/retry
Controller -->> Admin: 202 Accepted (retry started)

activate Controller
Controller ->> Service: retry_notification(notification_id)
activate Service

Service ->> DB: get_notification_by_id(notification_id)
DB -->> Service: Return Notification Record (Status: FAILED, RetryCount: 1)

alt Retry count >= Max Retries (e.g. 3)
    Service -->> Controller: Raise MaxRetriesExceededError
    Note over Controller: Returns 400 Bad Request
else Retry count < Max Retries
    Service ->> Service: Increment retry count
    Service ->> EmailService: send_email(...)
    activate EmailService
    EmailService ->> SMTP: Attempt SMTP Dispatch
    SMTP -->> EmailService: Return Status
    EmailService -->> Service: Return Delivery Status
    deactivate EmailService
    
    Service ->> DB: Update Notification Status (SENT or FAILED)
end

deactivate Service
deactivate Controller
```

---

## Fault Tolerance: Backend API Failure

This diagram shows how the system handles communication errors gracefully.

```mermaid
sequence-diagram
autonumber
participant Controller as NotificationController
participant Service as NotificationService
participant BEClient as BackendClient
participant SMTP as SMTP Server/Gateway

Controller ->> Service: process_notification(execution_id)
activate Service
Service ->> BEClient: get_execution_details(execution_id)
activate BEClient

alt Connection Timeout / Host Unreachable
    BEClient -->> Service: Raise BackendTimeoutError / BackendConnectionError
else API Returns 404 / 500
    BEClient -->> Service: Raise BackendClientError (404/500 status)
end
deactivate BEClient

Service ->> Service: Handle error, update state
Service -->> Controller: Propagate Exception
deactivate Service
Controller -->> SMTP: (No email is dispatched)
Note over Controller: Returns appropriate status code\n(404 for Not Found, 503 for Connection Error)
```
