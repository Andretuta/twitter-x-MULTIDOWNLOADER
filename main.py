"""
main.py
────────
Interface gráfica premium do Twitter/X Media Downloader.

Features:
  - Busca de perfis (catálogo via gallery-dl)
  - Suporte a tweet único (via yt-dlp)
  - Download de vídeos e imagens
  - Filtro / Ordenação em tempo real
  - Seleção por critérios (likes, duração, etc.)
  - Exportar lista de URLs para TXT/CSV
  - Histórico de downloads com tags
  - Perfis favoritos com busca rápida
  - Multi-perfil (busca por vários favoritos)
  - Estatísticas e dashboard
  - Agendamento de verificação periódica
  - Notificações de desktop (winotify)
  - Player de vídeo integrado (python-vlc ou fallback)
  - API REST local (Flask)
  - Sistema de plugins extensível
  - Tema escuro permanente
"""

import threading
import os
import sys
import re
import csv
import time
from datetime import datetime
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image

from crawler_engine import CrawlerEngine
from download_manager import DownloadManager
from data_store import DataStore
from api_server import APIServer
from plugin_base import PluginRegistry

# ════════════════════════════════════════════════
#  Constantes de Design
# ════════════════════════════════════════════════
COLORS = {
    "bg_dark":        "#0f1318",
    "surface":        "#171d26",
    "surface_light":  "#1e2736",
    "surface_hover":  "#252f40",
    "border":         "#2a3240",
    "border_light":   "#353f50",
    "accent":         "#3b82f6",
    "accent_hover":   "#5b9cf7",
    "accent_dim":     "#1d3f7a",
    "success":        "#22c55e",
    "success_hover":  "#4ade80",
    "danger":         "#ef4444",
    "danger_hover":   "#f87171",
    "danger_dim":     "#7f1d1d",
    "warning":        "#f59e0b",
    "purple":         "#8b5cf6",
    "purple_dim":     "#4c1d95",
    "text_primary":   "#e8edf4",
    "text_secondary": "#94a3b8",
    "text_muted":     "#4b5563",
}

FONT = "Segoe UI"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# ════════════════════════════════════════════════
#  Utilitários
# ════════════════════════════════════════════════

def _try_notify(title: str, msg: str):
    """Envia notificação de desktop se winotify disponível."""
    try:
        from winotify import Notification
        toast = Notification(
            app_id="𝕏 Media Downloader",
            title=title,
            msg=msg,
            duration="short",
        )
        toast.show()
    except Exception:
        pass


def _fmt_duration(seconds) -> str:
    try:
        s = int(seconds)
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
    except (TypeError, ValueError):
        return ""


def _fmt_number(n) -> str:
    try:
        n = int(n)
        if n >= 1_000_000:
            return f"{n/1_000_000:.1f}M"
        if n >= 1_000:
            return f"{n/1_000:.1f}K"
        return str(n)
    except (TypeError, ValueError):
        return "0"


def _fmt_bytes(b) -> str:
    try:
        b = int(b)
        if b >= 1_073_741_824:
            return f"{b/1_073_741_824:.1f} GB"
        if b >= 1_048_576:
            return f"{b/1_048_576:.1f} MB"
        if b >= 1024:
            return f"{b/1024:.1f} KB"
        return f"{b} B"
    except (TypeError, ValueError):
        return "0 B"


# ════════════════════════════════════════════════
#  Componente: VideoCard
# ════════════════════════════════════════════════
class VideoCard(ctk.CTkFrame):
    """Card visual para uma mídia catalogada."""

    THUMB_SIZE = (180, 101)

    def __init__(self, master, video_data: dict, index: int, on_play=None, on_tag=None, **kw):
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=10,
                         border_width=1, border_color=COLORS["border"], **kw)
        self.video_data = video_data
        self.index = index
        self._ctk_image = None
        self._on_play = on_play
        self._on_tag = on_tag
        self.columnconfigure(2, weight=1)

        self.bind("<Enter>", lambda e: self.configure(
            fg_color=COLORS["surface_hover"], border_color=COLORS["border_light"]))
        self.bind("<Leave>", lambda e: self.configure(
            fg_color=COLORS["surface"], border_color=COLORS["border"]))

        # Checkbox
        self.checkbox_var = ctk.BooleanVar(value=False)
        self.checkbox = ctk.CTkCheckBox(
            self, text="", variable=self.checkbox_var, width=24,
            checkbox_width=20, checkbox_height=20, corner_radius=5,
            fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            border_color=COLORS["text_muted"],
        )
        self.checkbox.grid(row=0, column=0, rowspan=3, padx=(12, 6), pady=10, sticky="n")

        # Thumbnail
        self.thumb_frame = ctk.CTkFrame(
            self, width=self.THUMB_SIZE[0], height=self.THUMB_SIZE[1],
            fg_color=COLORS["surface_light"], corner_radius=8,
        )
        self.thumb_frame.grid(row=0, column=1, rowspan=3, padx=(0, 10), pady=8, sticky="w")
        self.thumb_frame.grid_propagate(False)

        media_type = video_data.get("media_type", "video")
        icon = "🎬" if media_type == "video" else "🖼"
        self.thumb_label = ctk.CTkLabel(
            self.thumb_frame, text=icon, font=(FONT, 26),
            text_color=COLORS["text_muted"],
        )
        self.thumb_label.place(relx=0.5, rely=0.5, anchor="center")

        # Title
        title = video_data.get("title", "Sem título")
        if len(title) > 65:
            title = title[:62] + "..."
        type_badge = "🎬" if media_type == "video" else "🖼"
        self.title_label = ctk.CTkLabel(
            self, text=f"{type_badge}  {title}", font=(FONT, 12, "bold"),
            text_color=COLORS["text_primary"], anchor="w", justify="left",
        )
        self.title_label.grid(row=0, column=2, padx=(0, 8), pady=(10, 1), sticky="sw")

        # Sub-info
        duration = video_data.get("duration")
        dur_str = _fmt_duration(duration) if duration else ""
        resolution = video_data.get("resolution", "")
        likes = video_data.get("likes", 0)
        views = video_data.get("views", 0)

        parts = [f"ID: {video_data.get('id', '?')}"]
        if dur_str:
            parts.append(f"⏱ {dur_str}")
        if resolution:
            parts.append(f"📐 {resolution}")
        if likes:
            parts.append(f"❤ {_fmt_number(likes)}")
        if views:
            parts.append(f"👁 {_fmt_number(views)}")
        author = video_data.get("author", "")
        if author:
            parts.append(f"@{author}")

        self.sub_label = ctk.CTkLabel(
            self, text="  ·  ".join(parts), font=(FONT, 10),
            text_color=COLORS["text_secondary"], anchor="w",
        )
        self.sub_label.grid(row=1, column=2, padx=(0, 8), pady=0, sticky="nw")

        # Action buttons row
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=2, column=2, padx=(0, 8), pady=(2, 8), sticky="ew")
        actions.columnconfigure(3, weight=1)

        if on_play:
            self.btn_play = ctk.CTkButton(
                actions, text="▶", width=30, height=24, corner_radius=5,
                font=(FONT, 12), fg_color=COLORS["accent_dim"],
                hover_color=COLORS["accent"], text_color=COLORS["text_primary"],
                command=lambda: on_play(video_data),
            )
            self.btn_play.grid(row=0, column=0, padx=(0, 3))

        if on_tag:
            self.btn_tag = ctk.CTkButton(
                actions, text="🏷", width=30, height=24, corner_radius=5,
                font=(FONT, 12), fg_color=COLORS["purple_dim"],
                hover_color=COLORS["purple"], text_color=COLORS["text_primary"],
                command=lambda: on_tag(video_data),
            )
            self.btn_tag.grid(row=0, column=1, padx=3)

        # Progress area (hidden)
        self.progress_frame = ctk.CTkFrame(actions, fg_color="transparent")
        self.progress_frame.grid(row=0, column=3, sticky="ew", padx=(6, 0))
        self.progress_frame.columnconfigure(0, weight=1)

        self.progress_bar = ctk.CTkProgressBar(
            self.progress_frame, height=5, corner_radius=3,
            fg_color=COLORS["surface_light"], progress_color=COLORS["accent"],
        )
        self.progress_bar.set(0)
        self.status_label = ctk.CTkLabel(
            self.progress_frame, text="", font=(FONT, 9),
            text_color=COLORS["text_secondary"], anchor="w",
        )
        self._progress_visible = False

    def set_thumbnail(self, pil_image: Image.Image):
        if pil_image:
            self._ctk_image = ctk.CTkImage(
                light_image=pil_image, dark_image=pil_image, size=self.THUMB_SIZE)
            self.thumb_label.configure(image=self._ctk_image, text="")

    def show_progress(self):
        if not self._progress_visible:
            self.progress_bar.grid(row=0, column=0, sticky="ew", pady=(0, 1))
            self.status_label.grid(row=1, column=0, sticky="w")
            self._progress_visible = True

    def update_progress(self, percent: float, status_text: str):
        self.show_progress()
        self.progress_bar.set(max(0.0, min(percent / 100.0, 1.0)))
        self.status_label.configure(text=status_text)

    def mark_complete(self):
        self.show_progress()
        self.progress_bar.configure(progress_color=COLORS["success"])
        self.progress_bar.set(1.0)
        self.status_label.configure(text="✅ Concluído", text_color=COLORS["success"])

    def mark_error(self, msg: str = "Falha"):
        self.show_progress()
        self.progress_bar.configure(progress_color=COLORS["danger"])
        self.status_label.configure(text=f"❌ {msg}", text_color=COLORS["danger"])


