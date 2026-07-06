# TestMate Notification Service — API Contract

This document details the REST API endpoints, schemas, headers, authentication mechanisms, and expected response codes for the TestMate Notification Service.

## Base URL

In development, the service runs locally on port `8000`:
```
http://localhost:8000/api/v1
```

---

## Authentication

Requests from external services to the Notification Service endpoints must include a Bearer token in the `Authorization` header:

```http
Authorization: Bearer <service-to-service-token>
```

The validation token is configured via the environment variable `BACKEND_BEARER_TOKEN` (or matching internal token configurations).

---

## Endpoint Details

### 1. Trigger Notification
Triggers a notification pipeline execution for a completed test run.

* **URL**: `/notify/{execution_id}`
* **Method**: `POST`
* **Path Parameters**:
  * `execution_id` (UUID): Unique identifier of the test execution.
* **Headers**:
  * `Content-Type: application/json`
* **Request Body**:
  ```json
  {
    "priority": "normal",
    "include_attachments": true,
    "custom_message": "Please review this build immediately, critical test cases were executed."
  }
  ```
  * *`priority`*: Optional string. Allowed values: `"low"`, `"normal"`, `"high"`. Default is `"normal"`.
  * *`include_attachments`*: Optional boolean. Default is `true`.
  * *`custom_message`*: Optional string (nullable). Default is `null`.

* **Response (Success)**: `202 Accepted`
  * Sent immediately after validation checks pass and async execution begins.
  ```json
  {
    "notification_id": "402e8400-e29b-41d4-a716-446655440001",
    "status": "PENDING",
    "message": "Notification process accepted and queued."
  }
  ```

* **Responses (Errors)**:
  * `400 Bad Request`: Payload validation error (e.g. invalid UUID format).
  * `401 Unauthorized`: Missing or invalid Bearer token.
  * `404 Not Found`: Execution ID does not exist on the TestMate Backend.
  * `503 Service Unavailable`: Backend API or downstream email gateway is unreachable.

---

### 2. Check Notification Status
Queries the delivery status of a previously triggered notification.

* **URL**: `/notify/{notification_id}/status`
* **Method**: `GET`
* **Path Parameters**:
  * `notification_id` (UUID): Unique identifier of the notification record.
* **Response (Success)**: `200 OK`
  ```json
  {
    "id": "402e8400-e29b-41d4-a716-446655440001",
    "execution_id": "550e8400-e29b-41d4-a716-446655440000",
    "recipient": "dev-team@company.com",
    "channel": "EMAIL",
    "status": "SENT",
    "retry_count": 0,
    "last_attempt_at": "2026-06-15T17:00:05.123Z",
    "error_message": null,
    "created_at": "2026-06-15T17:00:03.951Z",
    "updated_at": "2026-06-15T17:00:05.123Z"
  }
  ```

* **Responses (Errors)**:
  * `401 Unauthorized`: Missing or invalid auth headers.
  * `404 Not Found`: Notification ID does not exist.

---

### 3. Retry Failed Notification
Triggers a manual retry execution for a failed notification status.

* **URL**: `/notify/{notification_id}/retry`
* **Method**: `POST`
* **Path Parameters**:
  * `notification_id` (UUID): Unique identifier of the failed notification record.
* **Response (Success)**: `202 Accepted`
  ```json
  {
    "notification_id": "402e8400-e29b-41d4-a716-446655440001",
    "status": "PENDING",
    "message": "Retry request accepted and queued."
  }
  ```

* **Responses (Errors)**:
  * `400 Bad Request`: Notification is not in a failed state or has already reached maximum allowable retries.
  * `401 Unauthorized`: Missing or invalid auth headers.
  * `404 Not Found`: Notification ID does not exist.

---

### 4. Health Check
Internal endpoint for infrastructure orchestration, load balancers, and Kubernetes liveness/readiness probes.

* **URL**: `/health`
* **Method**: `GET`
* **Response**: `200 OK`
  ```json
  {
    "status": "healthy",
    "timestamp": "2026-06-15T22:50:00Z",
    "version": "0.1.0",
    "checks": {
      "backend_api": "connected",
      "smtp_gateway": "connected"
    }
  }
  ```
  *(If dependencies fail, status returns `"unhealthy"` or `"degraded"` with a status code of `503`).*
