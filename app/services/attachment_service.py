"""
Attachment Service
==================

Service responsible for downloading and managing email attachments.
"""

import asyncio
import shutil
from pathlib import Path
from typing import Any

import httpx
from pydantic import Field

from app.config.settings import Settings, get_settings
from app.constants.attachment_constants import UNSAFE_EXTENSIONS, UNSAFE_MIMES
from app.models.attachment import Attachment, AttachmentType
from app.models.execution import ExecutionSummary
from app.utils.logger import get_logger

logger = get_logger(__name__)


class EmailAttachment(Attachment):
    """Strongly typed attachment object containing metadata for email delivery."""

    download_link_only: bool = Field(
        default=False,
        description="Indicates if this attachment is only available via a download link"
    )
    download_url: str | None = Field(
        default=None,
        description="The download URL for this attachment"
    )


def get_attachment_type(name: str) -> AttachmentType:
    """Safely return the AttachmentType enum member, or fall back to LOG/HTML if not found."""
    name_upper = name.upper()
    try:
        return AttachmentType(name_upper)
    except ValueError:
        # Fallbacks for types not in the local enum
        if name_upper == "VIDEO":
            return AttachmentType.HTML
        if name_upper == "TRACE":
            return AttachmentType.LOG
        return AttachmentType.LOG


def get_report_link(report: Any, *keys: str) -> str | None:
    """Extract a report link dynamically by name from the report object."""
    for key in keys:
        val = getattr(report, key, None)
        if val:
            return str(val)
    if hasattr(report, "model_extra") and report.model_extra:
        for key in keys:
            if key in report.model_extra and report.model_extra[key]:
                return str(report.model_extra[key])
    return None


def is_safe_file(filename: str) -> bool:
    """Return True if the filename has a safe extension."""
    suffix = Path(filename).suffix.lower()
    return suffix not in UNSAFE_EXTENSIONS


