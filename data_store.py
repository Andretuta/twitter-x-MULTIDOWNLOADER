"""
data_store.py
─────────────
Armazenamento de dados persistido em JSON.
Gerencia: histórico, favoritos, tags, configurações e estatísticas.
"""

import os
import json
from datetime import datetime
from typing import Any

DATA_DIR = os.path.join(os.path.expanduser("~"), ".twitter_downloader")
DATA_FILE = os.path.join(DATA_DIR, "data.json")


class DataStore:
    """Gerenciador unificado de dados persistidos."""

    _DEFAULTS = {
        "history": [],
        "favorites": [],
        "tags": {},          # { video_id: [tag1, tag2, ...] }
        "settings": {
            "save_path": os.path.join(os.path.expanduser("~"), "Downloads", "twitter_videos"),
            "max_threads": 5,
            "auto_rename": True,
            "notifications_enabled": True,
            "api_enabled": False,
            "api_port": 5199,
            "scheduler_enabled": False,
            "scheduler_interval": 15,    # minutos
            "scheduler_url": "",
            "include_images": False,
        },
        "stats": {
            "total_downloaded": 0,
            "total_errors": 0,
            "total_bytes": 0,
            "profiles_scanned": 0,
            "first_use": "",
            "authors": {},   # { author_name: count }
        },
    }

    def __init__(self, filepath: str = DATA_FILE):
        self.filepath = filepath
        self._data: dict = {}
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        self._load()

    # ── Persistência ──

    def _load(self):
        try:
            if os.path.exists(self.filepath):
                with open(self.filepath, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
        except (json.JSONDecodeError, OSError):
            self._data = {}

        # Preencher campos ausentes com defaults
        for key, default in self._DEFAULTS.items():
            if key not in self._data:
                self._data[key] = default if not isinstance(default, dict) else dict(default)
            elif isinstance(default, dict):
                for sk, sv in default.items():
                    if sk not in self._data[key]:
                        self._data[key][sk] = sv

        if not self._data["stats"].get("first_use"):
            self._data["stats"]["first_use"] = datetime.now().strftime("%Y-%m-%d %H:%M")

        self._save()

    def _save(self):
        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
        except OSError:
            pass

    # ══════════════════════════════════════════
    #  HISTÓRICO
    # ══════════════════════════════════════════

    def history_add(
        self, url: str, title: str, video_id: str, author: str,
        status: str = "concluído", file_path: str = "",
        resolution: str = "", file_size: int = 0,
    ):
        entry = {
            "url": url,
            "title": title,
            "video_id": video_id,
            "author": author,
            "status": status,
            "file_path": file_path,
            "resolution": resolution,
            "file_size": file_size,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        # Evitar duplicatas
        self._data["history"] = [
            h for h in self._data["history"] if h.get("video_id") != video_id
        ]
        self._data["history"].insert(0, entry)

        # Atualizar stats
        if status == "concluído":
            self._data["stats"]["total_downloaded"] += 1
            self._data["stats"]["total_bytes"] += file_size
            authors = self._data["stats"].get("authors", {})
            authors[author] = authors.get(author, 0) + 1
            self._data["stats"]["authors"] = authors
        else:
            self._data["stats"]["total_errors"] += 1

        self._save()

    def history_get_all(self) -> list[dict]:
        return list(self._data.get("history", []))

    def history_clear(self):
        self._data["history"] = []
        self._save()

    def history_remove(self, video_id: str):
        self._data["history"] = [
            h for h in self._data["history"] if h.get("video_id") != video_id
        ]
        self._save()

    @property
    def history_count(self) -> int:
        return len(self._data.get("history", []))

    # ══════════════════════════════════════════
    #  FAVORITOS
    # ══════════════════════════════════════════

    def favorite_add(self, name: str, url: str):
        # Evitar duplicatas por URL
        self._data["favorites"] = [
            f for f in self._data["favorites"] if f.get("url") != url
        ]
        self._data["favorites"].append({
            "name": name,
            "url": url,
            "added_date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        self._save()

    def favorite_remove(self, url: str):
        self._data["favorites"] = [
            f for f in self._data["favorites"] if f.get("url") != url
        ]
        self._save()

    def favorites_get_all(self) -> list[dict]:
        return list(self._data.get("favorites", []))

    @property
    def favorites_count(self) -> int:
        return len(self._data.get("favorites", []))

    # ══════════════════════════════════════════
    #  TAGS
    # ══════════════════════════════════════════

    def tags_set(self, video_id: str, tags: list[str]):
        self._data["tags"][video_id] = tags
        self._save()

    def tags_get(self, video_id: str) -> list[str]:
        return self._data.get("tags", {}).get(video_id, [])

    def tags_add(self, video_id: str, tag: str):
        tags = self.tags_get(video_id)
        if tag not in tags:
            tags.append(tag)
            self.tags_set(video_id, tags)

    def tags_remove(self, video_id: str, tag: str):
        tags = self.tags_get(video_id)
        if tag in tags:
            tags.remove(tag)
            self.tags_set(video_id, tags)

    def tags_get_all_unique(self) -> list[str]:
        all_tags = set()
        for tags in self._data.get("tags", {}).values():
            all_tags.update(tags)
        return sorted(all_tags)

    # ══════════════════════════════════════════
    #  CONFIGURAÇÕES
    # ══════════════════════════════════════════

    def setting_get(self, key: str, default: Any = None) -> Any:
        return self._data.get("settings", {}).get(key, default)

    def setting_set(self, key: str, value: Any):
        self._data["settings"][key] = value
        self._save()

    def settings_get_all(self) -> dict:
        return dict(self._data.get("settings", {}))

    # ══════════════════════════════════════════
    #  ESTATÍSTICAS
    # ══════════════════════════════════════════

    def stats_get(self) -> dict:
        return dict(self._data.get("stats", {}))

    def stats_increment_scans(self):
        self._data["stats"]["profiles_scanned"] = (
            self._data["stats"].get("profiles_scanned", 0) + 1
        )
        self._save()

    def stats_get_top_authors(self, limit: int = 10) -> list[tuple[str, int]]:
        authors = self._data.get("stats", {}).get("authors", {})
        sorted_authors = sorted(authors.items(), key=lambda x: x[1], reverse=True)
        return sorted_authors[:limit]

    def stats_get_history_by_date(self) -> dict[str, int]:
        """Agrupa downloads por data."""
        result: dict[str, int] = {}
        for entry in self._data.get("history", []):
            date = entry.get("date", "")[:10]  # YYYY-MM-DD
            if date:
                result[date] = result.get(date, 0) + 1
        return result
