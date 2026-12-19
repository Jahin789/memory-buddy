"""Serve Memory Lens locally with Python 3 (no pip installs needed)."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from pathlib import Path

if __name__ == "__main__":
    folder = Path(__file__).resolve().parent / "dist"
    address = ("127.0.0.1", 8000)
    server = ThreadingHTTPServer(address, partial(SimpleHTTPRequestHandler, directory=str(folder)))
    print("Memory Lens: http://127.0.0.1:8000 (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
