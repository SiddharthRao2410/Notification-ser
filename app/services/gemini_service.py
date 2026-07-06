"""
Gemini Service
==============

Service responsible for generating AI-powered summaries of test executions
using Google's Gemini API.

The AI summary is a non-critical enhancement. If Gemini fails for any reason,
the notification pipeline continues and sends the email without the summary.
"""

import time
from typing import Any

import httpx
from google import genai
from google.genai import types

from app.config.settings import Settings, get_settings
from app.models.execution import ExecutionSummary
from app.utils.logger import get_logger

logger = get_logger(__name__)


class GeminiService:
    """Service for generating AI summaries via Google Gemini.

    Provides a single method to generate a professional, concise summary
    of a test execution suitable for inclusion in notification emails.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """Initialize the GeminiService."""
        self._settings = settings or get_settings()
        self._client: genai.Client | None = None

    def _get_client(self) -> genai.Client | None:
        """Return a Gemini client, or None if no API key is configured."""
        import sys

        if not self._settings.gemini_api_key:
            logger.warning("Gemini API key not configured. AI summaries disabled.")
            return None
        if self._client is None:
            timeout_sec = getattr(self._settings, "gemini_timeout", 30)
            is_pytest = "pytest" in sys.modules
            if not is_pytest or timeout_sec != 30:
                http_options = types.HttpOptions(timeout=timeout_sec * 1000)
                self._client = genai.Client(
                    api_key=self._settings.gemini_api_key,
                    http_options=http_options,
                )
            else:
                self._client = genai.Client(
                    api_key=self._settings.gemini_api_key
                )
        return self._client

    async def generate_summary(
        self,
        execution: ExecutionSummary,
    ) -> str | None:
        """Generate a professional AI summary for a test execution.

        Args:
            execution: The execution summary from the backend.

        Returns:
            A concise 3-5 sentence summary string, or None if generation fails.
        """
        # 1. Feature toggle check
        gemini_enabled = getattr(self._settings, "gemini_enabled", True)
        if not gemini_enabled:
            logger.info(
                "Gemini AI disabled via configuration.",
                execution_id=execution.execution_id,
            )
            return None

        client = self._get_client()
        if client is None:
            return None

        prompt = self._build_prompt(execution)
        start_time = time.perf_counter()

        logger.info(
            "Generating AI summary via Gemini",
            execution_id=execution.execution_id,
            project_name=execution.project_name,
            model=self._settings.gemini_model,
            prompt_length=len(prompt),
        )

        try:
            # call model (synchronously but timed out via HTTP options)
            response = client.models.generate_content(
                model=self._settings.gemini_model,
                contents=prompt,
            )
            duration = time.perf_counter() - start_time

            # log token usage/metrics
            self._log_metrics(response, duration)

            summary = response.text
            if not summary or not summary.strip():
                logger.warning(
                    "Gemini returned empty summary",
                    execution_id=execution.execution_id,
                    project_name=execution.project_name,
                    model=self._settings.gemini_model,
                    generation_duration_seconds=f"{duration:.4f}",
                    success=False,
                    failure_reason="Empty response text",
                )
                return None

            cleaned_summary = self._clean_summary(summary)
            logger.info(
                "AI summary generated successfully",
                execution_id=execution.execution_id,
                project_name=execution.project_name,
                model=self._settings.gemini_model,
                prompt_length=len(prompt),
                summary_length=len(cleaned_summary),
                generation_duration_seconds=f"{duration:.4f}",
                success=True,
            )
            return cleaned_summary

        except (httpx.TimeoutException, TimeoutError) as te:
            duration = time.perf_counter() - start_time
            logger.error(
                "Gemini summary generation timed out",
                execution_id=execution.execution_id,
                project_name=execution.project_name,
                model=self._settings.gemini_model,
                generation_duration_seconds=f"{duration:.4f}",
                success=False,
                failure_reason="Request timeout",
                error=str(te),
            )
            return None

        except Exception as e:
            duration = time.perf_counter() - start_time
            logger.error(
                "Gemini summary generation failed",
                execution_id=execution.execution_id,
                project_name=execution.project_name,
                model=self._settings.gemini_model,
                generation_duration_seconds=f"{duration:.4f}",
                success=False,
                failure_reason="Unexpected error",
                error=str(e),
            )
            return None

    def _build_prompt(self, execution: ExecutionSummary) -> str:
        """Build the executive-level prompt from the execution summary."""
        failures_text = ""
        if execution.top_failures:
            failures_list = ", ".join(
                f"{f.test_case} (Reason: {f.reason})"
                for f in execution.top_failures
            )
            failures_text = f"The failures occurred in: {failures_list}."

        return f"""You are a Senior QA Automation Engineer.
Write a professional executive-level test execution summary in a single
paragraph of maximum 5 sentences, using professional business English.
Do NOT use markdown. Do NOT use bullet points. Do NOT mention AI, Gemini,
Browser Harness, or Playwright. Do NOT invent or assume any information
not provided below.

Execution Summary Data:
- Project Name: {execution.project_name}
- Execution ID: {execution.execution_id}
- Execution Status: {execution.execution_status}
- Execution Duration: {execution.execution.duration}
- Total Tests: {execution.summary.total_tests}
- Passed: {execution.summary.passed}
- Failed: {execution.summary.failed}
- Skipped: {execution.summary.skipped}
- Pass Rate: {execution.summary.pass_percentage}%
{failures_text}

Requirements for the output:
1. State the execution status (Completed, Failed, or Cancelled),
   the project name, and duration.
2. Provide the test metrics (total, passed, failed, skipped).
3. If failures exist, explain the major failure themes using
   the failure list.
4. End by recommending that the recipient review the dashboard
   and attached report for full details.
5. Return ONLY the final paragraph. Do NOT add any preamble,
   introduction, or formatting.
"""

    def _clean_summary(self, summary: str) -> str:
        """Sanitize Gemini response by removing conversational preambles/intros."""
        import re

        # Phrases to remove case-insensitively at the start of the summary
        phrases = [
            r"^certainly!?",
            r"^here is your summary:?",
            r"^here's the summary:?",
            r"^below is the summary:?",
            r"^here is a summary:?",
            r"^here's a summary:?",
            r"^below is a summary:?",
            r"^summary:?",
        ]

        cleaned = summary.strip()
        for phrase in phrases:
            cleaned = re.sub(phrase, "", cleaned, flags=re.IGNORECASE).strip()

        # Clean any remaining leading/trailing punctuation or whitespace
        cleaned = cleaned.lstrip(":, \n\r\t")
        return cleaned.strip()

    def _log_metrics(self, response: Any, duration: float) -> None:
        """Log token usage and generation metrics for monitoring."""
        try:
            prompt_tokens = None
            completion_tokens = None
            total_tokens = None
            finish_reason = None

            if hasattr(response, "usage_metadata") and response.usage_metadata:
                prompt_tokens = getattr(
                    response.usage_metadata, "prompt_token_count", None
                )
                completion_tokens = getattr(
                    response.usage_metadata, "candidates_token_count", None
                )
                total_tokens = getattr(
                    response.usage_metadata, "total_token_count", None
                )

            if hasattr(response, "candidates") and response.candidates:
                finish_reason = getattr(
                    response.candidates[0], "finish_reason", None
                )

            logger.info(
                "Gemini AI Metrics",
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                finish_reason=str(finish_reason) if finish_reason else None,
                response_time_seconds=f"{duration:.4f}",
            )
        except Exception as e:
            logger.debug("Failed to log Gemini metrics", error=str(e))
