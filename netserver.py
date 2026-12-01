from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ssl
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from ipaddress import ip_address
from pathlib import Path
from tempfile import TemporaryDirectory

HOST = "127.0.0.1"
PORT = 32800
BASE_DIR = Path(__file__).resolve().parent
CERT_FILE = BASE_DIR / "client.crt"
KEY_FILE = BASE_DIR / "client.key"
PMS_CERT_FILE = BASE_DIR / "PMS" / f"{PORT}_CA.cer"

NETECO_ENDPOINT = "/rest/neteco/appauthen/v1/smapp/app/token"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

log = logging.getLogger("NetEcoServer")


class Handler(BaseHTTPRequestHandler):
    server_version = "NetEcoServer"
    sys_version = ""

    RESPONSE = {
        "description": "success",
        "data": {
            "roaRand": "aaaa",
            "accessToken": "bbbb",
            "expires": "3600"
        }
    }

    def log_message(self, fmt, *args):
        log.info(
            "CLIENT=%s:%s | %s",
            self.client_address[0],
            self.client_address[1],
            fmt % args
        )

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()

        try:
            self.wfile.write(body)
            log.info(
                "RESPONSE | client=%s | status=%s | body=%s",
                self.client_address[0],
                status,
                body.decode("utf-8")
            )
        except (BrokenPipeError, ConnectionResetError, OSError) as exc:
            log.warning(
                "SEND_ERROR | client=%s | %s: %s",
                self.client_address[0],
                type(exc).__name__,
                exc
            )

    def send_error_json(self, status, description):
        log.warning(
            "HTTP_ERROR | client=%s | status=%s | description=%s",
            self.client_address[0],
            status,
            description
        )
        self.send_json(status, {"description": description})

    def do_GET(self):
        log.info("GET | client=%s | path=%s", self.client_address[0], self.path)

        self.send_json(200, {"description": "server_running"})

    def do_POST(self):
        log.info("POST | client=%s | path=%s", self.client_address[0], self.path)

        if self.path != NETECO_ENDPOINT:
            self.send_error_json(404, "not_found")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))

            if length < 0:
                self.send_error_json(400, "invalid_content_length")
                return

            if length > 1024 * 1024:
                self.send_error_json(413, "request_too_large")
                return

            request_body = self.rfile.read(length) if length else b""

            log.info(
                "REQUEST_BODY | client=%s | bytes=%s",
                self.client_address[0],
                len(request_body)
            )

            self.send_json(200, self.RESPONSE)

        except Exception:
            log.exception("POST_ERROR | client=%s", self.client_address[0])

            try:
                self.send_error_json(500, "internal_error")
            except Exception:
                log.exception("FAILED_TO_SEND_ERROR_RESPONSE")


class LoggedHTTPSServer(ThreadingHTTPServer):
    def get_request(self):
        sock, address = super().get_request()
        log.info("TCP_CONNECTION | client=%s:%s", address[0], address[1])
        return sock, address

    def handle_error(self, request, client_address):
        log.exception("SERVER_ERROR | client=%s", client_address)


def generate_certificate():
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID
    except ImportError as exc:
        raise RuntimeError(
            "Install cryptography to generate TLS files: python -m pip install cryptography"
        ) from exc

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = datetime.now(timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=365))
        .add_extension(
            x509.SubjectAlternativeName(
                [x509.DNSName("localhost"), x509.IPAddress(ip_address(HOST))]
            ),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )

    with TemporaryDirectory(dir=BASE_DIR) as temporary_dir:
        staged_key = Path(temporary_dir) / KEY_FILE.name
        staged_cert = Path(temporary_dir) / CERT_FILE.name
        key_fd = os.open(staged_key, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
        with os.fdopen(key_fd, "wb") as key_file:
            key_file.write(
                key.private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                )
            )
        staged_cert.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
        staged_key.replace(KEY_FILE)
        try:
            staged_cert.replace(CERT_FILE)
        except OSError:
            KEY_FILE.unlink()
            raise


def export_pms_certificate():
    certificate = CERT_FILE.read_bytes()
    PMS_CERT_FILE.parent.mkdir(exist_ok=True)
    if PMS_CERT_FILE.is_file() and PMS_CERT_FILE.read_bytes() == certificate:
        return

    with TemporaryDirectory(dir=PMS_CERT_FILE.parent) as temporary_dir:
        staged_cert = Path(temporary_dir) / PMS_CERT_FILE.name
        staged_cert.write_bytes(certificate)
        staged_cert.replace(PMS_CERT_FILE)


def main():
    server = LoggedHTTPSServer((HOST, PORT), Handler)

    try:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        if not CERT_FILE.exists() and not KEY_FILE.exists():
            generate_certificate()

        if not CERT_FILE.exists() or not KEY_FILE.exists():
            raise FileNotFoundError("TLS requires both client.crt and client.key")

        context.load_cert_chain(certfile=CERT_FILE, keyfile=KEY_FILE)
        export_pms_certificate()

        server.socket = context.wrap_socket(
            server.socket,
            server_side=True
        )

    except Exception:
        log.exception("SSL_STARTUP_ERROR")
        server.server_close()
        raise

    log.info("HTTPS_SERVER_STARTED | https://%s:%s", HOST, PORT)
    log.info("ENDPOINT | %s", NETECO_ENDPOINT)
    log.info("Waiting for connections... Press Ctrl+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log.info("SERVER_STOPPING")
    finally:
        server.server_close()
        log.info("SERVER_STOPPED")


if __name__ == "__main__":
    main()