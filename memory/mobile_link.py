"""Opt-in memory access for one paired Android companion."""
import base64
import hashlib
import hmac
import ipaddress
import json
from pathlib import Path
from .recording_inbox import RecordingInbox
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PySide6.QtCore import QObject, Slot
from . import recordings
from .schema import KnowledgeMemoryDraft

PORT = 18462


def lan_address():
    addresses = socket.gethostbyname_ex(socket.gethostname())[2]
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if any(ip in ipaddress.ip_network(block) for block in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12")):
            return address
    raise OSError("No private IPv4 address")


def certificate(folder):
    cert, key = folder / "desktop.crt", folder / "desktop.key"
    if not (cert.exists() and key.exists()):
        exe = Path(r"C:\Program Files\Git\mingw64\bin\openssl.exe")
        subprocess.run([str(exe) if exe.exists() else shutil.which("openssl") or "openssl",
                        "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1825",
                        "-subj", "/CN=Nandi", "-keyout", str(key), "-out", str(cert)],
                       check=True, capture_output=True, timeout=12,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    digest = hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).digest()
    return context, base64.urlsafe_b64encode(digest[:16]).decode().rstrip("=")


class MemoryHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        self.request.settimeout(6)
        self.request = self.server.context.wrap_socket(self.request, server_side=True)
        super().setup()

    def finish(self):
        try:
            super().finish()
        finally:
            self.request.close()

    def do_POST(self):
        link = self.server.link
        token = self.headers.get("Authorization", "")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if self.path != "/pair" and (
                not link.token or not hmac.compare_digest(token.encode(), ("Bearer " + link.token).encode())
            ):
                # Drain small requests so Windows TLS delivers the rejection before close.
                if 0 < size <= 32768:
                    self.rfile.read(size)
                self.send_error(403)
                return
            if self.path in ("/recording", "/recording-inbox"):
                if not 0 < size <= recordings.LIMIT:
                    self.send_error(413)
                    return
                self.connection.settimeout(60)
                request = {}
                if self.path == "/recording-inbox":
                    result = link.inbox.save(self.rfile, size)
                else:
                    result = recordings.import_recording(link.folder / "follow-ups", self.rfile, size)
            else:
                if not 0 < size <= 32768:
                    raise ValueError
                request = json.loads(self.rfile.read(size))
                if self.path == "/pair":
                    result = link.exchange(request["text"])
                    if result is None:
                        self.send_error(403)
                        return
                else:
                    result = link.handle(self.path, request)
            link.record_presence(request)
            result["desktop"] = link.desktop
            payload = json.dumps(result, ensure_ascii=False).encode()
        except (ValueError, TypeError, KeyError, AttributeError):
            self.send_error(400)
            return
        except Exception:
            self.send_error(500)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class MobileLink(QObject):
    def __init__(self, folder, search, repository):
        super().__init__()
        self.folder = folder
        self.inbox = RecordingInbox(folder)
        self.search = search
        self.repository = repository
        self.server = None
        self.token = ""
        self.lock = threading.Lock()
        self.attempts = 0
        self.desktop = socket.gethostname()
        self.last_contact = None
        self.phone = ""
        self.activity = ""
        self.file = folder / "paired-v2.token"
        # Old pairing strings must never authorize this version.
        (folder / "device.token").unlink(missing_ok=True)
        if self.file.exists():
            self.enable()

    def record_presence(self, request):
        name = request.get("device")
        if not isinstance(name, str):
            name = ""
        name = "".join(c for c in name if c.isprintable()).strip()[:64]
        phases = {"listening": "Listening", "thinking": "Thinking", "speaking": "Speaking"}
        with self.lock:
            if self.token:
                self.phone = name or "Android"
                self.activity = phases.get(str(request.get("activity")), "Connected")
                self.last_contact = time.monotonic()

    @Slot(result="QVariantMap")
    def presence(self):
        with self.lock:
            live = self.last_contact is not None and time.monotonic() - self.last_contact < 16
            return {"desktop": self.desktop, "phone": self.phone, "live": live,
                    "status": self.activity if live else "Offline"}

    @Slot(result=str)
    def new_pin(self):
        result = self.enable()
        if not self.server:
            return result
        with self.lock:
            self.pin = f"{secrets.randbelow(1000000):06d}"
            self.expires = time.monotonic() + 120
            self.attempts = 5
            return self.pin

    def exchange(self, value):
        with self.lock:
            if not self.attempts or time.monotonic() >= self.expires:
                return None
            self.attempts -= 1
            if not isinstance(value, str) or not hmac.compare_digest(value.encode(), self.pin.encode()):
                return None
            self.attempts = 0
            token = secrets.token_urlsafe(16)
            self.file.write_text(token)
            self.token = token
            self.code = self.code.rsplit(".", 1)[0] + "." + token
            return {"token": token}

    def handle(self, path, request):
        if path == "/ping":
            return {"ok": True}
        text = request["text"].strip()
        if not 1 <= len(text) <= 6000:
            raise ValueError
        if path == "/recording-status":
            return self.inbox.status(text)
        if path == "/search":
            # Short spoken recall prompts often omit the word "me".
            words = set(re.findall(r"\w+", text.casefold()))
            if words & {"memory", "remember", "recall"} and words <= {
                "what", "do", "you", "remember", "from", "memory", "your", "recall",
                "can", "tell", "me", "about", "my", "in", "is", "there", "the", "have"
            }:
                text = "What do you remember about me?"
            hits = self.search.search(text[:500], limit=4)
            return {"hits": [{"source": hit.source_kind, "text": hit.content[:650]} for hit in hits[:4]]}
        if path == "/save":
            identity = "mobile-" + hashlib.sha256(text.encode()).hexdigest()
            self.repository.add_knowledge_memory(identity, KnowledgeMemoryDraft(
                memory_type="fact", domain="personal", title=text[:80], content=text,
                summary=text[:200], tags=("android",), source_type="android", source_ref=identity))
            return {"saved": True}
        raise ValueError

    @Slot(result="QVariantList")
    def recording_rows(self):
        return self.inbox.rows()

    @Slot(str)
    def retry_recording(self, key):
        self.inbox.retry(key)

    @Slot(str)
    def view_transcript(self, key):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        if re.fullmatch("[0-9a-f]{24}", key):
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.inbox.note(key))))

    @Slot()
    def open_followups(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        folder = self.folder / "follow-ups"
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    @Slot(result=str)
    def enable(self):
        try:
            if not self.server:
                self.folder.mkdir(parents=True, exist_ok=True)
                address = lan_address()
                context, pin = certificate(self.folder)
                token = self.file.read_text().strip() if self.file.exists() else secrets.token_urlsafe(16)
                if len(token) != 22:
                    return "Revoke this link and enable again."
                self.file.write_text(token)
                server = ThreadingHTTPServer((address, PORT), MemoryHandler)
                server.context, server.link = context, self
                self.token = token
                self.code = ".".join([address, pin, token])
                self.server = server
                threading.Thread(target=server.serve_forever, daemon=True).start()
            return self.code
        except (OSError, subprocess.SubprocessError):
            return "Could not start. Check LAN, OpenSSL and TCP port 18462."

    @Slot(result=str)
    def revoke(self):
        self.stop()
        self.file.unlink(missing_ok=True)
        return "Disabled"

    def stop(self):
        with self.lock:
            self.attempts = 0
            self.token = ""
            self.last_contact = None
            self.phone = ""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
