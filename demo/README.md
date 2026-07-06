# TestMate Notification Service — Demo Mode

This folder contains a self-contained demonstration environment for simulating backend responses and running the complete notification pipeline.

It allows you to exercise and test the entire flow (fetching execution data, generating AI summaries, rendering templates, compiling attachments, and sending SMTP emails) locally, without depending on external backend APIs.

## Project Structure

```
demo/
├── demo_execution.py      # Simulates the execution summary database response
├── demo_notification.py   # Patches the service boundaries and runs the pipeline
├── dummy_report.pdf       # Mock execution PDF report attachment
├── dummy_execution_log.txt# Mock execution raw logs attachment
├── dummy_screenshot.png   # Mock failure screenshot PNG attachment
└── README.md              # This instruction guide
```

## Setup & Running the Demo

### 1. Configure the Environment
Ensure your `.env` file at the project root is properly configured with your SMTP (e.g., Gmail App Password) settings and contains a `DEMO_RECIPIENT_EMAIL` variable:

```env
# .env file
DEMO_RECIPIENT_EMAIL=your-recipient-email@example.com

# SMTP Details
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-gmail@gmail.com
SMTP_PASSWORD=your-google-app-password
SMTP_USE_TLS=True
SMTP_FROM=your-gmail@gmail.com
SMTP_FROM_NAME=TestMate Local Tester

# Gemini AI (Optional)
GEMINI_ENABLED=True
GEMINI_API_KEY=your-gemini-api-key
```

### 2. Run the Demo
Execute the demo script directly using:

```bash
python3 demo/demo_notification.py
```

### What Happens when Executed
1. The script loads your local environment settings.
2. It initializes the production `NotificationService` container using the app's Dependency Injection system.
3. It patches the `ExecutionService` to supply the structured **ICICI Banking Portal** execution summary.
4. It patches the `AttachmentService` to copy mock report, log, and screenshot assets to the local `temp/` folder.
5. It runs the full orchestrator:
   * Translates status and builds email subjects.
   * Generates a real executive AI summary using Gemini (if configured).
   * Renders the production HTML email.
   * Connects to your configured SMTP server.
   * Sends the multipart email containing attachments to your `DEMO_RECIPIENT_EMAIL`.
   * Cleans up all temporary folder directories from disk.
