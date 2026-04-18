"""
crawler_engine.py
─────────────────
Responsável por consultar o Twitter/X via gallery-dl (para catálogo)
retornando metadados de cada vídeo/imagem encontrado na aba "Mídia" de um perfil.
O download individual é feito via yt-dlp (em download_manager.py).

Suporta:
  - Perfis completos (aba Mídia)
  - Tweets individuais
  - Filtro de vídeos e/ou imagens
"""

import subprocess
import sys
import json
import re
import requests
import io
from PIL import Image


class CrawlerEngine:
    """Motor de catálogo — extrai metadados de mídias de um perfil do X."""

    # Extensões que consideramos vídeo
    VIDEO_EXTENSIONS = {"mp4", "webm", "mov", "avi", "mkv", "m4v"}
    # Extensões que consideramos imagem
    IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp", "bmp"}

    def __init__(self, cookies_file: str | None = None):
        self.cookies_file = cookies_file

    # ──────────────────────────────────────────────
    #  Detecção de tipo de URL
    # ──────────────────────────────────────────────
    @staticmethod
    def is_single_tweet(url: str) -> bool:
        """Verifica se a URL é de um tweet individual."""
        url = url.strip().lower()
        # Padrões: twitter.com/user/status/12345 ou x.com/user/status/12345
        return bool(re.search(r'(twitter\.com|x\.com)/\w+/status/\d+', url))

    @staticmethod
    def extract_tweet_id(url: str) -> str | None:
        """Extrai o ID numérico de um tweet a partir da URL."""
        match = re.search(r'/status/(\d+)', url)
        return match.group(1) if match else None

    # ──────────────────────────────────────────────
    #  Normalização de URL
    # ──────────────────────────────────────────────
    @staticmethod
    def normalize_url(raw_url: str) -> str:
        """
        Garante que a URL aponte para a aba de mídias do perfil.
        Aceita formatos como:
          - https://x.com/usuario
          - https://twitter.com/usuario
          - https://x.com/usuario/media
        """
        url = raw_url.strip().rstrip("/")

        # Remover query strings e fragmentos
        url = url.split("?")[0].split("#")[0]

        # Trocar x.com por twitter.com (gallery-dl prefere twitter.com)
        url = url.replace("x.com", "twitter.com")

        # Se for um tweet individual, não adicionar /media
        if "/status/" in url:
            return url

        # Se ainda não termina com /media, adicionar
        if not url.endswith("/media"):
            url = url + "/media"

        return url

    @staticmethod
    def normalize_tweet_url(raw_url: str) -> str:
        """Normaliza URL de tweet individual."""
        url = raw_url.strip().rstrip("/")
        url = url.split("?")[0].split("#")[0]
        url = url.replace("x.com", "twitter.com")
        return url

    # ──────────────────────────────────────────────
    #  Extração de Metadados (via gallery-dl)
    # ──────────────────────────────────────────────
    def get_media_metadata(
        self, profile_url: str, include_images: bool = False
    ) -> list[dict]:
        """
        Usa gallery-dl com --dump-json para listar todos os
        vídeos (e opcionalmente imagens) disponíveis na aba Mídia.

        Retorna lista de dicts:
          { id, title, url, direct_url, thumbnail, duration, media_type }
        """
        url = self.normalize_url(profile_url)

        cmd = [
            sys.executable, "-m", "gallery_dl",
            "--dump-json",
            url,
        ]

        if self.cookies_file:
            cmd.extend(["--cookies", self.cookies_file])

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=180,
                encoding="utf-8",
                errors="replace",
            )
        except subprocess.TimeoutExpired:
            raise ConnectionError(
                "Tempo limite excedido (3 min).\n"
                "O perfil pode ter muitos vídeos. Tente novamente."
            )
        except FileNotFoundError:
            raise ConnectionError(
                "gallery-dl não encontrado.\n"
                "Execute: pip install gallery-dl"
            )

        stderr = result.stderr or ""

        # Verificar no stdout se há erro de auth embutido no JSON
        stdout = result.stdout or ""
        if "AuthRequired" in stdout:
            raise PermissionError(
                "Autenticação necessária!\n\n"
                "O Twitter exige login para acessar este perfil.\n"
                "Exporte seus cookies do navegador no formato Netscape\n"
                "e carregue o arquivo cookies.txt no app.\n\n"
                "Dica: use a extensão 'Get cookies.txt LOCALLY' no Chrome."
            )

        if result.returncode != 0 and not stdout.strip():
            raise ConnectionError(
                f"gallery-dl retornou erro:\n{stderr[:300]}"
            )

        return self._parse_gallery_dl_output(stdout, include_images)

    def get_single_tweet_metadata(self, tweet_url: str) -> list[dict]:
        """
        Extrai metadados de um único tweet usando yt-dlp --dump-json.
        Funciona tanto para vídeos quanto para mídias embed.
        """
        import yt_dlp

        url = self.normalize_tweet_url(tweet_url)

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
        }
        if self.cookies_file:
            ydl_opts["cookiefile"] = self.cookies_file

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except Exception as e:
            raise ConnectionError(f"Erro ao obter info do tweet:\n{str(e)[:200]}")

        if not info:
            return []

        tweet_id = info.get("id", self.extract_tweet_id(url) or "unknown")

        # Duration
        duration = info.get("duration")

        # Resolução
        width = info.get("width", 0)
        height = info.get("height", 0)
        resolution = f"{width}x{height}" if width and height else ""

        title = info.get("description", "") or info.get("title", "") or "Sem Título"
        title = title.replace("\n", " ").strip()
        if len(title) > 100:
            title = title[:97] + "..."

        uploader = info.get("uploader", "") or info.get("uploader_id", "")

        return [{
            "id": tweet_id,
            "title": title,
            "url": url,
            "direct_url": info.get("url", ""),
            "thumbnail": info.get("thumbnail", ""),
            "duration": duration,
            "author": uploader,
            "date": info.get("upload_date", ""),
            "resolution": resolution,
            "likes": info.get("like_count", 0),
            "views": info.get("view_count", 0),
            "media_type": "video",
        }]

    def _parse_gallery_dl_output(
        self, raw_output: str, include_images: bool = False
    ) -> list[dict]:
        """
        Parseia a saída do gallery-dl --dump-json.

        gallery-dl emite um array JSON grande no formato:
        [
          [2, { metadados do tweet }],         // Diretório/contexto
          [3, "URL_DIRETA", { metadados }],    // Arquivo de mídia
          ...
        ]

        Tipo 2 = informação do diretório (contexto do tweet)
        Tipo 3 = arquivo de mídia (com URL direta e metadados)
        """
        media_list: list[dict] = []
        seen_ids: set[str] = set()

        try:
            all_entries = json.loads(raw_output)
        except json.JSONDecodeError:
            all_entries = []
            for line in raw_output.strip().split("\n"):
                line = line.strip()
                if not line:
                    continue
                try:
                    all_entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

        if not isinstance(all_entries, list):
            return media_list

        for entry in all_entries:
            if not isinstance(entry, list) or len(entry) < 2:
                continue

            type_id = entry[0]

            if type_id == 3 and len(entry) >= 3:
                direct_url = entry[1] if isinstance(entry[1], str) else ""
                data = entry[2] if isinstance(entry[2], dict) else {}

                ext = str(data.get("extension", "")).lower()
                media_type_field = str(data.get("type", "")).lower()

                is_video = ext in self.VIDEO_EXTENSIONS or media_type_field == "video"
                is_image = ext in self.IMAGE_EXTENSIONS or media_type_field in ("photo", "image")

                if is_video:
                    media_type = "video"
                elif is_image and include_images:
                    media_type = "image"
                else:
                    continue

                tweet_id = str(data.get("tweet_id", "") or data.get("id", ""))
                if not tweet_id:
                    continue

                # Para imagens, cada imagem é única; para vídeos, deduplicar
                dedup_key = f"{tweet_id}_{data.get('num', 0)}" if is_image else tweet_id
                if dedup_key in seen_ids:
                    continue
                seen_ids.add(dedup_key)

                author = data.get("author", {})
                if isinstance(author, dict):
                    username = author.get("name", "i")
                else:
                    username = str(author) if author else "i"

                tweet_url = f"https://twitter.com/{username}/status/{tweet_id}"

                title = data.get("content", "") or data.get("description", "") or "Sem Título"
                title = title.replace("\n", " ").strip()
                if len(title) > 100:
                    title = title[:97] + "..."

                duration = data.get("duration")

                width = data.get("width", 0)
                height = data.get("height", 0)
                resolution = f"{width}x{height}" if width and height else ""

                media_list.append({
                    "id": tweet_id if is_video else f"{tweet_id}_{data.get('num', 0)}",
                    "title": title,
                    "url": tweet_url,
                    "direct_url": direct_url,
                    "thumbnail": "",
                    "duration": duration,
                    "author": username,
                    "date": data.get("date", ""),
                    "resolution": resolution,
                    "likes": data.get("favorite_count", 0),
                    "views": data.get("view_count", 0),
                    "media_type": media_type,
                })

        return media_list

    # ──────────────────────────────────────────────
    #  Download de Thumbnail
    # ──────────────────────────────────────────────
    @staticmethod
    def download_thumbnail(url: str, size: tuple[int, int] = (220, 124)) -> Image.Image | None:
        """
        Baixa uma thumbnail da web e retorna um PIL.Image
        redimensionado no aspect ratio 16:9 padrão de vídeo.
        """
        if not url:
            return None

        try:
            response = requests.get(url, timeout=8)
            response.raise_for_status()
            image = Image.open(io.BytesIO(response.content))
            image = image.resize(size, Image.Resampling.LANCZOS)
            return image
        except Exception:
            return None
