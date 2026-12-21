import secrets
from hashlib import pbkdf2_hmac
from http.cookies import CookieError, SimpleCookie
from threading import Lock
from time import monotonic
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
from string import Template
from urllib.parse import parse_qs

import link
import readFolder
from MAGIC_NUMBERS import INVALID_LINK, LINK_NOT_FOUND, RANDOM_LINK, ROOT_DOMAIN, SHORTCODE_IN_USE

ERRORS = {
    INVALID_LINK: (400, "Invalid shortcode, destination or link folder"),
    LINK_NOT_FOUND: (404, "Link not found"),
    SHORTCODE_IN_USE: (409, "Shortcode already in use"),
}


def management_page(folder, token, nonce=None):
    def form(action, fields, label, code=""):
        return f"""<form method="post" action="/{action}" class="{ 'danger' if action == 'delete' else '' }">
        <input type="hidden" name="token" value="{escape(token)}">
        <input type="hidden" name="original" value="{escape(code)}">
        {fields}<button>{label}</button></form>"""

    with link.lock:
        rows = [(code, readFolder.getDestination(code, folder))
                for code in readFolder.getLinks(folder)]
    create = form("create", """
        <label class="wide">Destination URL
        <input id="destination" required type="url" name="destination" placeholder="https://example.com"></label>
        <label>Shortcode (optional)
        <input name="code" placeholder="Auto-generated"></label>
        <input type="hidden" name="automatic" value="1">
        """, "Create")
    items = []
    for code, destination in rows:
        name, url = escape(code), escape(destination)
        edit = form("edit", f"""
            <label>Destination URL<input required type="url" name="destination" value="{url}"></label>
            """, "Save destination", code)
        rename = form("rename", f"""
            <label>Shortcode<input required name="code" value="{name}"></label>
            """, "Rename", code)
        delete = form("delete", f"""
            <label>Type “{name}” to confirm deletion<input required name="confirm" autocomplete="off"></label>
            """, "Delete link", code)
        short_url = escape(f"{ROOT_DOMAIN}/{code}")
        items.append(f"""<details>
            <summary><span class="info">
            <a class="short-link" href="https://{short_url}" target="_blank" rel="noreferrer">{short_url}</a>
            <a href="{url}" target="_blank" rel="noreferrer">{url}</a></span>
            <span class="action">Edit</span><span class="action close">Close</span></summary>
            <div class="editor">{edit}{rename}{delete}</div>
            </details>""")
    template = Template(Path(__file__).with_name("management.html").read_text(encoding="utf-8"))
    return template.substitute(token=escape(token), create=create, count=len(rows), rows="".join(items),
                               nonce=nonce or secrets.token_hex(16)).encode()


def secret_hash(secret, salt):
    return pbkdf2_hmac("sha256", secret.encode(), salt, 600_000)