class AttachmentService:
    """Service for downloading email attachments.

    Downloads execution reports and logs from the backend API to local disk.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """Initialize the AttachmentService."""
        self._settings = settings or get_settings()
        self._temp_dir = Path(self._settings.temp_directory)
        self._temp_dir.mkdir(parents=True, exist_ok=True)

    async def generate_attachments(
        self,
        execution: ExecutionSummary,
    ) -> list[Attachment]:
        """Download all applicable attachments for an execution run.

        Uses the report URLs from the execution summary to download:
            1. PDF Report
            2. Logs ZIP
            3. Screenshots ZIP
            4. Videos
            5. Playwright traces

        Retries failed downloads concurrently and respects timeouts.
        Validates safety of file types, MIME types, and file sizes.
        """
        logger.info(
            "Generating attachments for execution",
            execution_id=execution.execution_id,
        )

        attachments: list[Attachment] = []
        headers: dict[str, str] = {}
        if self._settings.backend_token:
            headers["Authorization"] = f"Bearer {self._settings.backend_token}"

        # 1. Build targets dynamically
        targets = self._build_targets(execution)

        if not targets:
            logger.info(
                "No attachment URLs found in execution summary",
                execution_id=execution.execution_id,
            )
            return []

        # Prepare local directory under temp/{executionId}/
        local_dir = self._temp_dir / execution.execution_id
        local_dir.mkdir(parents=True, exist_ok=True)

        timeout_val = httpx.Timeout(float(self._settings.backend_request_timeout))

        # structured metrics trackers
        files_downloaded = 0
        files_attached = 0
        files_link_only = 0
        files_failed = 0
        total_download_size = 0

        # 2. Download attachments concurrently using asyncio.gather()
        async with httpx.AsyncClient(headers=headers) as client:
            tasks = [
                self._download_attachment(
                    client,
                    target,
                    local_dir,
                    timeout_val,
                    execution.execution_id,
                )
                for target in targets
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        for res in results:
            if isinstance(res, Exception):
                logger.error(
                    "Download task raised exception",
                    error=str(res),
                    execution_id=execution.execution_id,
                )
                files_failed += 1
            elif isinstance(res, tuple):
                att, size_downloaded, is_failed = res
                if is_failed or att is None:
                    files_failed += 1
                else:
                    attachments.append(att)
                    if isinstance(att, EmailAttachment) and att.download_link_only:
                        files_link_only += 1
                    else:
                        files_attached += 1
                    if size_downloaded > 0:
                        files_downloaded += 1
                        total_download_size += size_downloaded
            else:
                files_failed += 1

        # structured metrics logging
        logger.info(
            "Attachments generation completed",
            execution_id=execution.execution_id,
            files_downloaded=files_downloaded,
            files_attached=files_attached,
            files_link_only=files_link_only,
            files_failed=files_failed,
            total_download_size=total_download_size,
        )

        return attachments

    async def cleanup_temp_files(self) -> None:
        """Remove temporary attachment files to clean up disk space."""
        logger.info("Cleaning up temporary attachment files")
        try:
            if self._temp_dir.exists() and self._temp_dir.is_dir():
                for item in self._temp_dir.iterdir():
                    if item.is_file():
                        item.unlink()
                    elif item.is_dir():
                        shutil.rmtree(item)
                logger.info("Temporary attachment directory cleaned successfully")
        except Exception as e:
            logger.error(
                "Failed to clean temporary directory", error=str(e)
            )

    async def cleanup_execution(self, execution_id: str) -> None:
        """Remove only the specified execution's temporary folder."""
        logger.info(
            "Cleaning up temporary folder for execution",
            execution_id=execution_id,
        )
        temp_dir = self._temp_dir / execution_id
        try:
            if temp_dir.exists() and temp_dir.is_dir():
                shutil.rmtree(temp_dir)
                logger.info(
                    "Successfully cleaned execution temp folder",
                    execution_id=execution_id,
                )
        except Exception as e:
            logger.error(
                "Failed to clean execution temp folder",
                execution_id=execution_id,
                error=str(e),
            )

    # ── Private Helper Methods ───────────────────────────────────────

    def _build_targets(self, execution: ExecutionSummary) -> list[dict[str, Any]]:
        """Build the target list of attachments to process."""
        targets: list[dict[str, Any]] = []

        if execution.report.report_url:
            targets.append({
                "type": get_attachment_type("PDF"),
                "filename": f"execution_report_{execution.execution_id}.pdf",
                "url": execution.report.report_url,
                "mime": "application/pdf",
                "description": "PDF execution report"
            })

        if execution.report.logs_url:
            targets.append({
                "type": get_attachment_type("LOG"),
                "filename": f"execution_logs_{execution.execution_id}.zip",
                "url": execution.report.logs_url,
                "mime": "application/zip",
                "description": "Execution logs archive"
            })

        if execution.report.screenshots_url:
            targets.append({
                "type": get_attachment_type("PNG"),
                "filename": f"execution_screenshots_{execution.execution_id}.zip",
                "url": execution.report.screenshots_url,
                "mime": "application/zip",
                "description": "Screenshots of test run"
            })

        video_url = get_report_link(execution.report, "video_url", "videoUrl", "video")
        if video_url:
            targets.append({
                "type": get_attachment_type("VIDEO"),
                "filename": f"execution_video_{execution.execution_id}.mp4",
                "url": video_url,
                "mime": "video/mp4",
                "description": "Execution video recording"
            })

        trace_url = get_report_link(execution.report, "trace_url", "traceUrl", "trace")
        if trace_url:
            targets.append({
                "type": get_attachment_type("TRACE"),
                "filename": f"execution_trace_{execution.execution_id}.zip",
                "url": trace_url,
                "mime": "application/zip",
                "description": "Playwright trace archive"
            })

        return targets

    async def _download_attachment(
        self,
        client: httpx.AsyncClient,
        target: dict[str, Any],
        local_dir: Path,
        timeout: httpx.Timeout,
        execution_id: str,
    ) -> tuple[Attachment | None, int, bool]:
        """Download and validate a single attachment target.

        Returns:
            A tuple of (Attachment or None, downloaded size in bytes, is_failed boolean).
        """
        filename = target["filename"]
        url = target["url"]

        # Validate file extension (both target filename and URL path)
        # and configured MIME type safety before downloading
        from urllib.parse import urlparse
        url_path = urlparse(url).path
        is_valid_att = self._validate_attachment(filename, target["mime"], 0, 1)
        if not is_valid_att or not is_safe_file(url_path):
            logger.warning(
                "Rejected unsafe configured target file properties or URL extension",
                filename=filename,
                url=url,
                mime=target["mime"],
                execution_id=execution_id,
            )
            return None, 0, True

        retries = getattr(self._settings, "backend_retry_count", 3) or 3
        limit_mb = getattr(self._settings, "max_attachment_size_mb", 25) or 25
        max_bytes = limit_mb * 1024 * 1024

        # Perform HEAD request before downloading large files
        head_response = None
        try:
            for attempt in range(1, retries + 1):
                try:
                    resp = await client.head(url, timeout=timeout)
                    if resp.status_code == 200:
                        head_response = resp
                        break
                except Exception as e:
                    logger.debug(
                        "HEAD request failed",
                        url=url,
                        attempt=attempt,
                        error=str(e),
                    )
                if attempt < retries:
                    await asyncio.sleep(1.0 * attempt)
        except Exception as e:
            logger.debug("Failed to perform HEAD request", url=url, error=str(e))

        if head_response:
            # Validate MIME type from HEAD response headers
            ct = head_response.headers.get("content-type", "")
            mime = ct.split(";")[0].strip().lower()
            if mime in UNSAFE_MIMES:
                logger.warning(
                    "Rejected unsafe MIME type from HEAD response",
                    filename=filename,
                    mime_type=mime,
                    execution_id=execution_id,
                )
                return None, 0, True

            # Check Content-Length from HEAD response headers
            cl_str = head_response.headers.get("content-length")
            if cl_str:
                try:
                    cl = int(cl_str)
                    if cl > max_bytes:
                        logger.warning(
                            "Content-Length exceeds limit (HEAD). Skipping download.",
                            filename=filename,
                            size_bytes=cl,
                            limit_bytes=max_bytes,
                            execution_id=execution_id,
                        )
                        att = self._create_attachment(
                            target,
                            cl,
                            None,
                            download_link_only=True,
                        )
                        return att, 0, False
                except ValueError:
                    pass

        # Perform GET download request
        content: bytes | None = None
        get_response = None
        for attempt in range(1, retries + 1):
            try:
                resp = await client.get(url, timeout=timeout)
                if resp.status_code == 200:
                    content = resp.content
                    get_response = resp
                    break
                logger.warning(
                    "GET request failed with status code",
                    filename=filename,
                    status_code=resp.status_code,
                    attempt=attempt,
                    execution_id=execution_id,
                )
            except Exception as e:
                logger.warning(
                    "GET request attempt failed",
                    filename=filename,
                    attempt=attempt,
                    error=str(e),
                    execution_id=execution_id,
                )
            if attempt < retries:
                await asyncio.sleep(1.0 * attempt)

        if content is None:
            logger.error(
                "Failed to download attachment after all retries.",
                filename=filename,
                execution_id=execution_id,
            )
            return None, 0, True

        # Validate MIME type from GET response headers
        if get_response:
            ct = get_response.headers.get("content-type", "")
            mime = ct.split(";")[0].strip().lower()
            if mime in UNSAFE_MIMES:
                logger.warning(
                    "Rejected unsafe MIME type from GET response",
                    filename=filename,
                    mime_type=mime,
                    execution_id=execution_id,
                )
                return None, 0, True

        size = len(content)
        # Validate attachment size
        if not self._validate_attachment(filename, target["mime"], size, max_bytes):
            logger.warning(
                "Downloaded content exceeds size limit. Presenting as download link only.",
                filename=filename,
                size_bytes=size,
                limit_bytes=max_bytes,
                execution_id=execution_id,
            )
            att = self._create_attachment(
                target,
                size,
                None,
                download_link_only=True,
            )
            return att, size, False

        local_path = local_dir / filename
        try:
            self._save_attachment(local_path, content)
            att = self._create_attachment(
                target,
                size,
                local_path,
                download_link_only=False,
            )
            return att, size, False
        except Exception as ex:
            logger.error(
                "Failed to save attachment to disk. Presenting as link only.",
                filename=filename,
                error=str(ex),
                execution_id=execution_id,
            )
            att = self._create_attachment(
                target,
                size,
                None,
                download_link_only=True,
            )
            return att, size, False

    def _validate_attachment(
        self, filename: str, mime_type: str, content_size: int, limit_bytes: int
    ) -> bool:
        """Validate safety and size of the attachment."""
        if not is_safe_file(filename):
            return False
        if mime_type.lower() in UNSAFE_MIMES:
            return False
        # If size is passed as 0, skip size validation (used during initial file property checks)
        return not (content_size > 0 and content_size > limit_bytes)

    def _save_attachment(self, local_path: Path, content: bytes) -> None:
        """Write content bytes to the specified local path."""
        with local_path.open("wb") as f:
            f.write(content)

    def _create_attachment(
        self,
        target: dict[str, Any],
        size: int,
        local_path: Path | None,
        download_link_only: bool,
    ) -> EmailAttachment:
        """Construct a strongly typed EmailAttachment object."""
        return EmailAttachment(
            filename=target["filename"],
            file_type=target["type"],
            mime_type=target["mime"],
            file_size_bytes=size,
            file_path=str(local_path) if local_path else None,
            description=target["description"],
            download_link_only=download_link_only,
            download_url=target["url"] if download_link_only else None,
        )
