"""
plugin_base.py
──────────────
Sistema de plugins extensível para suporte a múltiplas plataformas.
Cada plugin implementa a interface base para extrair metadados e
fazer download de mídias de uma plataforma específica.

Plugins built-in:
  - TwitterPlugin (padrão)

Para criar um plugin personalizado:
  1. Crie um arquivo na pasta 'plugins/' (ex: instagram_plugin.py)
  2. Herde de PlatformPlugin
  3. Implemente os métodos abstratos
  4. Registre com PluginRegistry.register()
"""

from abc import ABC, abstractmethod
from typing import Any


class PlatformPlugin(ABC):
    """Interface base para plugins de plataforma."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Nome da plataforma (ex: 'Twitter', 'Instagram')."""
        ...

    @property
    @abstractmethod
    def icon(self) -> str:
        """Emoji/ícone da plataforma."""
        ...

    @property
    @abstractmethod
    def url_patterns(self) -> list[str]:
        """Padrões de URL que este plugin suporta (regex)."""
        ...

    @abstractmethod
    def can_handle(self, url: str) -> bool:
        """Retorna True se este plugin pode processar a URL."""
        ...

    @abstractmethod
    def get_metadata(self, url: str, **kwargs) -> list[dict]:
        """
        Extrai metadados de mídia da URL.
        
        Retorna lista de dicts com campos padronizados:
          { id, title, url, direct_url, thumbnail, duration,
            author, date, resolution, likes, views, media_type }
        """
        ...

    @abstractmethod
    def download(self, url: str, save_path: str, **kwargs) -> str:
        """
        Baixa a mídia e retorna o caminho do arquivo salvo.
        """
        ...


class TwitterPlugin(PlatformPlugin):
    """Plugin built-in para Twitter/X."""

    @property
    def name(self) -> str:
        return "Twitter/X"

    @property
    def icon(self) -> str:
        return "𝕏"

    @property
    def url_patterns(self) -> list[str]:
        return [
            r"(twitter\.com|x\.com)/\w+",
        ]

    def can_handle(self, url: str) -> bool:
        import re
        return any(re.search(p, url) for p in self.url_patterns)

    def get_metadata(self, url: str, **kwargs) -> list[dict]:
        from crawler_engine import CrawlerEngine
        engine = CrawlerEngine(cookies_file=kwargs.get("cookies_file"))
        if engine.is_single_tweet(url):
            return engine.get_single_tweet_metadata(url)
        return engine.get_media_metadata(
            url, include_images=kwargs.get("include_images", False)
        )

    def download(self, url: str, save_path: str, **kwargs) -> str:
        from download_manager import DownloadTask
        task = DownloadTask(
            video_url=url,
            video_id=kwargs.get("video_id", "video"),
            save_path=save_path,
            cookies_file=kwargs.get("cookies_file"),
            custom_filename=kwargs.get("custom_filename"),
        )
        task.execute()
        return save_path


class PluginRegistry:
    """Registro central de plugins."""

    _plugins: list[PlatformPlugin] = []

    @classmethod
    def register(cls, plugin: PlatformPlugin):
        """Registra um plugin."""
        # Evitar duplicatas
        if not any(p.name == plugin.name for p in cls._plugins):
            cls._plugins.append(plugin)

    @classmethod
    def get_all(cls) -> list[PlatformPlugin]:
        """Retorna todos os plugins registrados."""
        return list(cls._plugins)

    @classmethod
    def find_for_url(cls, url: str) -> PlatformPlugin | None:
        """Encontra o plugin adequado para uma URL."""
        for plugin in cls._plugins:
            if plugin.can_handle(url):
                return plugin
        return None

    @classmethod
    def get_by_name(cls, name: str) -> PlatformPlugin | None:
        """Busca um plugin por nome."""
        for plugin in cls._plugins:
            if plugin.name == name:
                return plugin
        return None


# ── Registrar plugins built-in ──
PluginRegistry.register(TwitterPlugin())
