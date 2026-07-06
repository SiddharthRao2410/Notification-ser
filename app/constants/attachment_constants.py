"""
Attachment Constants
====================

Defines constants for attachment processing and safety validation.
"""

UNSAFE_EXTENSIONS = {
    ".exe", ".bat", ".sh", ".cmd", ".msi", ".vbs", ".js", ".scr", ".pif", ".cpl", ".jar", ".com"
}

UNSAFE_MIMES = {
    "application/x-msdownload",
    "application/x-sh",
    "application/x-bat",
    "application/javascript",
    "text/javascript",
    "application/x-javascript",
    "application/x-msi",
}
