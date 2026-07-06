# ruff: noqa: E402, T201
import asyncio
import os
import sys
import shutil
from pathlib import Path
from dotenv import load_dotenv

# Load env variables from root .env file
load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

# Add project root to sys.path to resolve imports correctly
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config.settings import get_settings
from app.utils.logger import get_logger, setup_logging

logger = get_logger("demo_notification")

# ── Imports for patching ─────────────────────────────────────────────
from app.core.dependencies import get_notification_service
from app.services.attachment_service import AttachmentService, EmailAttachment, get_attachment_type
from app.services.execution_service import ExecutionService
from demo.demo_execution import get_demo_execution

# ── Patched Methods ──────────────────────────────────────────────────

async def mock_get_execution(self, execution_id: str):
    """Simulate fetching execution summary from the backend database."""
    logger.info("Demo Mode: Simulating Execution retrieval from backend")
    logger.info("Execution Loaded", execution_id=execution_id)
    return get_demo_execution()


async def mock_generate_attachments(self, execution) -> list:
    """Prepare dummy attachments locally and copy to the temp directory."""
    logger.info("Demo Mode: Preparing attachments locally")

    # Target temp folder: temp/{executionId}/
    temp_dir = Path(self._settings.temp_directory) / execution.execution_id
    temp_dir.mkdir(parents=True, exist_ok=True)

    src_dest_pairs = [
        ("dummy_report.pdf", "Automation_Report.pdf", "PDF", "application/pdf"),
        ("dummy_execution_log.txt", "Execution_Log.txt", "LOG", "text/plain"),
        ("dummy_screenshot.png", "Failure_Screenshot.png", "PNG", "image/png")
    ]

    attachments = []
    demo_dir = Path(__file__).parent

    for src_name, dest_name, file_type_str, mime_type in src_dest_pairs:
        src_path = demo_dir / src_name
        dest_path = temp_dir / dest_name

        if not src_path.exists():
            # If the dummy file does not exist, create a mock representation
            logger.warning(f"Demo file {src_name} not found. Creating placeholder.")
            src_path.write_text(f"Placeholder content for {src_name}")

        shutil.copy(src_path, dest_path)

        attachments.append(EmailAttachment(
            filename=dest_name,
            file_type=get_attachment_type(file_type_str),
            mime_type=mime_type,
            file_size_bytes=dest_path.stat().st_size,
            file_path=str(dest_path),
            description=f"Demo {dest_name}",
            download_link_only=False,
            download_url=None
        ))

    logger.info("Attachments Prepared", count=len(attachments))
    return attachments


# Apply Monkeypatches
ExecutionService.get_execution = mock_get_execution
AttachmentService.generate_attachments = mock_generate_attachments


# ── Run Script ───────────────────────────────────────────────────────

async def run_demo():
    print("=========================================================")
    print("             TestMate Notification Demo Mode             ")
    print("=========================================================")

    setup_logging()
    settings = get_settings()

    # Validate recipient email configuration
    demo_email = os.getenv("DEMO_RECIPIENT_EMAIL")
    if not demo_email:
        print("\n[ERROR] DEMO_RECIPIENT_EMAIL is not set in your .env file!")
        print("Please add DEMO_RECIPIENT_EMAIL=your-email@example.com to your .env file.")
        sys.exit(1)

    print("Loading environment...")
    print(f"Recipient: {demo_email}")
    print(f"SMTP Host: {settings.smtp_host}:{settings.smtp_port}")
    print(f"SMTP From: {settings.smtp_from_name} <{settings.smtp_from}>")
    print(f"Gemini Enabled: {settings.gemini_enabled}")
    if settings.gemini_enabled:
        print(f"Gemini Model: {settings.gemini_model}")

    print("\n---------------------------------------------------------")
    print("Demo Started")
    print("---------------------------------------------------------")

    service = get_notification_service()

    try:
        response = await service.process_notification("TM-1001")
        print("---------------------------------------------------------")
        print("Demo Completed")
        print("---------------------------------------------------------")
        print("\nResults:")
        print(f"  Success: {response.success}")
        print(f"  Request ID: {response.request_id}")
        print(f"  Execution ID: {response.execution_id}")
        print(f"  Status Message: {response.message}")
        print("=========================================================")
    except Exception as e:
        print(f"\n[CRITICAL ERROR] Demo pipeline failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(run_demo())