# ════════════════════════════════════════════════
#  Componente: HistoryRow
# ════════════════════════════════════════════════
class HistoryRow(ctk.CTkFrame):
    def __init__(self, master, entry: dict, tags: list[str] = None,
                 on_delete=None, on_tag=None, **kw):
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=8,
                         border_width=1, border_color=COLORS["border"], height=52, **kw)
        self.entry = entry
        self.columnconfigure(1, weight=1)
        self.bind("<Enter>", lambda e: self.configure(fg_color=COLORS["surface_hover"]))
        self.bind("<Leave>", lambda e: self.configure(fg_color=COLORS["surface"]))

        status = entry.get("status", "concluído")
        icon = "✅" if status == "concluído" else "❌"
        icon_color = COLORS["success"] if status == "concluído" else COLORS["danger"]

        ctk.CTkLabel(self, text=icon, font=(FONT, 14), text_color=icon_color, width=26
                     ).grid(row=0, column=0, rowspan=2, padx=(10, 4), pady=6)

        title = entry.get("title", "Sem título")
        if len(title) > 55:
            title = title[:52] + "..."
        ctk.CTkLabel(self, text=title, font=(FONT, 11, "bold"),
                     text_color=COLORS["text_primary"], anchor="w"
                     ).grid(row=0, column=1, padx=(0, 6), pady=(8, 0), sticky="w")

        # Sub info
        parts = []
        author = entry.get("author", "")
        if author:
            parts.append(f"@{author}")
        res = entry.get("resolution", "")
        if res:
            parts.append(res)
        date = entry.get("date", "")
        if date:
            parts.append(date)
        if tags:
            parts.append("🏷 " + ", ".join(tags))

        ctk.CTkLabel(self, text="  ·  ".join(parts), font=(FONT, 9),
                     text_color=COLORS["text_muted"], anchor="w"
                     ).grid(row=1, column=1, padx=(0, 6), pady=(0, 8), sticky="w")

        # Action buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=0, column=2, rowspan=2, padx=(0, 8), pady=6)

        if on_tag:
            ctk.CTkButton(
                btn_frame, text="🏷", width=28, height=26, corner_radius=5,
                fg_color="transparent", hover_color=COLORS["purple_dim"],
                text_color=COLORS["text_muted"], font=(FONT, 12),
                command=lambda: on_tag(entry.get("video_id")),
            ).pack(side="left", padx=1)

        if on_delete:
            ctk.CTkButton(
                btn_frame, text="🗑", width=28, height=26, corner_radius=5,
                fg_color="transparent", hover_color=COLORS["danger_dim"],
                text_color=COLORS["text_muted"], font=(FONT, 12),
                command=lambda: on_delete(entry.get("video_id")),
            ).pack(side="left", padx=1)


# ════════════════════════════════════════════════
#  Componente: HeaderBar
# ════════════════════════════════════════════════
class HeaderBar(ctk.CTkFrame):
    def __init__(self, master, on_search, on_load_cookies, favorites, on_fav_select, **kw):
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=10,
                         border_width=1, border_color=COLORS["border"], **kw)
        self._on_search = on_search
        self._on_load_cookies = on_load_cookies
        self.columnconfigure(1, weight=1)

        # Row 0: Logo + cookie status
        ctk.CTkLabel(self, text="𝕏  Media Downloader", font=(FONT, 17, "bold"),
                     text_color=COLORS["text_primary"]
                     ).grid(row=0, column=0, padx=16, pady=(12, 3), sticky="w")

        self.cookie_status = ctk.CTkLabel(
            self, text="⚠ Sem cookies", font=(FONT, 9),
            text_color=COLORS["warning"],
        )
        self.cookie_status.grid(row=0, column=1, columnspan=4, padx=16, pady=(12, 3), sticky="e")

        # Row 1: URL + Favorites + Cookies + Search
        self.url_entry = ctk.CTkEntry(
            self, placeholder_text="URL do perfil ou tweet  (ex: https://x.com/usuario)",
            height=38, corner_radius=8, font=(FONT, 12),
            border_color=COLORS["border"], fg_color=COLORS["surface_light"],
            text_color=COLORS["text_primary"],
        )
        self.url_entry.grid(row=1, column=0, columnspan=2, padx=(16, 6), pady=(2, 12), sticky="ew")
        self.url_entry.bind("<Return>", lambda e: self._on_search())

        # Favorites dropdown
        fav_names = [f["name"] for f in favorites] if favorites else ["Nenhum favorito"]
        self.fav_dropdown = ctk.CTkOptionMenu(
            self, values=fav_names, width=120, height=38,
            corner_radius=8, font=(FONT, 11),
            fg_color=COLORS["surface_light"], button_color=COLORS["border"],
            button_hover_color=COLORS["surface_hover"],
            dropdown_fg_color=COLORS["surface"], dropdown_hover_color=COLORS["surface_hover"],
            text_color=COLORS["text_secondary"],
            command=on_fav_select,
        )
        self.fav_dropdown.grid(row=1, column=2, padx=3, pady=(2, 12))
        self.fav_dropdown.set("⭐ Favoritos")

        self.btn_cookies = ctk.CTkButton(
            self, text="🍪", width=50, height=38, corner_radius=8,
            font=(FONT, 14), fg_color=COLORS["surface_light"],
            hover_color=COLORS["surface_hover"], border_width=1,
            border_color=COLORS["border"], text_color=COLORS["text_secondary"],
            command=self._on_load_cookies,
        )
        self.btn_cookies.grid(row=1, column=3, padx=3, pady=(2, 12))

        self.btn_search = ctk.CTkButton(
            self, text="🔍 Buscar", width=120, height=38, corner_radius=8,
            font=(FONT, 12, "bold"), fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"], command=self._on_search,
        )
        self.btn_search.grid(row=1, column=4, padx=(3, 16), pady=(2, 12))

    def update_favorites(self, favorites: list[dict]):
        names = [f["name"] for f in favorites] if favorites else ["Nenhum favorito"]
        self.fav_dropdown.configure(values=names)
        self.fav_dropdown.set("⭐ Favoritos")

    def set_cookie_loaded(self, filename: str):
        self.cookie_status.configure(text=f"✅ {filename}", text_color=COLORS["success"])

    def set_searching(self, active: bool):
        if active:
            self.btn_search.configure(state="disabled", text="⏳ Buscando...")
        else:
            self.btn_search.configure(state="normal", text="🔍 Buscar")

    def get_url(self) -> str:
        return self.url_entry.get().strip()

    def set_url(self, url: str):
        self.url_entry.delete(0, "end")
        self.url_entry.insert(0, url)


# ════════════════════════════════════════════════
#  Componente: FilterBar
# ════════════════════════════════════════════════
class FilterBar(ctk.CTkFrame):
    """Barra de filtro e ordenação acima dos cards."""

    def __init__(self, master, on_filter_change, on_include_images_change, **kw):
        super().__init__(master, fg_color=COLORS["surface_light"], corner_radius=8,
                         height=38, **kw)
        self._on_filter = on_filter_change
        self.columnconfigure(1, weight=1)

        # Search filter
        self.filter_entry = ctk.CTkEntry(
            self, placeholder_text="🔎 Filtrar por título...",
            height=30, corner_radius=6, font=(FONT, 11),
            border_color=COLORS["border"], fg_color=COLORS["surface"],
            text_color=COLORS["text_primary"],
        )
        self.filter_entry.grid(row=0, column=0, padx=(8, 4), pady=4, sticky="w")
        self.filter_entry.configure(width=200)
        self.filter_entry.bind("<KeyRelease>", lambda e: self._on_filter())

        # Sort dropdown
        self.sort_var = ctk.StringVar(value="Padrão")
        self.sort_menu = ctk.CTkOptionMenu(
            self, variable=self.sort_var,
            values=["Padrão", "❤ Likes ↓", "👁 Views ↓", "⏱ Duração ↓", "📅 Data ↓"],
            width=130, height=30, corner_radius=6, font=(FONT, 11),
            fg_color=COLORS["surface"], button_color=COLORS["border"],
            button_hover_color=COLORS["surface_hover"],
            dropdown_fg_color=COLORS["surface"], dropdown_hover_color=COLORS["surface_hover"],
            text_color=COLORS["text_secondary"],
            command=lambda v: self._on_filter(),
        )
        self.sort_menu.grid(row=0, column=1, padx=4, pady=4, sticky="w")

        # Include images toggle
        self.images_var = ctk.BooleanVar(value=False)
        self.chk_images = ctk.CTkCheckBox(
            self, text="🖼 Imagens", variable=self.images_var,
            width=24, checkbox_width=16, checkbox_height=16, corner_radius=4,
            font=(FONT, 11), fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"], border_color=COLORS["text_muted"],
            text_color=COLORS["text_secondary"],
            command=on_include_images_change,
        )
        self.chk_images.grid(row=0, column=2, padx=(8, 4), pady=4)

        # Counter
        self.counter = ctk.CTkLabel(
            self, text="", font=(FONT, 10), text_color=COLORS["text_muted"],
        )
        self.counter.grid(row=0, column=3, padx=(4, 10), pady=4, sticky="e")

    def get_filter_text(self) -> str:
        return self.filter_entry.get().strip().lower()

    def get_sort_key(self) -> str:
        return self.sort_var.get()