def login_page(message):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Sign in · Short links</title>
    <style>
    body{{background:#fff3f8;color:#42152c;font:14px system-ui;margin:12vh auto;max-width:22rem;padding:16px}}
    form{{background:white;border:1px solid #f3cada;border-radius:12px;padding:22px}}
    h1{{color:#ac0057;margin:0 0 16px;font-size:24px}}
    input,button{{box-sizing:border-box;width:100%;padding:10px;font:16px system-ui;
    margin-top:8px;border:1px solid #d59ab9;border-radius:7px}}
    button{{background:#c60063;color:white;cursor:pointer}}
    </style>
    <form method="post" action="/login"><h1>Short links</h1>
    <label>Login secret<input required autofocus name="secret" type="password"
    autocomplete="current-password"></label>
    <div role="alert">{escape(message)}</div><button>Sign in</button></form></html>""".encode()


LAN_NETWORKS = tuple(IPv4Network(cidr) for cidr in (
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"
))


class LANServer(ThreadingHTTPServer):
    def verify_request(self, request, client_address):
        addresses = (client_address[0], request.getsockname()[0])
        return all(any(IPv4Address(ip) in network for network in LAN_NETWORKS)
                   for ip in addresses)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Keep HTTP access and error logs out of the interactive CLI.
        pass

    def parse_request(self):
        if not super().parse_request():
            return False
        address, port = self.connection.getsockname()
        allowed_hosts = {f"{address}:{port}"}
        if IPv4Address(address).is_loopback:
            allowed_hosts.add(f"localhost:{port}")
        hosts = self.headers.get_all("Host", [])
        if len(hosts) != 1 or hosts[0] not in allowed_hosts:
            self.send_error(403)
            return False
        return True

    def authenticated(self):
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get("Cookie", ""))
        except CookieError:
            return False
        cookie = cookies.get(self.server.cookie_name)
        session = self.server.session
        return bool(session and cookie and secrets.compare_digest(
            cookie.value.encode(), session.encode()))

    def redirect(self, session=None):
        self.send_response(303)
        self.send_header("Location", "/")
        self.send_header("Cache-Control", "no-store")
        if session is not None:
            cookie = f"{self.server.cookie_name}={session}; Path=/; HttpOnly; SameSite=Strict"
            self.send_header("Set-Cookie", cookie if session else cookie + "; Max-Age=0")
        self.end_headers()

    def login(self, secret):
        server = self.server
        with server.auth_lock:
            if monotonic() < server.retry_at:
                return self.page(login_page("Please wait a second and try again."), 429)
            if not secrets.compare_digest(secret_hash(secret, server.salt), server.digest):
                server.retry_at = monotonic() + 1
                return self.page(login_page("Incorrect login secret."), 401)
            server.session = secrets.token_hex(32)
            self.redirect(server.session)

    def do_GET(self):
        if self.path.partition("?")[0] != "/":
            return self.send_error(404)
        if not self.authenticated():
            return self.page(login_page(""))
        try:
            nonce = secrets.token_hex(16)
            body = management_page(self.server.folder, self.server.token, nonce)
        except (OSError, UnicodeError):
            return self.send_error(500, "Could not read links")
        self.page(body, nonce=nonce)

    def page(self, body, status=200, nonce=None):
        self.send_response(status)
        scripts = f"script-src 'nonce-{nonce}'; " if nonce else ""
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", f"default-src 'none'; style-src 'unsafe-inline'; {scripts}form-action 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            return self.send_error(415)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                return self.send_error(400)
            data = parse_qs(self.rfile.read(size).decode(), max_num_fields=10)
        except ValueError:
            return self.send_error(400)

        def field(name):
            return data.get(name, [""])[0].strip()

        if self.path == "/login":
            return self.login(data.get("secret", [""])[0])
        if not self.authenticated() or field("token") != self.server.token:
            return self.send_error(403)
        if self.path == "/logout":
            with self.server.auth_lock:
                if self.authenticated():
                    self.server.session = None
            return self.redirect("")
        folder = self.server.folder
        original = field("original")
        code = field("code").lower()
        destination = field("destination")
        try:
            match self.path:
                case "/create":
                    if not code and field("automatic") == "1":
                        code = RANDOM_LINK
                    error = link.create([code, destination], folder)
                case "/edit":
                    error = link.editLink([original, destination], folder)
                case "/rename":
                    error = link.editShortcode(original, code, None, folder)
                case "/delete":
                    if field("confirm") != original:
                        return self.send_error(400, "Confirmation does not match")
                    error = link.delLink([original, ""], folder)
                case _:
                    return self.send_error(404)
        except OSError:
            return self.send_error(500, "Could not update link")
        if error:
            return self.send_error(*ERRORS[error])
        self.redirect()


def make_server(port, folder_path, secret):
    if not secret.strip():
        raise ValueError("A web login secret is required")
    salt = secrets.token_bytes(16)
    digest = secret_hash(secret, salt)
    folder = Path(folder_path).expanduser().resolve()
    if not folder.is_dir():
        raise NotADirectoryError(folder)
    server = LANServer(("0.0.0.0", port), Handler)
    server.salt = salt
    server.digest = digest
    server.auth_lock = Lock()
    server.retry_at = 0
    server.session = None
    server.cookie_name = f"shortlinks_{server.server_port}"
    server.folder = folder
    server.token = secrets.token_hex(32)
    return server


def run_server(PORT, folder_path, secret):
    with make_server(PORT, folder_path, secret) as server:
        del secret
        server.serve_forever()
