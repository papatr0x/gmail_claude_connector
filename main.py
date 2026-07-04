import base64
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from mcp.server.fastmcp import FastMCP

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
]

BASE_DIR = Path(__file__).parent
CREDENTIALS_FILE = BASE_DIR / "credentials.json"
TOKEN_FILE = BASE_DIR / "token.json"

mcp = FastMCP("gmail")


def get_gmail_service():
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json())
    return build("gmail", "v1", credentials=creds)


def _decode_body(payload: dict) -> str:
    if payload.get("mimeType") == "text/plain":
        data = payload.get("body", {}).get("data", "")
        return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")
    for part in payload.get("parts", []):
        result = _decode_body(part)
        if result:
            return result
    return ""


def _parse_headers(headers: list[dict]) -> dict:
    return {h["name"].lower(): h["value"] for h in headers}


@mcp.tool()
def search_emails(query: str, max_results: int = 10) -> str:
    """Search emails using Gmail search syntax (e.g. 'from:alice subject:invoice is:unread')."""
    service = get_gmail_service()
    results = service.users().messages().list(
        userId="me", q=query, maxResults=max_results
    ).execute()

    messages = results.get("messages", [])
    if not messages:
        return "No emails found."

    output = []
    for msg in messages:
        m = service.users().messages().get(
            userId="me", id=msg["id"], format="metadata",
            metadataHeaders=["From", "To", "Subject", "Date"]
        ).execute()
        headers = _parse_headers(m["payload"]["headers"])
        output.append(
            f"ID: {msg['id']}\n"
            f"From: {headers.get('from', '')}\n"
            f"Subject: {headers.get('subject', '')}\n"
            f"Date: {headers.get('date', '')}\n"
        )
    return "\n---\n".join(output)


@mcp.tool()
def get_email(message_id: str) -> str:
    """Get the full content of an email by its ID."""
    service = get_gmail_service()
    m = service.users().messages().get(
        userId="me", id=message_id, format="full"
    ).execute()

    headers = _parse_headers(m["payload"]["headers"])
    body = _decode_body(m["payload"])

    return (
        f"From: {headers.get('from', '')}\n"
        f"To: {headers.get('to', '')}\n"
        f"Subject: {headers.get('subject', '')}\n"
        f"Date: {headers.get('date', '')}\n\n"
        f"{body}"
    )


@mcp.tool()
def send_email(to: str, subject: str, body: str, cc: str = "", bcc: str = "") -> str:
    """Send an email.

    Args:
        to: Recipient email address (or comma-separated list).
        subject: Email subject.
        body: Plain text body.
        cc: Optional CC addresses.
        bcc: Optional BCC addresses.
    """
    service = get_gmail_service()
    msg = MIMEMultipart()
    msg["To"] = to
    msg["Subject"] = subject
    if cc:
        msg["Cc"] = cc
    if bcc:
        msg["Bcc"] = bcc
    msg.attach(MIMEText(body, "plain"))

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    result = service.users().messages().send(
        userId="me", body={"raw": raw}
    ).execute()
    return f"Email sent. Message ID: {result['id']}"


@mcp.tool()
def reply_to_email(message_id: str, body: str) -> str:
    """Reply to an existing email thread.

    Args:
        message_id: ID of the message to reply to.
        body: Plain text reply body.
    """
    service = get_gmail_service()
    original = service.users().messages().get(
        userId="me", id=message_id, format="full"
    ).execute()

    headers = _parse_headers(original["payload"]["headers"])
    thread_id = original["threadId"]

    reply = MIMEMultipart()
    reply["To"] = headers.get("from", "")
    reply["Subject"] = "Re: " + headers.get("subject", "").removeprefix("Re: ")
    reply["In-Reply-To"] = headers.get("message-id", "")
    reply["References"] = headers.get("message-id", "")
    reply.attach(MIMEText(body, "plain"))

    raw = base64.urlsafe_b64encode(reply.as_bytes()).decode()
    result = service.users().messages().send(
        userId="me", body={"raw": raw, "threadId": thread_id}
    ).execute()
    return f"Reply sent. Message ID: {result['id']}"


@mcp.tool()
def list_drafts(max_results: int = 10) -> str:
    """List drafts in the Gmail drafts folder."""
    service = get_gmail_service()
    results = service.users().drafts().list(userId="me", maxResults=max_results).execute()

    drafts = results.get("drafts", [])
    if not drafts:
        return "No drafts found."

    output = []
    for draft in drafts:
        d = service.users().drafts().get(userId="me", id=draft["id"], format="metadata").execute()
        headers = _parse_headers(d["message"]["payload"]["headers"])
        output.append(
            f"Draft ID: {draft['id']}\n"
            f"To: {headers.get('to', '')}\n"
            f"Subject: {headers.get('subject', '')}\n"
            f"Date: {headers.get('date', '')}\n"
        )
    return "\n---\n".join(output)


@mcp.tool()
def send_draft(draft_id: str) -> str:
    """Send an existing draft by its draft ID."""
    service = get_gmail_service()
    result = service.users().drafts().send(
        userId="me", body={"id": draft_id}
    ).execute()
    return f"Draft sent. Message ID: {result['id']}"


@mcp.tool()
def mark_as_read(message_id: str) -> str:
    """Mark an email as read."""
    service = get_gmail_service()
    service.users().messages().modify(
        userId="me", id=message_id, body={"removeLabelIds": ["UNREAD"]}
    ).execute()
    return f"Message {message_id} marked as read."


@mcp.tool()
def list_labels() -> str:
    """List all Gmail labels."""
    service = get_gmail_service()
    results = service.users().labels().list(userId="me").execute()
    labels = results.get("labels", [])
    return "\n".join(f"{l['id']}: {l['name']}" for l in labels)


if __name__ == "__main__":
    mcp.run()
