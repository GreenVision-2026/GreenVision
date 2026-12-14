"""Read-only Render preview. Run with gunicorn render_preview:app."""
import base64
import hmac
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = {
    "/": ("GreenVision.html", "text/html"),
    "/GreenVision.html": ("GreenVision.html", "text/html"),
    "/index.html": ("GreenVision.html", "text/html"),
    "/xiaolv-project.css": ("xiaolv-project.css", "text/css"),
    "/xiaolv-project.js": ("xiaolv-project.js", "text/javascript"),
}
for name in ("city-plants-20261210.json", "plant-customization-20261210.json"):
    FILES["/data/" + name] = ("data/" + name, "application/json")


def app(env, start_response):
    method = env["REQUEST_METHOD"]
    path = env["PATH_INFO"]

    def reply(status, body, mime="text/plain", extra=()):
        start_response(status, [
            ("Content-Type", mime + "; charset=utf-8"),
            ("Content-Length", str(len(body))),
            ("Cache-Control", "private, no-store"),
            ("X-Content-Type-Options", "nosniff"),
            ("Content-Security-Policy", "connect-src 'self' https://cdn.jsdelivr.net data: blob:; frame-ancestors 'none'"),
        ] + list(extra))
        return [] if method == "HEAD" else [body]

    if path == "/healthz":
        return reply("200 OK", b"ok")
    password = os.environ.get("PREVIEW_PASSWORD")
    if not password:
        return reply("503 Service Unavailable", b"Preview disabled")
    expected = b"Basic " + base64.b64encode(("greenvision:" + password).encode())
    if not hmac.compare_digest(env.get("HTTP_AUTHORIZATION", "").encode(), expected):
        return reply("401 Unauthorized", b"Login required",
                     extra=[("WWW-Authenticate", 'Basic realm="GreenVision preview"')])
    if method not in ("GET", "HEAD") or path.startswith("/api/"):
        return reply("403 Forbidden", b'{"error":"Read-only preview"}', "application/json")
    if path not in FILES:
        return reply("404 Not Found", b"Not found")
    name, mime = FILES[path]
    return reply("200 OK", (ROOT / name).read_bytes(), mime)
