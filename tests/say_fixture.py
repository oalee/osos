"""Drive the actual HTTP parser without a socket."""
from io import BytesIO
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from say import server


def request(path, body=None, *, content_type='application/json', address='203.0.113.5', origin='https://fixture.test', handler=server.H):
    method = 'POST' if body is not None else 'GET'
    body = body or b''
    raw = (f'{method} {path} HTTP/1.0\r\nHost: fixture.test\r\nOrigin: {origin}\r\n'
           f'Content-Length: {len(body)}\r\nContent-Type: {content_type}\r\n'
           f'X-Forwarded-For: {address}\r\n\r\n').encode()
    h = handler.__new__(handler)
    h.rfile, h.wfile = BytesIO(raw + body), BytesIO()
    h.client_address = ('127.0.0.1', 0)
    h.handle_one_request()
    headers, response = h.wfile.getvalue().split(b'\r\n\r\n', 1)
    assert b'Set-Cookie' not in headers and b'Cache-Control: no-store' in headers
    return int(headers.split()[1]), response
