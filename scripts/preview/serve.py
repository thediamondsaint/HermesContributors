"""Loopback preview server: serves the plugin UI and proxies room calls to Hermes.

Development scaffold for docs/DEVELOPMENT.md. It talks to one isolated Hermes
backend over loopback, forwards only the POST routes the plugin uses, and keeps
the gateway token and room sessions out of the page's URLs.
"""
import os
import re
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = os.environ.get('PREVIEW_BACKEND', 'http://127.0.0.1:39135')
backend_match = re.fullmatch(r'http://127\.0\.0\.1:([1-9][0-9]{0,4})', BACKEND)
if not backend_match or int(backend_match[1]) > 65535:
    raise SystemExit('Preview backend must be an HTTP URL on 127.0.0.1 with an explicit port')
BACKEND_PORT = int(backend_match[1])
TOKEN = os.environ.pop('HERMES_DASHBOARD_SESSION_TOKEN')
BASE = '/api/plugins/hermes-contributors'
PORT = int(os.environ.get('PREVIEW_PORT', '39136'))
ORIGIN = f'http://127.0.0.1:{PORT}'

class Preview(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def respond(self, status, content, data):
        self.send_response(status)
        self.send_header('Content-Type', content)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'")
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        return self.headers.get('Host') == f'127.0.0.1:{PORT}'

    def do_GET(self):
        paths = {'/': ('index.html', 'text/html; charset=utf-8'), '/bundle.js': ('bundle.js', 'text/javascript; charset=utf-8')}
        if not self.local() or self.path not in paths:
            return self.respond(404, 'text/plain', b'Not found')
        name, kind = paths[self.path]
        self.respond(200, kind, (ROOT / name).read_bytes())

    def do_POST(self):
        route = re.fullmatch(r'/preview-api(/rooms|/join|/rooms/[A-Za-z0-9_-]{16}/commands)', self.path)
        if not route or not self.local() or self.headers.get('Origin') != ORIGIN or self.headers.get('Content-Type') != 'application/json':
            return self.respond(403, 'application/json', b'{"error":"Denied"}')
        size = self.headers.get('Content-Length', '')
        if not size.isdecimal() or len(size) > 5 or not 0 < int(size) <= 16384:
            return self.respond(413, 'application/json', b'{"error":"Invalid size"}')
        connection = HTTPConnection('127.0.0.1', BACKEND_PORT, timeout=6)
        try:
            connection.request('POST', BASE + route[1], body=self.rfile.read(int(size)),
                               headers={'Authorization': 'Bearer ' + TOKEN, 'Content-Type': 'application/json'})
            with connection.getresponse() as response:
                if not 200 <= response.status < 300:
                    status = response.status if 400 <= response.status < 500 else 502
                    return self.respond(status, 'application/json', b'{"error":"Room request rejected"}')
                self.respond(response.status, 'application/json', response.read(2000000))
        except (OSError, HTTPException):
            self.respond(502, 'application/json', b'{"error":"Test backend unavailable"}')
        finally:
            connection.close()

ThreadingHTTPServer(('127.0.0.1', PORT), Preview).serve_forever()