# ════════════════════════════════════════════════
#  Componente: ToolBar
# ════════════════════════════════════════════════
class ToolBar(ctk.CTkFrame):
    def __init__(self, master, on_select_all, on_deselect, on_download,
                 on_choose_folder, on_rename, on_export, on_filter_select, on_add_fav, **kw):
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=10,
                         border_width=1, border_color=COLORS["border"], **kw)

        # Row 0: Actions
        row0 = ctk.CTkFrame(self, fg_color="transparent")
        row0.pack(fill="x", padx=12, pady=(8, 0))

        for i, (text, cmd, w) in enumerate([
            ("☑ Todos", on_select_all, 80),
            ("☐ Limpar", on_deselect, 78),
        ]):
            ctk.CTkButton(
                row0, text=text, width=w, height=30, corner_radius=7,
                font=(FONT, 10), fg_color=COLORS["surface_light"],
                hover_color=COLORS["surface_hover"], border_width=1,
                border_color=COLORS["border"], text_color=COLORS["text_secondary"],
                command=cmd,
            ).pack(side="left", padx=2)

        # Separator
        ctk.CTkFrame(row0, fg_color=COLORS["border"], width=1, height=22).pack(side="left", padx=6)

        ctk.CTkButton(
            row0, text="📁 Pasta", width=78, height=30, corner_radius=7,
            font=(FONT, 10), fg_color=COLORS["surface_light"],
            hover_color=COLORS["surface_hover"], border_width=1,
            border_color=COLORS["border"], text_color=COLORS["text_secondary"],
            command=on_choose_folder,
        ).pack(side="left", padx=2)

        self.rename_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            row0, text="Renomear", variable=self.rename_var,
            width=24, checkbox_width=16, checkbox_height=16, corner_radius=4,
            font=(FONT, 10), fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"], border_color=COLORS["text_muted"],
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(8, 2))

        ctk.CTkButton(
            row0, text="✏ Renomear", width=90, height=30, corner_radius=7,
            font=(FONT, 10), fg_color=COLORS["surface_light"],
            hover_color=COLORS["surface_hover"], border_width=1,
            border_color=COLORS["border"], text_color=COLORS["text_secondary"],
            command=on_rename,
        ).pack(side="left", padx=2)

        ctk.CTkFrame(row0, fg_color=COLORS["border"], width=1, height=22).pack(side="left", padx=6)

        ctk.CTkButton(
            row0, text="📤 Exportar", width=88, height=30, corner_radius=7,
            font=(FONT, 10), fg_color=COLORS["surface_light"],
            hover_color=COLORS["surface_hover"], border_width=1,
            border_color=COLORS["border"], text_color=COLORS["text_secondary"],
            command=on_export,
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            row0, text="🎯 Seleção", width=82, height=30, corner_radius=7,
            font=(FONT, 10), fg_color=COLORS["surface_light"],
            hover_color=COLORS["surface_hover"], border_width=1,
            border_color=COLORS["border"], text_color=COLORS["text_secondary"],
            command=on_filter_select,
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            row0, text="⭐", width=32, height=30, corner_radius=7,
            font=(FONT, 12), fg_color=COLORS["surface_light"],
            hover_color=COLORS["warning"], border_width=1,
            border_color=COLORS["border"], text_color=COLORS["warning"],
            command=on_add_fav,
        ).pack(side="left", padx=2)

        # Row 1: Threads + Download
        row1 = ctk.CTkFrame(self, fg_color="transparent")
        row1.pack(fill="x", padx=12, pady=(4, 8))
        row1.columnconfigure(1, weight=1)

        tg = ctk.CTkFrame(row1, fg_color="transparent")
        tg.grid(row=0, column=0, sticky="w")
        self.lbl_threads = ctk.CTkLabel(
            tg, text="⚡ 5", font=(FONT, 10), text_color=COLORS["text_secondary"],
        )
        self.lbl_threads.pack(side="left", padx=(0, 4))
        self.thread_slider = ctk.CTkSlider(
            tg, from_=1, to=10, number_of_steps=9, width=100, height=12,
            fg_color=COLORS["surface_light"], progress_color=COLORS["accent"],
            button_color=COLORS["accent"], button_hover_color=COLORS["accent_hover"],
            command=lambda v: self.lbl_threads.configure(text=f"⚡ {int(v)}"),
        )
        self.thread_slider.set(5)
        self.thread_slider.pack(side="left")

        self.btn_download = ctk.CTkButton(
            row1, text="⬇  BAIXAR SELECIONADOS", width=200, height=36,
            corner_radius=8, font=(FONT, 12, "bold"),
            fg_color=COLORS["success"], hover_color=COLORS["success_hover"],
            command=on_download,
        )
        self.btn_download.grid(row=0, column=1, sticky="e")

    def get_max_threads(self) -> int:
        return int(self.thread_slider.get())

    def set_downloading(self, active: bool):
        if active:
            self.btn_download.configure(state="disabled", text="⏳ Baixando...")
        else:
            self.btn_download.configure(state="normal", text="⬇  BAIXAR SELECIONADOS")

    def is_rename_enabled(self) -> bool:
        return self.rename_var.get()


# ════════════════════════════════════════════════
#  Dialog: Tag Editor
# ════════════════════════════════════════════════
class TagDialog(ctk.CTkToplevel):
    def __init__(self, master, video_id: str, current_tags: list[str],
                 all_tags: list[str], on_save=None):
        super().__init__(master)
        self.title("🏷 Gerenciar Tags")
        self.geometry("380x320")
        self.configure(fg_color=COLORS["bg_dark"])
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()

        self._video_id = video_id
        self._on_save = on_save

        ctk.CTkLabel(self, text=f"Tags para ID: {video_id}", font=(FONT, 13, "bold"),
                     text_color=COLORS["text_primary"]).pack(padx=16, pady=(16, 8))

        # Existing tags
        self.tag_frame = ctk.CTkScrollableFrame(
            self, height=120, fg_color=COLORS["surface"],
            corner_radius=8, scrollbar_button_color=COLORS["border"],
        )
        self.tag_frame.pack(fill="x", padx=16, pady=4)

        self.tag_vars: dict[str, ctk.BooleanVar] = {}
        display_tags = sorted(set(all_tags + current_tags))
        if not display_tags:
            display_tags = ["download", "favorito", "importante", "assistir-depois", "compartilhar"]

        for tag in display_tags:
            var = ctk.BooleanVar(value=tag in current_tags)
            self.tag_vars[tag] = var
            ctk.CTkCheckBox(
                self.tag_frame, text=tag, variable=var, font=(FONT, 11),
                fg_color=COLORS["purple"], hover_color=COLORS["purple_dim"],
                border_color=COLORS["text_muted"], text_color=COLORS["text_secondary"],
                checkbox_width=16, checkbox_height=16, corner_radius=4,
            ).pack(anchor="w", padx=8, pady=2)

        # New tag input
        add_frame = ctk.CTkFrame(self, fg_color="transparent")
        add_frame.pack(fill="x", padx=16, pady=(8, 4))

        self.new_tag_entry = ctk.CTkEntry(
            add_frame, placeholder_text="Nova tag...", height=32,
            corner_radius=6, font=(FONT, 11), fg_color=COLORS["surface_light"],
            border_color=COLORS["border"], text_color=COLORS["text_primary"],
        )
        self.new_tag_entry.pack(side="left", fill="x", expand=True, padx=(0, 4))

        ctk.CTkButton(
            add_frame, text="+", width=32, height=32, corner_radius=6,
            font=(FONT, 14, "bold"), fg_color=COLORS["purple"],
            hover_color=COLORS["purple_dim"], command=self._add_new_tag,
        ).pack(side="left")

        # Save
        ctk.CTkButton(
            self, text="💾 Salvar", height=34, corner_radius=8,
            font=(FONT, 12, "bold"), fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"], command=self._save,
        ).pack(fill="x", padx=16, pady=(8, 16))

    def _add_new_tag(self):
        tag = self.new_tag_entry.get().strip().lower().replace(" ", "-")
        if tag and tag not in self.tag_vars:
            var = ctk.BooleanVar(value=True)
            self.tag_vars[tag] = var
            ctk.CTkCheckBox(
                self.tag_frame, text=tag, variable=var, font=(FONT, 11),
                fg_color=COLORS["purple"], hover_color=COLORS["purple_dim"],
                border_color=COLORS["text_muted"], text_color=COLORS["text_secondary"],
                checkbox_width=16, checkbox_height=16, corner_radius=4,
            ).pack(anchor="w", padx=8, pady=2)
            self.new_tag_entry.delete(0, "end")

    def _save(self):
        selected = [tag for tag, var in self.tag_vars.items() if var.get()]
        if self._on_save:
            self._on_save(self._video_id, selected)
        self.destroy()


