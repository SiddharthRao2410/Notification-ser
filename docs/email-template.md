# TestMate Notification Service — Email Templates Guide

This document covers template inheritance structure, blocks definition, context variables mappings, and responsive design guidelines for email notification templates.

## Engine Setup

The notification system uses **Jinja2** to compile templates. Templates reside in:
```
app/templates/
```

Settings like auto-escaping (HTML context), block trimming, and layout cache are configured in `TemplateService` (`app/services/template_service.py`).

---

## Layout Structure (Template Inheritance)

To prevent duplicate HTML boilerplate across layout structures, templates implement Jinja2 template inheritance.

```
                  +--------------------------------+
                  |           base.html            |
                  | (Boilerplate structure, CSS,   |
                  |  logo, outer margins, footer)  |
                  +--------------------------------+
                                  |
            +---------------------+---------------------+
            |                     |                     |
   +-----------------+   +-----------------+   +-----------------+
   |  success.html   |   |  failure.html   |   |  cancelled.html |
   | (Green banner,  |   | (Red banner,    |   | (Grey banner,   |
   |  success details|   |  error list)    |   |  cancel details)|
   +-----------------+   +-----------------+   +-----------------+
```

### Main Layout (`base.html`)
Defines the main skeleton frame. It expects specific blocks to be overridden by child templates:

1. `{% block title %}{% endblock %}`: Injects a dynamic page title within `<title>` tags.
2. `{% block head_extra %}{% endblock %}`: Custom head comments, style blocks, or fonts.
3. `{% block header_background %}{% endblock %}`: Linear background gradients or styling colors.
4. `{% block header_content %}{% endblock %}`: Custom banner heading elements.
5. `{% block content %}{% endblock %}`: Core notification information elements.

---

## Template Context Reference

The rendering engine expects the following context variable mapping depending on the template selected:

### Common Context Variables (Shared by all templates)
* `project_name` (str): Name of the parent project.
* `company_logo_url` (str): Remote asset URL to the corporate logo.
* `current_year` (int/str): Dynamic year shown in copyright block.
* `recipient_name` (str): Recipient display name.
* `dashboard_url` (str): Navigation URL redirection targets.

### Success Context (`success.html`)
* `total_test_cases` (int): Total test runs.
* `passed` (int): Passed cases count.
* `failed` (int): Failed cases count.
* `skipped` (int): Skipped cases count.
* `duration` (str): Execution runtime duration text (e.g. `"5m 25s"`).
* `environment` (str): Deployment execution namespace.
* `browser` (str): Browser client run category.
* `triggered_by` (str): Execution instigator username.

### Failure Context (`failure.html` & `partial_success.html`)
* All fields in Success Context above, plus:
* `pass_rate` (str): Pass-rate percentage formatting (e.g., `"87.5%"`).
* `failure_summaries` (list[dict/FailureSummary]): List of error entries containing:
  * `test_case_name` (str): FAILED test target name.
  * `module_name` (str): Source testing package code path.
  * `severity` (str): Flag denoting critical nature (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`).
  * `step_number` (int): Numeric step ID where execution broke.
  * `error_message` (str): Raw execution trace string.

### Cancelled Context (`cancelled.html`)
* All fields in Success Context, plus:
* `cancelled_by` (str): User identifier who cancelled the execution run.

---

## Styling Guidelines (Email Compatibility)

Emails are styled inline to maintain compatibility across popular mail user agents (Gmail, Microsoft Outlook, Apple Mail).

* **Typography**: Segoe UI, Arial, and Sans-Serif system fonts fallback are standard.
* **Layouts**: Table-based layouts are implemented with explicit `role="presentation"` attributes to enforce structural scaling across client viewers.
* **Colors & Gradients**: Sleek linear-gradients are defined inline:
  * *Success Banner*: `linear-gradient(135deg, #10b981, #059669)`
  * *Failure Banner*: `linear-gradient(135deg, #ef4444, #dc2626)`
  * *Partial Banner*: `linear-gradient(135deg, #f59e0b, #d97706)`
  * *Cancelled Banner*: `linear-gradient(135deg, #6b7280, #4b5563)`
