"""
api_server.py
─────────────
API REST local usando Flask para automação externa.
Roda em thread daemon, controlável pela GUI.

Endpoints:
  GET  /api/status          → estado da aplicação
  GET  /api/history         → histórico de downloads
  GET  /api/stats           → estatísticas
  GET  /api/favorites       → lista de favoritos
  POST /api/download        → enfileirar download { url }
  POST /api/search          → buscar vídeos de um perfil { url }
"""

import threading
from typing import Any, Callable

try:
    from flask import Flask, jsonify, request

    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False


class APIServer:
    """Servidor REST local para automação."""

    def __init__(self, data_store, port: int = 5199):
        self.data_store = data_store
        self.port = port
        self._thread: threading.Thread | None = None
        self._app: Any = None
        self._running = False

        # Callbacks set by the main app
        self.on_search_request: Callable[[str], None] | None = None
        self.on_download_request: Callable[[str], None] | None = None

    @property
    def is_available(self) -> bool:
        return FLASK_AVAILABLE

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self):
        """Inicia o servidor em thread daemon."""
        if not FLASK_AVAILABLE:
            raise ImportError(
                "Flask não está instalado.\n"
                "Execute: pip install flask"
            )

        if self._running:
            return

        self._app = Flask(__name__)
        self._app.config["JSON_AS_ASCII"] = False
        self._setup_routes()

        self._thread = threading.Thread(
            target=self._run_server,
            daemon=True,
        )
        self._running = True
        self._thread.start()

    def stop(self):
        """Para o servidor."""
        self._running = False

    def _run_server(self):
        """Executa o Flask silenciosamente."""
        import logging
        log = logging.getLogger('werkzeug')
        log.setLevel(logging.ERROR)

        try:
            self._app.run(
                host="127.0.0.1",
                port=self.port,
                debug=False,
                use_reloader=False,
            )
        except Exception:
            self._running = False

    def _setup_routes(self):
        app = self._app

        @app.route("/api/status", methods=["GET"])
        def api_status():
            return jsonify({
                "status": "online",
                "app": "Twitter/X Media Downloader",
                "version": "2.0",
            })

        @app.route("/api/history", methods=["GET"])
        def api_history():
            limit = request.args.get("limit", 50, type=int)
            history = self.data_store.history_get_all()[:limit]
            return jsonify({"count": len(history), "entries": history})

        @app.route("/api/stats", methods=["GET"])
        def api_stats():
            stats = self.data_store.stats_get()
            return jsonify(stats)

        @app.route("/api/favorites", methods=["GET"])
        def api_favorites():
            favs = self.data_store.favorites_get_all()
            return jsonify({"count": len(favs), "favorites": favs})

        @app.route("/api/search", methods=["POST"])
        def api_search():
            data = request.get_json(silent=True) or {}
            url = data.get("url", "")
            if not url:
                return jsonify({"error": "URL obrigatória"}), 400
            if self.on_search_request:
                self.on_search_request(url)
                return jsonify({"status": "search_queued", "url": url})
            return jsonify({"error": "Search handler not set"}), 500

        @app.route("/api/download", methods=["POST"])
        def api_download():
            data = request.get_json(silent=True) or {}
            url = data.get("url", "")
            if not url:
                return jsonify({"error": "URL obrigatória"}), 400
            if self.on_download_request:
                self.on_download_request(url)
                return jsonify({"status": "download_queued", "url": url})
            return jsonify({"error": "Download handler not set"}), 500