# ════════════════════════════════════════════════
#  Dialog: Seleção por Filtro
# ════════════════════════════════════════════════
class FilterSelectDialog(ctk.CTkToplevel):
    def __init__(self, master, on_apply=None):
        super().__init__(master)
        self.title("🎯 Seleção por Critérios")
        self.geometry("360x300")
        self.configure(fg_color=COLORS["bg_dark"])
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()
        self._on_apply = on_apply

        ctk.CTkLabel(self, text="Selecionar vídeos que atendam:", font=(FONT, 13, "bold"),
                     text_color=COLORS["text_primary"]).pack(padx=16, pady=(16, 12))

        form = ctk.CTkFrame(self, fg_color=COLORS["surface"], corner_radius=8)
        form.pack(fill="x", padx=16, pady=4)

        # Min likes
        r = ctk.CTkFrame(form, fg_color="transparent")
        r.pack(fill="x", padx=12, pady=(10, 4))
        ctk.CTkLabel(r, text="❤ Likes mínimos:", font=(FONT, 11),
                     text_color=COLORS["text_secondary"]).pack(side="left")
        self.min_likes = ctk.CTkEntry(r, width=80, height=28, corner_radius=6,
                                       font=(FONT, 11), fg_color=COLORS["surface_light"],
                                       border_color=COLORS["border"],
                                       text_color=COLORS["text_primary"])
        self.min_likes.pack(side="right")
        self.min_likes.insert(0, "0")

        # Min views
        r2 = ctk.CTkFrame(form, fg_color="transparent")
        r2.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(r2, text="👁 Views mínimas:", font=(FONT, 11),
                     text_color=COLORS["text_secondary"]).pack(side="left")
        self.min_views = ctk.CTkEntry(r2, width=80, height=28, corner_radius=6,
                                       font=(FONT, 11), fg_color=COLORS["surface_light"],
                                       border_color=COLORS["border"],
                                       text_color=COLORS["text_primary"])
        self.min_views.pack(side="right")
        self.min_views.insert(0, "0")

        # Min duration
        r3 = ctk.CTkFrame(form, fg_color="transparent")
        r3.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(r3, text="⏱ Duração mín (seg):", font=(FONT, 11),
                     text_color=COLORS["text_secondary"]).pack(side="left")
        self.min_dur = ctk.CTkEntry(r3, width=80, height=28, corner_radius=6,
                                     font=(FONT, 11), fg_color=COLORS["surface_light"],
                                     border_color=COLORS["border"],
                                     text_color=COLORS["text_primary"])
        self.min_dur.pack(side="right")
        self.min_dur.insert(0, "0")

        # Media type
        r4 = ctk.CTkFrame(form, fg_color="transparent")
        r4.pack(fill="x", padx=12, pady=(4, 10))
        ctk.CTkLabel(r4, text="Tipo:", font=(FONT, 11),
                     text_color=COLORS["text_secondary"]).pack(side="left")
        self.type_var = ctk.StringVar(value="Todos")
        ctk.CTkOptionMenu(
            r4, variable=self.type_var, values=["Todos", "Vídeos", "Imagens"],
            width=100, height=28, corner_radius=6, font=(FONT, 11),
            fg_color=COLORS["surface_light"], button_color=COLORS["border"],
            dropdown_fg_color=COLORS["surface"],
            text_color=COLORS["text_secondary"],
        ).pack(side="right")

        # Apply
        ctk.CTkButton(
            self, text="✅ Aplicar Seleção", height=34, corner_radius=8,
            font=(FONT, 12, "bold"), fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"], command=self._apply,
        ).pack(fill="x", padx=16, pady=(12, 16))

    def _apply(self):
        try:
            criteria = {
                "min_likes": int(self.min_likes.get() or 0),
                "min_views": int(self.min_views.get() or 0),
                "min_duration": int(self.min_dur.get() or 0),
                "media_type": self.type_var.get(),
            }
        except ValueError:
            criteria = {"min_likes": 0, "min_views": 0, "min_duration": 0, "media_type": "Todos"}
        if self._on_apply:
            self._on_apply(criteria)
        self.destroy()


# ════════════════════════════════════════════════
#  Video Player Window
# ════════════════════════════════════════════════
class VideoPlayerWindow(ctk.CTkToplevel):
    """Player de vídeo — usa python-vlc se disponível, senão abre com player do sistema."""

    def __init__(self, master, file_path: str):
        super().__init__(master)
        self.title("▶ Player")
        self.geometry("720x480")
        self.configure(fg_color="#000000")
        self.transient(master)

        self._file_path = file_path
        self._vlc_player = None

        try:
            import vlc
            self._setup_vlc(vlc, file_path)
        except ImportError:
            self._setup_fallback(file_path)

    def _setup_vlc(self, vlc_module, file_path: str):
        """Configura player VLC embarcado."""
        # Video frame
        self.video_frame = ctk.CTkFrame(self, fg_color="#000000", corner_radius=0)
        self.video_frame.pack(fill="both", expand=True)

        # Controls
        controls = ctk.CTkFrame(self, fg_color=COLORS["surface"], height=50, corner_radius=0)
        controls.pack(fill="x", side="bottom")

        self._instance = vlc_module.Instance()
        self._vlc_player = self._instance.media_player_new()

        media = self._instance.media_new(file_path)
        self._vlc_player.set_media(media)

        self.update()
        if sys.platform == "win32":
            self._vlc_player.set_hwnd(self.video_frame.winfo_id())

        # Seek slider
        self._seek_var = ctk.DoubleVar(value=0)
        self._seek = ctk.CTkSlider(
            controls, from_=0, to=1000, variable=self._seek_var,
            width=300, height=12, fg_color=COLORS["surface_light"],
            progress_color=COLORS["accent"], button_color=COLORS["accent"],
            command=self._on_seek,
        )
        self._seek.pack(side="left", fill="x", expand=True, padx=8, pady=12)

        for text, cmd in [("⏮", self._rewind), ("⏯", self._toggle_play), ("⏭", self._forward)]:
            ctk.CTkButton(
                controls, text=text, width=36, height=30, corner_radius=6,
                font=(FONT, 14), fg_color=COLORS["surface_light"],
                hover_color=COLORS["accent"], command=cmd,
            ).pack(side="left", padx=2, pady=8)

        self._vlc_player.play()
        self._update_seek_loop()

    def _setup_fallback(self, file_path: str):
        """Fallback: abre com player do sistema."""
        ctk.CTkLabel(
            self, text=f"🎬 Abrindo com player do sistema...\n\n{os.path.basename(file_path)}",
            font=(FONT, 14), text_color=COLORS["text_primary"], justify="center",
        ).pack(expand=True)

        try:
            os.startfile(file_path)
        except Exception:
            ctk.CTkLabel(
                self, text="❌ Não foi possível abrir o arquivo",
                font=(FONT, 12), text_color=COLORS["danger"],
            ).pack()

    def _toggle_play(self):
        if self._vlc_player:
            self._vlc_player.pause()

    def _rewind(self):
        if self._vlc_player:
            pos = max(0, self._vlc_player.get_position() - 0.05)
            self._vlc_player.set_position(pos)

    def _forward(self):
        if self._vlc_player:
            pos = min(1, self._vlc_player.get_position() + 0.05)
            self._vlc_player.set_position(pos)

    def _on_seek(self, val):
        if self._vlc_player:
            self._vlc_player.set_position(float(val) / 1000.0)

    def _update_seek_loop(self):
        if self._vlc_player and self.winfo_exists():
            pos = self._vlc_player.get_position()
            if pos >= 0:
                self._seek_var.set(pos * 1000)
            self.after(500, self._update_seek_loop)

    def destroy(self):
        if self._vlc_player:
            self._vlc_player.stop()
        super().destroy()


