"""
gmail_extractor.py
Descarga todos los PDFs de tickets de Mercadona desde Gmail.

Setup inicial (una sola vez):
1. Ve a https://console.cloud.google.com
2. Crea un proyecto y habilita la Gmail API
3. Crea credenciales OAuth 2.0 (tipo "Desktop app")
4. Descarga el JSON y guárdalo como credentials.json en este directorio
5. La primera vez que corras esto abrirá el navegador para autorizar

Scopes necesarios: gmail.readonly
"""

import os
import base64
import pickle
from pathlib import Path
from typing import Generator

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
CREDENTIALS_FILE = Path(__file__).parent / "credentials.json"
TOKEN_FILE = Path(__file__).parent / "token.pickle"
DOWNLOADS_DIR = Path(__file__).parent / "pdfs"


def _get_gmail_service():
    creds = None

    if TOKEN_FILE.exists():
        with open(TOKEN_FILE, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_FILE.exists():
                raise FileNotFoundError(
                    f"No se encontró {CREDENTIALS_FILE}.\n"
                    "Descarga las credenciales OAuth desde Google Cloud Console "
                    "y guárdalas como 'credentials.json' en el directorio del proyecto."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "wb") as f:
            pickle.dump(creds, f)

    return build("gmail", "v1", credentials=creds)


def _get_mercadona_message_ids(service) -> list[str]:
    """Busca todos los emails de Mercadona con adjunto PDF."""
    ids = []
    page_token = None

    # Busca emails del remitente oficial de Mercadona con adjuntos
    query = "from:ticket_digital@mail.mercadona.com has:attachment filename:pdf"

    while True:
        result = service.users().messages().list(
            userId="me",
            q=query,
            pageToken=page_token,
            maxResults=500,
        ).execute()

        ids.extend(msg["id"] for msg in result.get("messages", []))
        page_token = result.get("nextPageToken")
        if not page_token:
            break

    return ids


def _download_pdf_from_message(service, msg_id: str, output_dir: Path) -> list[Path]:
    """Descarga los PDFs adjuntos de un mensaje. Devuelve las rutas descargadas."""
    msg = service.users().messages().get(
        userId="me", id=msg_id, format="full"
    ).execute()

    downloaded = []
    parts = msg.get("payload", {}).get("parts", [])

    for part in parts:
        filename = part.get("filename", "")
        mime = part.get("mimeType", "")

        if mime != "application/pdf" and not filename.lower().endswith(".pdf"):
            continue

        attachment_id = part.get("body", {}).get("attachmentId")
        if not attachment_id:
            continue

        attachment = service.users().messages().attachments().get(
            userId="me", messageId=msg_id, id=attachment_id
        ).execute()

        data = base64.urlsafe_b64decode(attachment["data"])
        out_path = output_dir / f"{msg_id}_{filename or 'ticket.pdf'}"

        if not out_path.exists():
            out_path.write_bytes(data)
            downloaded.append(out_path)
        else:
            downloaded.append(out_path)  # ya existía, la incluimos igual

    return downloaded


def download_all_tickets(output_dir: Path = None) -> Generator[Path, None, None]:
    """
    Descarga todos los PDFs de Mercadona a output_dir.
    Yield de cada Path descargado para procesamiento incremental.
    """
    output_dir = output_dir or DOWNLOADS_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    service = _get_gmail_service()
    msg_ids = _get_mercadona_message_ids(service)
    print(f"Encontrados {len(msg_ids)} emails de Mercadona")

    for i, msg_id in enumerate(msg_ids, 1):
        print(f"  [{i}/{len(msg_ids)}] Procesando mensaje {msg_id}...")
        try:
            paths = _download_pdf_from_message(service, msg_id, output_dir)
            for path in paths:
                yield path
        except Exception as e:
            print(f"  [ERROR] mensaje {msg_id}: {e}")
