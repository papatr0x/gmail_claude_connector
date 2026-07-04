# Gmail Claude Connector (MCP Server)

This project is a Model Context Protocol (MCP) server that allows Claude (or any other MCP client) to interact with your Gmail account. It provides tools for searching, reading, sending, and managing emails and drafts.

## Features

- **Search Emails**: Find emails using Gmail's search syntax.
- **Get Email Content**: Read the full content of specific emails.
- **Send Emails**: Compose and send new emails.
- **Reply to Emails**: Reply to existing email threads.
- **Manage Drafts**: List and send Gmail drafts.
- **Mark as Read**: Update email status.
- **List Labels**: View all your Gmail labels.

## Prerequisites

1.  **Google Cloud Project**: Create a project in the [Google Cloud Console](https://console.cloud.google.com/).
2.  **Enable Gmail API**: Enable the Gmail API for your project.
3.  **OAuth 2.0 Credentials**:
    -   Configure the OAuth consent screen.
    -   Create "Desktop App" credentials.
    -   Download the JSON file and rename it to `credentials.json` in the root of this project.

## Installation

This project uses `uv` for dependency management.

```bash
# Install dependencies
uv sync
```

Alternatively, using `pip`:

```bash
pip install -r requirements.txt
```

## Setup

The first time you run the server, it will open a browser window for you to authorize the application. Once authorized, it will save a `token.json` file to the root directory for future use.

**Note:** Both `credentials.json` and `token.json` contain sensitive information and are excluded from version control via `.gitignore`.

## Running the Server

### Using uv

```bash
uv run main.py
```

### Using Python

```bash
python main.py
```

## Available Tools

- `search_emails(query, max_results)`: Search emails using Gmail search syntax.
- `get_email(message_id)`: Get the full content of an email.
- `send_email(to, subject, body, cc, bcc)`: Send a new email.
- `reply_to_email(message_id, body)`: Reply to a thread.
- `list_drafts(max_results)`: List drafts.
- `send_draft(draft_id)`: Send a draft.
- `mark_as_read(message_id)`: Mark an email as read.
- `list_labels()`: List all Gmail labels.

## Configuration for Claude Desktop

To use this with Claude Desktop, add the following to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "gmail": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/gmail_claude_connector",
        "run",
        "main.py"
      ]
    }
  }
}
```