# ════════════════════════════════════════════════
#  App Principal
# ════════════════════════════════════════════════
class TwitterDownloaderApp(ctk.CTk):

    def __init__(self):
        super().__init__()
        self.title("𝕏 Media Downloader")
        self.geometry("1100x800")
        self.minsize(900, 650)
        self.configure(fg_color=COLORS["bg_dark"])

        # Data
        self.store = DataStore()
        self.crawler = CrawlerEngine()
        self.cards: list[VideoCard] = []
        self._all_media_data: list[dict] = []
        self.save_path = self.store.setting_get("save_path",
                         os.path.join(os.path.expanduser("~"), "Downloads", "twitter_videos"))

        # API Server
        self.api = APIServer(self.store, port=self.store.setting_get("api_port", 5199))
        self.api.on_search_request = lambda url: self.after(0, lambda: self._api_search(url))

        # Scheduler
        self._scheduler_active = False
        self._scheduler_timer = None
        self._last_search_url = ""

        # Player window ref
        self._player_window = None

        # Layout
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Header
        self.header = HeaderBar(
            self, on_search=self._cmd_search, on_load_cookies=self._cmd_load_cookies,
            favorites=self.store.favorites_get_all(), on_fav_select=self._cmd_fav_select,
        )
        self.header.grid(row=0, column=0, padx=12, pady=(12, 4), sticky="ew")

        # Tabview
        self.tabview = ctk.CTkTabview(
            self, fg_color=COLORS["bg_dark"], corner_radius=8,
            border_width=1, border_color=COLORS["border"],
            segmented_button_fg_color=COLORS["surface"],
            segmented_button_selected_color=COLORS["accent"],
            segmented_button_selected_hover_color=COLORS["accent_hover"],
            segmented_button_unselected_color=COLORS["surface"],
            segmented_button_unselected_hover_color=COLORS["surface_hover"],
        )
        self.tabview.grid(row=1, column=0, padx=12, pady=4, sticky="nsew")

        self.tab_search = self.tabview.add("🔍 Buscar")
        self.tab_history = self.tabview.add("📜 Histórico")
        self.tab_panel = self.tabview.add("📊 Painel")
        self.tabview.set("🔍 Buscar")
        self.tabview.configure(command=self._on_tab_change)

        self._setup_search_tab()
        self._setup_history_tab()
        self._setup_panel_tab()

        # Toolbar
        self.toolbar = ToolBar(
            self, on_select_all=self._cmd_select_all,
            on_deselect=self._cmd_deselect_all, on_download=self._cmd_download,
            on_choose_folder=self._cmd_choose_folder, on_rename=self._cmd_rename_files,
            on_export=self._cmd_export, on_filter_select=self._cmd_filter_select,
            on_add_fav=self._cmd_add_favorite,
        )
        self.toolbar.grid(row=2, column=0, padx=12, pady=(4, 12), sticky="ew")

        # Start API if enabled
        if self.store.setting_get("api_enabled", False):
            try:
                self.api.start()
            except Exception:
                pass

        # Start scheduler if enabled
        if self.store.setting_get("scheduler_enabled", False):
            url = self.store.setting_get("scheduler_url", "")
            if url:
                self._last_search_url = url
                self._start_scheduler()

        self._update_counter_loop()

    # ────────────────────────────────────────
    #  Tab Setup
    # ────────────────────────────────────────

    def _setup_search_tab(self):
        self.tab_search.columnconfigure(0, weight=1)
        self.tab_search.rowconfigure(1, weight=1)

        # Filter bar
        self.filter_bar = FilterBar(
            self.tab_search, on_filter_change=self._apply_filters,
            on_include_images_change=lambda: None,
        )
        self.filter_bar.grid(row=0, column=0, sticky="ew", padx=2, pady=(2, 4))

        self.scroll_area = ctk.CTkScrollableFrame(
            self.tab_search, fg_color=COLORS["bg_dark"], corner_radius=0,
            scrollbar_button_color=COLORS["border"],
            scrollbar_button_hover_color=COLORS["text_muted"],
        )
        self.scroll_area.grid(row=1, column=0, sticky="nsew")
        self.scroll_area.columnconfigure(0, weight=1)

        self._empty_label = ctk.CTkLabel(
            self.scroll_area, text="Cole a URL de um perfil ou tweet do 𝕏\ne clique em Buscar.",
            font=(FONT, 13), text_color=COLORS["text_muted"], justify="center",
        )
        self._empty_label.grid(row=0, column=0, pady=80)

        self.search_spinner = ctk.CTkProgressBar(
            self.tab_search, mode="indeterminate", height=3, corner_radius=0,
            fg_color=COLORS["bg_dark"], progress_color=COLORS["accent"],
            indeterminate_speed=1.2,
        )

    def _setup_history_tab(self):
        self.tab_history.columnconfigure(0, weight=1)
        self.tab_history.rowconfigure(1, weight=1)

        top = ctk.CTkFrame(self.tab_history, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=4, pady=(4, 4))
        top.columnconfigure(1, weight=1)

        self.hist_search = ctk.CTkEntry(
            top, placeholder_text="🔎 Buscar no histórico...",
            height=30, width=200, corner_radius=6, font=(FONT, 11),
            fg_color=COLORS["surface_light"], border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
        )
        self.hist_search.grid(row=0, column=0, padx=(0, 4))
        self.hist_search.bind("<KeyRelease>", lambda e: self._refresh_history_view())

        self.hist_stats = ctk.CTkLabel(
            top, text="", font=(FONT, 11), text_color=COLORS["text_secondary"],
        )
        self.hist_stats.grid(row=0, column=1, sticky="w", padx=8)

        ctk.CTkButton(
            top, text="📤 Exportar", width=88, height=30, corner_radius=7,
            font=(FONT, 10), fg_color=COLORS["surface_light"],
            hover_color=COLORS["surface_hover"], border_width=1,
            border_color=COLORS["border"], text_color=COLORS["text_secondary"],
            command=self._cmd_export_history,
        ).grid(row=0, column=2, padx=2)

        ctk.CTkButton(
            top, text="🗑 Limpar", width=80, height=30, corner_radius=7,
            font=(FONT, 10), fg_color=COLORS["surface_light"],
            hover_color=COLORS["danger_dim"], border_width=1,
            border_color=COLORS["border"], text_color=COLORS["text_secondary"],
            command=self._cmd_clear_history,
        ).grid(row=0, column=3, padx=2)

        self.hist_scroll = ctk.CTkScrollableFrame(
            self.tab_history, fg_color=COLORS["bg_dark"], corner_radius=0,
            scrollbar_button_color=COLORS["border"],
        )
        self.hist_scroll.grid(row=1, column=0, sticky="nsew")
        self.hist_scroll.columnconfigure(0, weight=1)

    def _setup_panel_tab(self):
        self.tab_panel.columnconfigure(0, weight=1)
        self.tab_panel.columnconfigure(1, weight=1)
        self.tab_panel.rowconfigure(1, weight=1)

        # ── Left: Stats ──
        stats_frame = ctk.CTkFrame(self.tab_panel, fg_color=COLORS["surface"], corner_radius=10,
                                    border_width=1, border_color=COLORS["border"])
        stats_frame.grid(row=0, column=0, rowspan=2, padx=(4, 4), pady=4, sticky="nsew")

        ctk.CTkLabel(stats_frame, text="📊 Estatísticas", font=(FONT, 14, "bold"),
                     text_color=COLORS["text_primary"]).pack(padx=14, pady=(14, 8), anchor="w")

        self.stats_container = ctk.CTkScrollableFrame(
            stats_frame, fg_color="transparent", scrollbar_button_color=COLORS["border"],
        )
        self.stats_container.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # ── Right top: Favorites ──
        fav_frame = ctk.CTkFrame(self.tab_panel, fg_color=COLORS["surface"], corner_radius=10,
                                  border_width=1, border_color=COLORS["border"])
        fav_frame.grid(row=0, column=1, padx=(4, 4), pady=(4, 2), sticky="nsew")

        fav_header = ctk.CTkFrame(fav_frame, fg_color="transparent")
        fav_header.pack(fill="x", padx=14, pady=(14, 4))

        ctk.CTkLabel(fav_header, text="⭐ Favoritos", font=(FONT, 14, "bold"),
                     text_color=COLORS["text_primary"]).pack(side="left")

        ctk.CTkButton(
            fav_header, text="🔍 Buscar Todos", width=110, height=28,
            corner_radius=6, font=(FONT, 10),
            fg_color=COLORS["accent_dim"], hover_color=COLORS["accent"],
            text_color=COLORS["text_primary"],
            command=self._cmd_search_all_favorites,
        ).pack(side="right")

        self.fav_scroll = ctk.CTkScrollableFrame(
            fav_frame, fg_color="transparent", height=150,
            scrollbar_button_color=COLORS["border"],
        )
        self.fav_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.fav_scroll.columnconfigure(0, weight=1)

        # ── Right bottom: Settings ──
        settings_frame = ctk.CTkFrame(self.tab_panel, fg_color=COLORS["surface"], corner_radius=10,
                                       border_width=1, border_color=COLORS["border"])
        settings_frame.grid(row=1, column=1, padx=(4, 4), pady=(2, 4), sticky="nsew")

        ctk.CTkLabel(settings_frame, text="⚙ Configurações", font=(FONT, 14, "bold"),
                     text_color=COLORS["text_primary"]).pack(padx=14, pady=(14, 8), anchor="w")

        settings_inner = ctk.CTkScrollableFrame(
            settings_frame, fg_color="transparent", scrollbar_button_color=COLORS["border"],
        )
        settings_inner.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Notifications
        self.notif_var = ctk.BooleanVar(value=self.store.setting_get("notifications_enabled", True))
        ctk.CTkCheckBox(
            settings_inner, text="🔔 Notificações de desktop", variable=self.notif_var,
            font=(FONT, 11), fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            border_color=COLORS["text_muted"], text_color=COLORS["text_secondary"],
            checkbox_width=16, checkbox_height=16, corner_radius=4,
            command=lambda: self.store.setting_set("notifications_enabled", self.notif_var.get()),
        ).pack(anchor="w", padx=8, pady=4)

        # API toggle
        self.api_var = ctk.BooleanVar(value=self.store.setting_get("api_enabled", False))
        api_row = ctk.CTkFrame(settings_inner, fg_color="transparent")
        api_row.pack(fill="x", padx=8, pady=4)
        ctk.CTkCheckBox(
            api_row, text="🌐 API REST local", variable=self.api_var,
            font=(FONT, 11), fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            border_color=COLORS["text_muted"], text_color=COLORS["text_secondary"],
            checkbox_width=16, checkbox_height=16, corner_radius=4,
            command=self._toggle_api,
        ).pack(side="left")
        self.api_status_lbl = ctk.CTkLabel(
            api_row, text="(porta 5199)", font=(FONT, 9),
            text_color=COLORS["text_muted"],
        )
        self.api_status_lbl.pack(side="left", padx=8)

        # Scheduler
        sched_row = ctk.CTkFrame(settings_inner, fg_color="transparent")
        sched_row.pack(fill="x", padx=8, pady=4)
        self.sched_var = ctk.BooleanVar(value=self.store.setting_get("scheduler_enabled", False))
        ctk.CTkCheckBox(
            sched_row, text="⏰ Auto-verificar", variable=self.sched_var,
            font=(FONT, 11), fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            border_color=COLORS["text_muted"], text_color=COLORS["text_secondary"],
            checkbox_width=16, checkbox_height=16, corner_radius=4,
            command=self._toggle_scheduler,
        ).pack(side="left")

        self.sched_interval = ctk.CTkEntry(
            sched_row, width=50, height=26, corner_radius=5,
            font=(FONT, 10), fg_color=COLORS["surface_light"],
            border_color=COLORS["border"], text_color=COLORS["text_primary"],
        )
        self.sched_interval.pack(side="left", padx=4)
        self.sched_interval.insert(0, str(self.store.setting_get("scheduler_interval", 15)))

        ctk.CTkLabel(sched_row, text="min", font=(FONT, 10),
                     text_color=COLORS["text_muted"]).pack(side="left")

        self.sched_status = ctk.CTkLabel(
            settings_inner, text="", font=(FONT, 9), text_color=COLORS["text_muted"],
        )
        self.sched_status.pack(anchor="w", padx=8, pady=(0, 4))

        # Plugins
        ctk.CTkLabel(settings_inner, text="🧩 Plugins", font=(FONT, 12, "bold"),
                     text_color=COLORS["text_primary"]).pack(anchor="w", padx=8, pady=(8, 4))

        for plugin in PluginRegistry.get_all():
            ctk.CTkLabel(
                settings_inner,
                text=f"  {plugin.icon}  {plugin.name}  (built-in)",
                font=(FONT, 10), text_color=COLORS["text_secondary"],
            ).pack(anchor="w", padx=16, pady=1)

    # ────────────────────────────────────────
    #  Tab Change
    # ────────────────────────────────────────

    def _on_tab_change(self):
        current = self.tabview.get()
        if "Histórico" in current:
            self._refresh_history_view()
            self.toolbar.grid_forget()
        elif "Painel" in current:
            self._refresh_panel()
            self.toolbar.grid_forget()
        else:
            self.toolbar.grid(row=2, column=0, padx=12, pady=(4, 12), sticky="ew")

    # ────────────────────────────────────────
    #  Refresh Views
    # ────────────────────────────────────────

    def _refresh_history_view(self):
        for w in self.hist_scroll.winfo_children():
            w.destroy()

        entries = self.store.history_get_all()
        search = self.hist_search.get().strip().lower() if self.hist_search.get() else ""

        if search:
            entries = [e for e in entries if search in e.get("title", "").lower()
                       or search in e.get("author", "").lower()]

        self.hist_stats.configure(text=f"📋 {len(entries)} download(s)")

        if not entries:
            ctk.CTkLabel(
                self.hist_scroll, text="Nenhum download encontrado.",
                font=(FONT, 12), text_color=COLORS["text_muted"],
            ).grid(row=0, column=0, pady=60)
            return

        for i, entry in enumerate(entries):
            tags = self.store.tags_get(entry.get("video_id", ""))
            row = HistoryRow(
                self.hist_scroll, entry, tags=tags,
                on_delete=self._cmd_delete_history,
                on_tag=lambda vid: self._open_tag_dialog(vid),
            )
            row.grid(row=i, column=0, padx=2, pady=1, sticky="ew")

    def _refresh_panel(self):
        # Stats
        for w in self.stats_container.winfo_children():
            w.destroy()

        stats = self.store.stats_get()

        stat_items = [
            ("📥 Downloads", str(stats.get("total_downloaded", 0))),
            ("❌ Erros", str(stats.get("total_errors", 0))),
            ("🔍 Perfis varridos", str(stats.get("profiles_scanned", 0))),
            ("📅 Usando desde", stats.get("first_use", "—")),
            ("📋 No histórico", str(self.store.history_count)),
            ("⭐ Favoritos", str(self.store.favorites_count)),
            ("🏷 Tags únicas", str(len(self.store.tags_get_all_unique()))),
        ]

        for label, value in stat_items:
            row = ctk.CTkFrame(self.stats_container, fg_color=COLORS["surface_light"],
                               corner_radius=6, height=36)
            row.pack(fill="x", pady=2, padx=4)
            row.columnconfigure(1, weight=1)
            ctk.CTkLabel(row, text=label, font=(FONT, 11),
                         text_color=COLORS["text_secondary"]).grid(row=0, column=0, padx=10, pady=6, sticky="w")
            ctk.CTkLabel(row, text=value, font=(FONT, 12, "bold"),
                         text_color=COLORS["text_primary"]).grid(row=0, column=1, padx=10, pady=6, sticky="e")

        # Top authors
        top_authors = self.store.stats_get_top_authors(5)
        if top_authors:
            ctk.CTkLabel(self.stats_container, text="👤 Top Autores", font=(FONT, 12, "bold"),
                         text_color=COLORS["text_primary"]).pack(anchor="w", padx=8, pady=(12, 4))
            for author, count in top_authors:
                r = ctk.CTkFrame(self.stats_container, fg_color=COLORS["surface_light"],
                                 corner_radius=6, height=28)
                r.pack(fill="x", pady=1, padx=4)
                r.columnconfigure(1, weight=1)
                ctk.CTkLabel(r, text=f"@{author}", font=(FONT, 10),
                             text_color=COLORS["text_secondary"]).grid(row=0, column=0, padx=10, pady=4, sticky="w")
                ctk.CTkLabel(r, text=str(count), font=(FONT, 10, "bold"),
                             text_color=COLORS["accent"]).grid(row=0, column=1, padx=10, pady=4, sticky="e")

        # Downloads by date
        by_date = self.store.stats_get_history_by_date()
        if by_date:
            ctk.CTkLabel(self.stats_container, text="📅 Por Data", font=(FONT, 12, "bold"),
                         text_color=COLORS["text_primary"]).pack(anchor="w", padx=8, pady=(12, 4))
            for date, count in sorted(by_date.items(), reverse=True)[:7]:
                r = ctk.CTkFrame(self.stats_container, fg_color=COLORS["surface_light"],
                                 corner_radius=6, height=28)
                r.pack(fill="x", pady=1, padx=4)
                r.columnconfigure(1, weight=1)
                ctk.CTkLabel(r, text=date, font=(FONT, 10),
                             text_color=COLORS["text_secondary"]).grid(row=0, column=0, padx=10, pady=4, sticky="w")
                ctk.CTkLabel(r, text=str(count), font=(FONT, 10, "bold"),
                             text_color=COLORS["accent"]).grid(row=0, column=1, padx=10, pady=4, sticky="e")

        # Favorites
        for w in self.fav_scroll.winfo_children():
            w.destroy()

        favs = self.store.favorites_get_all()
        if not favs:
            ctk.CTkLabel(self.fav_scroll, text="Nenhum favorito.\nUse ⭐ na toolbar para adicionar.",
                         font=(FONT, 11), text_color=COLORS["text_muted"], justify="center"
                         ).grid(row=0, column=0, pady=30)
        else:
            for i, fav in enumerate(favs):
                fr = ctk.CTkFrame(self.fav_scroll, fg_color=COLORS["surface_light"],
                                  corner_radius=6, height=36)
                fr.grid(row=i, column=0, sticky="ew", padx=2, pady=1)
                fr.columnconfigure(0, weight=1)
                fr.bind("<Enter>", lambda e, f=fr: f.configure(fg_color=COLORS["surface_hover"]))
                fr.bind("<Leave>", lambda e, f=fr: f.configure(fg_color=COLORS["surface_light"]))

                ctk.CTkLabel(fr, text=f"⭐ {fav['name']}", font=(FONT, 11, "bold"),
                             text_color=COLORS["text_primary"], anchor="w"
                             ).grid(row=0, column=0, padx=10, pady=6, sticky="w")

                btn_frame = ctk.CTkFrame(fr, fg_color="transparent")
                btn_frame.grid(row=0, column=1, padx=4, pady=4)

                url_ref = fav["url"]
                ctk.CTkButton(
                    btn_frame, text="🔍", width=28, height=24, corner_radius=5,
                    fg_color="transparent", hover_color=COLORS["accent_dim"],
                    text_color=COLORS["text_secondary"], font=(FONT, 11),
                    command=lambda u=url_ref: self._search_single_fav(u),
                ).pack(side="left", padx=1)

                ctk.CTkButton(
                    btn_frame, text="🗑", width=28, height=24, corner_radius=5,
                    fg_color="transparent", hover_color=COLORS["danger_dim"],
                    text_color=COLORS["text_muted"], font=(FONT, 11),
                    command=lambda u=url_ref: self._cmd_remove_fav(u),
                ).pack(side="left", padx=1)

    # ────────────────────────────────────────
    #  Filtering & Sorting
    # ────────────────────────────────────────

    def _apply_filters(self):
        """Aplica filtro de texto e ordenação aos cards."""
        filter_text = self.filter_bar.get_filter_text()
        sort_key = self.filter_bar.get_sort_key()

        # Filter
        filtered = self._all_media_data
        if filter_text:
            filtered = [d for d in filtered
                        if filter_text in d.get("title", "").lower()
                        or filter_text in str(d.get("id", "")).lower()
                        or filter_text in d.get("author", "").lower()]

        # Sort
        if "Likes" in sort_key:
            filtered.sort(key=lambda d: d.get("likes", 0) or 0, reverse=True)
        elif "Views" in sort_key:
            filtered.sort(key=lambda d: d.get("views", 0) or 0, reverse=True)
        elif "Duração" in sort_key:
            filtered.sort(key=lambda d: d.get("duration", 0) or 0, reverse=True)
        elif "Data" in sort_key:
            filtered.sort(key=lambda d: str(d.get("date", "")), reverse=True)

        self._rebuild_cards(filtered)

    def _rebuild_cards(self, data: list[dict]):
        """Reconstrói os cards na UI."""
        for w in self.scroll_area.winfo_children():
            w.destroy()
        self.cards.clear()

        if not data:
            ctk.CTkLabel(
                self.scroll_area, text="Nenhum resultado com esses filtros.",
                font=(FONT, 12), text_color=COLORS["text_muted"],
            ).grid(row=0, column=0, pady=60)
            return

        for i, item in enumerate(data):
            card = VideoCard(
                self.scroll_area, item, i,
                on_play=self._cmd_play_video,
                on_tag=lambda d: self._open_tag_dialog(d.get("id", "")),
            )
            card.grid(row=i, column=0, padx=3, pady=2, sticky="ew")
            self.cards.append(card)

            thumb_url = item.get("thumbnail")
            if thumb_url:
                threading.Thread(target=self._bg_load_thumb, args=(card, thumb_url), daemon=True).start()

        self.filter_bar.counter.configure(text=f"{len(data)} resultados")

    # ────────────────────────────────────────
    #  Comandos
    # ────────────────────────────────────────

    def _cmd_load_cookies(self):
        fp = filedialog.askopenfilename(
            title="Selecione cookies.txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if fp:
            self.crawler.cookies_file = fp
            self.header.set_cookie_loaded(os.path.basename(fp))

    def _cmd_choose_folder(self):
        folder = filedialog.askdirectory(title="Pasta de destino", initialdir=self.save_path)
        if folder:
            self.save_path = folder
            self.store.setting_set("save_path", folder)

    def _cmd_search(self):
        url = self.header.get_url()
        if not url:
            messagebox.showwarning("Aviso", "Insira uma URL primeiro.")
            return
        self._do_search(url)

    def _do_search(self, url: str):
        self.tabview.set("🔍 Buscar")
        self._on_tab_change()
        self.header.set_searching(True)
        self._clear_grid()
        self._show_spinner(True)
        self._last_search_url = url
        self.store.stats_increment_scans()

        include_images = self.filter_bar.images_var.get()
        threading.Thread(target=self._bg_catalog, args=(url, include_images), daemon=True).start()

    def _cmd_fav_select(self, name: str):
        """Quando seleciona um favorito no dropdown."""
        if name == "⭐ Favoritos" or name == "Nenhum favorito":
            return
        for fav in self.store.favorites_get_all():
            if fav["name"] == name:
                self.header.set_url(fav["url"])
                break

    def _cmd_select_all(self):
        for c in self.cards:
            c.checkbox_var.set(True)

    def _cmd_deselect_all(self):
        for c in self.cards:
            c.checkbox_var.set(False)

    def _cmd_download(self):
        selected = [c for c in self.cards if c.checkbox_var.get()]
        if not selected:
            messagebox.showinfo("Aviso", "Nenhum vídeo selecionado.")
            return

        self.toolbar.set_downloading(True)
        max_t = self.toolbar.get_max_threads()
        dm = DownloadManager(max_workers=max_t, cookies_file=self.crawler.cookies_file)

        tasks = []
        for card in selected:
            cr = card

            def mkp(c):
                def cb(pct, txt):
                    self.after(0, lambda p=pct, t=txt: c.update_progress(p, t))
                return cb

            def mkc(c):
                def cb():
                    self.after(0, c.mark_complete)
                    self.store.history_add(
                        url=c.video_data.get("url", ""),
                        title=c.video_data.get("title", "Sem título"),
                        video_id=c.video_data.get("id", ""),
                        author=c.video_data.get("author", ""),
                        status="concluído", file_path=self.save_path,
                        resolution=c.video_data.get("resolution", ""),
                    )
                return cb

            def mke(c):
                def cb(msg):
                    self.after(0, lambda m=msg: c.mark_error(m))
                    self.store.history_add(
                        url=c.video_data.get("url", ""),
                        title=c.video_data.get("title", "Sem título"),
                        video_id=c.video_data.get("id", ""),
                        author=c.video_data.get("author", ""),
                        status="erro",
                        resolution=c.video_data.get("resolution", ""),
                    )
                return cb

            custom_name = None
            if self.toolbar.is_rename_enabled():
                title = cr.video_data.get("title", "")
                vid_id = cr.video_data.get("id", "video")
                if title and title != "Sem Título":
                    custom_name = f"{title} [{vid_id}]"

            tasks.append({
                "url": cr.video_data.get("url", ""),
                "id": cr.video_data.get("id", "video"),
                "custom_filename": custom_name,
                "on_progress": mkp(cr),
                "on_complete": mkc(cr),
                "on_error": mke(cr),
            })

        def all_done():
            self.after(0, lambda: self.toolbar.set_downloading(False))
            count = len(selected)
            self.after(0, lambda: messagebox.showinfo(
                "Concluído", f"{count} download(s) finalizado(s)!\nSalvos em: {self.save_path}"))
            if self.store.setting_get("notifications_enabled", True):
                _try_notify("Download Concluído", f"{count} arquivo(s) baixado(s)")

        threading.Thread(target=dm.start_batch, args=(tasks, self.save_path, all_done), daemon=True).start()

    def _cmd_rename_files(self):
        if not self.cards:
            messagebox.showinfo("Aviso", "Busque vídeos primeiro.")
            return
        renamed = 0
        errors = []
        for card in self.cards:
            vid_id = card.video_data.get("id", "")
            title = card.video_data.get("title", "")
            if not vid_id or not title or title == "Sem Título":
                continue
            try:
                files = os.listdir(self.save_path)
            except FileNotFoundError:
                break
            for fn in files:
                if vid_id in fn:
                    old = os.path.join(self.save_path, fn)
                    if not os.path.isfile(old):
                        continue
                    _, ext = os.path.splitext(fn)
                    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', title)
                    safe = re.sub(r'\s+', ' ', safe).strip()[:150]
                    new = os.path.join(self.save_path, f"{safe} [{vid_id}]{ext}")
                    if old != new:
                        try:
                            os.rename(old, new)
                            renamed += 1
                        except OSError as e:
                            errors.append(str(e)[:60])
                    break
        msg = f"✅ {renamed} renomeado(s)."
        if errors:
            msg += f"\n❌ {len(errors)} erro(s)"
        messagebox.showinfo("Renomear", msg)

    def _cmd_export(self):
        """Exporta URLs dos vídeos para TXT ou CSV."""
        if not self.cards:
            messagebox.showinfo("Aviso", "Nenhum vídeo para exportar.")
            return

        fp = filedialog.asksaveasfilename(
            title="Exportar lista",
            defaultextension=".txt",
            filetypes=[("Text", "*.txt"), ("CSV", "*.csv")],
        )
        if not fp:
            return

        selected = [c for c in self.cards if c.checkbox_var.get()]
        items = selected if selected else self.cards

        try:
            if fp.endswith(".csv"):
                with open(fp, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(["ID", "Título", "URL", "Autor", "Likes", "Views", "Tipo"])
                    for c in items:
                        d = c.video_data
                        writer.writerow([
                            d.get("id"), d.get("title"), d.get("url"),
                            d.get("author"), d.get("likes"), d.get("views"),
                            d.get("media_type", "video"),
                        ])
            else:
                with open(fp, "w", encoding="utf-8") as f:
                    for c in items:
                        f.write(c.video_data.get("url", "") + "\n")

            messagebox.showinfo("Exportado", f"✅ {len(items)} itens exportados para:\n{fp}")
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    def _cmd_export_history(self):
        """Exporta histórico para CSV."""
        entries = self.store.history_get_all()
        if not entries:
            return

        fp = filedialog.asksaveasfilename(
            title="Exportar histórico", defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
        )
        if not fp:
            return

        try:
            with open(fp, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Data", "Título", "Autor", "URL", "Status", "Resolução"])
                for e in entries:
                    writer.writerow([
                        e.get("date"), e.get("title"), e.get("author"),
                        e.get("url"), e.get("status"), e.get("resolution"),
                    ])
            messagebox.showinfo("Exportado", f"✅ {len(entries)} entradas exportadas.")
        except Exception as ex:
            messagebox.showerror("Erro", str(ex))

    def _cmd_filter_select(self):
        """Abre diálogo de seleção por critérios."""
        FilterSelectDialog(self, on_apply=self._apply_filter_selection)

    def _apply_filter_selection(self, criteria: dict):
        """Seleciona cards que atendem aos critérios."""
        min_likes = criteria.get("min_likes", 0)
        min_views = criteria.get("min_views", 0)
        min_dur = criteria.get("min_duration", 0)
        media_type = criteria.get("media_type", "Todos")

        count = 0
        for card in self.cards:
            d = card.video_data
            match = True
            if d.get("likes", 0) < min_likes:
                match = False
            if d.get("views", 0) < min_views:
                match = False
            if (d.get("duration") or 0) < min_dur:
                match = False
            if media_type == "Vídeos" and d.get("media_type") != "video":
                match = False
            if media_type == "Imagens" and d.get("media_type") != "image":
                match = False
            card.checkbox_var.set(match)
            if match:
                count += 1

        messagebox.showinfo("Seleção", f"✅ {count} item(ns) selecionado(s)")

    def _cmd_add_favorite(self):
        """Adiciona URL atual aos favoritos."""
        url = self.header.get_url()
        if not url:
            messagebox.showwarning("Aviso", "Insira uma URL primeiro.")
            return
        # Extrair nome do perfil da URL
        match = re.search(r'(?:twitter\.com|x\.com)/(\w+)', url)
        name = match.group(1) if match else url[:30]
        self.store.favorite_add(name, url)
        self.header.update_favorites(self.store.favorites_get_all())
        messagebox.showinfo("Favorito", f"⭐ @{name} adicionado aos favoritos!")

    def _cmd_remove_fav(self, url: str):
        self.store.favorite_remove(url)
        self.header.update_favorites(self.store.favorites_get_all())
        self._refresh_panel()

    def _cmd_clear_history(self):
        if self.store.history_count == 0:
            return
        if messagebox.askyesno("Confirmar", "Limpar todo o histórico?"):
            self.store.history_clear()
            self._refresh_history_view()

    def _cmd_delete_history(self, video_id: str):
        self.store.history_remove(video_id)
        self._refresh_history_view()

    def _cmd_play_video(self, video_data: dict):
        """Abre o player de vídeo."""
        vid_id = video_data.get("id", "")
        # Procurar arquivo baixado
        file_path = None
        try:
            for fn in os.listdir(self.save_path):
                if vid_id in fn:
                    fp = os.path.join(self.save_path, fn)
                    if os.path.isfile(fp):
                        file_path = fp
                        break
        except FileNotFoundError:
            pass

        if not file_path:
            messagebox.showinfo("Aviso", "Arquivo não encontrado.\nBaixe o vídeo primeiro.")
            return

        if self._player_window is None or not self._player_window.winfo_exists():
            self._player_window = VideoPlayerWindow(self, file_path)
        else:
            self._player_window.destroy()
            self._player_window = VideoPlayerWindow(self, file_path)

    def _cmd_search_all_favorites(self):
        """Multi-perfil: busca todos os favoritos sequencialmente."""
        favs = self.store.favorites_get_all()
        if not favs:
            messagebox.showinfo("Aviso", "Nenhum favorito salvo.")
            return

        if not messagebox.askyesno("Multi-perfil",
                                    f"Buscar vídeos de {len(favs)} perfil(s) favoritos?\nIsso pode demorar."):
            return

        self.tabview.set("🔍 Buscar")
        self._on_tab_change()
        self.header.set_searching(True)
        self._clear_grid()
        self._show_spinner(True)

        urls = [f["url"] for f in favs]
        include_images = self.filter_bar.images_var.get()
        threading.Thread(target=self._bg_multi_catalog, args=(urls, include_images), daemon=True).start()

    def _search_single_fav(self, url: str):
        """Busca um favorito específico."""
        self.header.set_url(url)
        self._do_search(url)

    def _open_tag_dialog(self, video_id: str):
        current = self.store.tags_get(video_id)
        all_tags = self.store.tags_get_all_unique()
        TagDialog(self, video_id, current, all_tags,
                  on_save=lambda vid, tags: self.store.tags_set(vid, tags))

    def _api_search(self, url: str):
        self.header.set_url(url)
        self._do_search(url)

    # ────────────────────────────────────────
    #  Scheduler
    # ────────────────────────────────────────

    def _toggle_scheduler(self):
        enabled = self.sched_var.get()
        self.store.setting_set("scheduler_enabled", enabled)
        if enabled:
            self._start_scheduler()
        else:
            self._stop_scheduler()

    def _start_scheduler(self):
        self._scheduler_active = True
        try:
            interval = int(self.sched_interval.get()) * 60
        except ValueError:
            interval = 15 * 60
        self.store.setting_set("scheduler_interval", interval // 60)
        self.sched_status.configure(text=f"Próxima verificação em {interval//60} min",
                                     text_color=COLORS["success"])
        self._schedule_next(interval)

    def _stop_scheduler(self):
        self._scheduler_active = False
        if self._scheduler_timer:
            self.after_cancel(self._scheduler_timer)
        self.sched_status.configure(text="Desativado", text_color=COLORS["text_muted"])

    def _schedule_next(self, delay_sec: int):
        if not self._scheduler_active:
            return
        self._scheduler_timer = self.after(delay_sec * 1000, self._scheduler_tick)

    def _scheduler_tick(self):
        if not self._scheduler_active:
            return
        url = self._last_search_url or self.store.setting_get("scheduler_url", "")
        if url:
            self.store.setting_set("scheduler_url", url)
            self._do_search(url)
        try:
            interval = int(self.sched_interval.get()) * 60
        except ValueError:
            interval = 15 * 60
        self._schedule_next(interval)

    # ────────────────────────────────────────
    #  API toggle
    # ────────────────────────────────────────

    def _toggle_api(self):
        enabled = self.api_var.get()
        self.store.setting_set("api_enabled", enabled)
        if enabled:
            try:
                self.api.start()
                self.api_status_lbl.configure(
                    text=f"✅ Ativo em http://127.0.0.1:{self.api.port}",
                    text_color=COLORS["success"],
                )
            except Exception as e:
                self.api_status_lbl.configure(text=f"❌ {e}", text_color=COLORS["danger"])
        else:
            self.api.stop()
            self.api_status_lbl.configure(text="Desativado", text_color=COLORS["text_muted"])

    # ────────────────────────────────────────
    #  Background Workers
    # ────────────────────────────────────────

    def _bg_catalog(self, url: str, include_images: bool = False):
        try:
            if CrawlerEngine.is_single_tweet(url):
                data = self.crawler.get_single_tweet_metadata(url)
            else:
                data = self.crawler.get_media_metadata(url, include_images=include_images)
            self.after(0, lambda: self._populate_grid(data))
        except PermissionError as e:
            self.after(0, lambda: messagebox.showerror("Autenticação", str(e)))
        except ConnectionError as e:
            self.after(0, lambda: messagebox.showerror("Conexão", str(e)))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Erro", str(e)))
        finally:
            self.after(0, lambda: self.header.set_searching(False))
            self.after(0, lambda: self._show_spinner(False))

    def _bg_multi_catalog(self, urls: list[str], include_images: bool = False):
        """Busca múltiplos perfis sequencialmente."""
        all_data = []
        for url in urls:
            try:
                if CrawlerEngine.is_single_tweet(url):
                    data = self.crawler.get_single_tweet_metadata(url)
                else:
                    data = self.crawler.get_media_metadata(url, include_images=include_images)
                all_data.extend(data)
            except Exception:
                continue

        self.after(0, lambda: self._populate_grid(all_data))
        self.after(0, lambda: self.header.set_searching(False))
        self.after(0, lambda: self._show_spinner(False))
        if self.store.setting_get("notifications_enabled", True):
            _try_notify("Busca Multi-perfil", f"{len(all_data)} mídias encontradas em {len(urls)} perfis")

    def _bg_load_thumb(self, card: VideoCard, thumb_url: str):
        img = CrawlerEngine.download_thumbnail(thumb_url, size=VideoCard.THUMB_SIZE)
        if img:
            self.after(0, lambda: card.set_thumbnail(img))

    # ────────────────────────────────────────
    #  UI Helpers
    # ────────────────────────────────────────

    def _clear_grid(self):
        for w in self.scroll_area.winfo_children():
            w.destroy()
        self.cards.clear()
        self._all_media_data.clear()

    def _show_spinner(self, show: bool):
        if show:
            self.search_spinner.grid(row=2, column=0, sticky="ew", pady=0)
            self.search_spinner.lift()
            self.search_spinner.start()
        else:
            self.search_spinner.stop()
            self.search_spinner.grid_forget()

    def _populate_grid(self, data: list[dict]):
        self._clear_grid()
        self._all_media_data = list(data)

        if not data:
            ctk.CTkLabel(
                self.scroll_area,
                text="Nenhuma mídia encontrada.\n\n"
                     "• O perfil pode não ter vídeos\n"
                     "• Cookies expirados\n"
                     "• Perfil privado",
                font=(FONT, 12), text_color=COLORS["warning"], justify="center",
            ).grid(row=0, column=0, pady=60)
            return

        self._rebuild_cards(data)

    def _update_counter_loop(self):
        total = len(self.cards)
        selected = sum(1 for c in self.cards if c.checkbox_var.get())
        self.filter_bar.counter.configure(text=f"📊 {total} mídias · {selected} selecionados")
        self.after(500, self._update_counter_loop)


# ════════════════════════════════════════════════
#  Entrypoint
# ════════════════════════════════════════════════
if __name__ == "__main__":
    app = TwitterDownloaderApp()
    app.mainloop()
