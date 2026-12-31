import threading
from werkzeug.serving import make_server
from api import create_app

def start_api(db_path="charity.db"):
    """Run the Flask API in the background on a free local port; return its URL."""
    server = make_server("127.0.0.1", 0, create_app(db_path), threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"
