"""
download_manager.py
────────────────────
Gerenciador de downloads concorrentes usando ThreadPoolExecutor.
Cada worker usa yt-dlp com progress_hooks para reportar
progresso individualmente de volta para a GUI via callbacks.
"""

import os
import concurrent.futures
import yt_dlp
from typing import Callable


class DownloadTask:
    """Representa uma tarefa de download individual."""

    def __init__(
        self,
        video_url: str,
        video_id: str,
        save_path: str,
        cookies_file: str | None = None,
        custom_filename: str | None = None,
        on_progress: Callable[[float, str], None] | None = None,
        on_complete: Callable[[], None] | None = None,
        on_error: Callable[[str], None] | None = None,
    ):
        self.video_url = video_url
        self.video_id = video_id
        self.save_path = save_path
        self.cookies_file = cookies_file
        self.custom_filename = custom_filename
        self.on_progress = on_progress
        self.on_complete = on_complete
        self.on_error = on_error

    def execute(self):
        """Executa o download de um único vídeo com progress hooks."""

        def _progress_hook(d: dict):
            if d["status"] == "downloading":
                # Tentar extrair percentual numérico
                percent_str = d.get("_percent_str", "0%")
                try:
                    percent = float(percent_str.replace("%", "").strip())
                except (ValueError, TypeError):
                    # Fallback: calcular pelo downloaded/total
                    downloaded = d.get("downloaded_bytes", 0)
                    total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
                    percent = (downloaded / total * 100) if total > 0 else 0.0

                speed = d.get("_speed_str", "?")
                eta = d.get("_eta_str", "?")
                status_text = f"{percent:.0f}%  •  {speed}  •  ETA {eta}"

                if self.on_progress:
                    self.on_progress(percent, status_text)

            elif d["status"] == "finished":
                if self.on_progress:
                    self.on_progress(100.0, "Finalizando...")

        # Definir template de nome do arquivo
        if self.custom_filename:
            safe_name = self._sanitize_filename(self.custom_filename)
            outtmpl = os.path.join(self.save_path, f"{safe_name}.%(ext)s")
        else:
            outtmpl = os.path.join(self.save_path, "%(id)s.%(ext)s")

        ydl_opts = {
            "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "outtmpl": outtmpl,
            "progress_hooks": [_progress_hook],
            "quiet": True,
            "no_warnings": True,
            "ignoreerrors": False,
            "noprogress": False,
            "merge_output_format": "mp4",
        }

        if self.cookies_file:
            ydl_opts["cookiefile"] = self.cookies_file

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([self.video_url])

            if self.on_complete:
                self.on_complete()

        except Exception as e:
            error_msg = str(e)
            if "login" in error_msg.lower() or "cookie" in error_msg.lower():
                error_msg = "Cookie expirado"
            elif len(error_msg) > 60:
                error_msg = error_msg[:57] + "..."

            if self.on_error:
                self.on_error(error_msg)

    @staticmethod
    def _sanitize_filename(name: str) -> str:
        """Remove caracteres inválidos para nomes de arquivo no Windows/Linux."""
        import re
        # Remover caracteres proibidos
        safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', name)
        # Substituir quebras de linha e tabs por espaço
        safe = re.sub(r'[\n\r\t]+', ' ', safe)
        # Remover espaços duplicados
        safe = re.sub(r'\s+', ' ', safe).strip()
        # Limitar tamanho
        if len(safe) > 150:
            safe = safe[:147] + "..."
        return safe or "video"


class DownloadManager:
    """
    Fila de downloads concorrentes.
    Dispara N workers (configurável) e reporta progresso
    individual via callbacks por tarefa.
    """

    def __init__(self, max_workers: int = 5, cookies_file: str | None = None):
        self.max_workers = max_workers
        self.cookies_file = cookies_file
        self._executor: concurrent.futures.ThreadPoolExecutor | None = None
        self._futures: list[concurrent.futures.Future] = []

    def start_batch(
        self,
        tasks: list[dict],
        save_path: str,
        on_all_done: Callable[[], None] | None = None,
    ):
        """
        Inicia o download em lote.

        tasks: lista de dicts com chaves:
          - url: str
          - id: str
          - on_progress: Callable[[float, str], None]
          - on_complete: Callable[[], None]
          - on_error: Callable[[str], None]
        """
        os.makedirs(save_path, exist_ok=True)

        self._executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=self.max_workers
        )
        self._futures = []

        for task_data in tasks:
            dt = DownloadTask(
                video_url=task_data["url"],
                video_id=task_data["id"],
                save_path=save_path,
                cookies_file=self.cookies_file,
                custom_filename=task_data.get("custom_filename"),
                on_progress=task_data.get("on_progress"),
                on_complete=task_data.get("on_complete"),
                on_error=task_data.get("on_error"),
            )
            future = self._executor.submit(dt.execute)
            self._futures.append(future)

        # Esperar tudo terminar e disparar callback final
        concurrent.futures.wait(self._futures)

        if on_all_done:
            on_all_done()

    def shutdown(self):
        """Desliga o executor se estiver ativo."""
        if self._executor:
            self._executor.shutdown(wait=False, cancel_futures=True)
