"""Overlay minimalista translúcido estilo iOS glass com modos, follow-up, config e stealth."""

from __future__ import annotations

import ctypes
import re
import threading
import tkinter as tk
from pathlib import Path

from config import AppConfig, load_config, save_config
from providers import query_provider

BG = "#0c0c10"
SURFACE = "#14141b"
BORDER = "#282833"
FG = "#f4f4f6"
MUTED = "#8b8b99"
HOVER = "#1e1e29"
BADGE_BG = "#0f2e24"
BADGE_FG = "#34d399"
ACCENT = "#252536"
PROVIDERS = ["gemini", "openrouter", "ollama"]
PROVIDER_LABELS = {"gemini": "Gemini", "openrouter": "OpenRouter", "ollama": "Ollama"}


def _apply_window_effects(root: tk.Tk, stealth: bool) -> None:
    """Aplica cantos arredondados DWM e modo stealth (WDA_EXCLUDEFROMCAPTURE)."""
    root.update_idletasks()
    try:
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()
        dwmapi = ctypes.windll.dwmapi
        round_pref = ctypes.c_int(2)
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(round_pref), ctypes.sizeof(round_pref))
        border_bgr = ctypes.c_int(0x003A3A46)
        dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(border_bgr), ctypes.sizeof(border_bgr))
        affinity = 0x11 if stealth else 0x00
        ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, affinity)
    except Exception:
        pass


def _split_badge(text: str) -> tuple[str | None, str]:
    """Extrai a linha de destaque ('Alternativa correta: ...') para o badge esmeralda."""
    lines = text.strip().splitlines()
    if not lines:
        return None, ""
    first = re.sub(r"[*_`#]", "", lines[0]).strip()
    if re.match(r"^(alternativa|resposta)\s+correta\s*[:\-]", first, re.IGNORECASE):
        body = "\n".join(lines[1:]).lstrip("\n")
        return first, body
    return None, text.strip()


def _insert_markdown(widget: tk.Text, text: str) -> None:
    """Renderiza negrito (**texto**) e código (`code`) de forma limpa sem asteriscos."""
    token_re = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")
    pos = 0
    for match in token_re.finditer(text):
        if match.start() > pos:
            widget.insert(tk.END, text[pos : match.start()])
        tok = match.group(0)
        if tok.startswith("**"):
            widget.insert(tk.END, tok[2:-2], "bold")
        else:
            widget.insert(tk.END, f" {tok[1:-1]} ", "code")
        pos = match.end()
    if pos < len(text):
        widget.insert(tk.END, text[pos:])


class StudyOverlay:
    """Janela flutuante minimalista com resposta, follow-up e painel de configurações."""

    def __init__(
        self,
        image_path: Path | None,
        initial_text: str | None = None,
        auto_close_ms: int | None = None,
    ) -> None:
        self.image_path = image_path
        self.cfg: AppConfig = load_config()
        self.history: list[tuple[str, str]] = []
        self.last_text = initial_text or ""
        self.in_settings = False

        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", self.cfg.opacity)
        self.root.configure(bg=BORDER)

        w, h = 540, 420
        screen_w, screen_h = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        if (
            self.cfg.window_x is not None
            and self.cfg.window_y is not None
            and 0 <= self.cfg.window_x <= max(0, screen_w - 80)
            and 0 <= self.cfg.window_y <= max(0, screen_h - 80)
        ):
            sx, sy = self.cfg.window_x, self.cfg.window_y
        else:
            sx = (screen_w - w) // 2
            sy = (screen_h - h) // 3
        self.root.geometry(f"{w}x{h}+{sx}+{sy}")

        self.shell = tk.Frame(self.root, bg=BG)
        self.shell.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        self._build_topbar()
        self.content_host = tk.Frame(self.shell, bg=BG)
        self.content_host.pack(fill=tk.BOTH, expand=True)

        self._build_answer_view()
        self._build_settings_view()
        self._build_footer()

        self.root.bind("<Escape>", lambda _e: self._close())
        self.root.bind_all("<Button-2>", lambda _e: self._close())
        _apply_window_effects(self.root, self.cfg.stealth_mode)

        if initial_text is not None:
            self._render_answer(initial_text)
        elif self.image_path is not None:
            self._fetch_answer()

        if auto_close_ms is not None:
            self.root.after(auto_close_ms, self._close)

    def _save_position(self) -> None:
        self.cfg.window_x = self.root.winfo_x()
        self.cfg.window_y = self.root.winfo_y()
        save_config(self.cfg)

    def _close(self) -> None:
        self._save_position()
        self.root.destroy()

    def _make_icon_btn(self, parent: tk.Widget, text: str, cmd, font_size: int = 9) -> tk.Label:
        btn = tk.Label(
            parent, text=text, bg=BG, fg=MUTED, font=("Segoe UI", font_size),
            padx=7, pady=2, cursor="hand2",
        )
        btn.bind("<Button-1>", lambda _e: cmd())
        btn.bind("<Enter>", lambda _e: btn.configure(bg=HOVER, fg=FG))
        btn.bind("<Leave>", lambda _e: btn.configure(bg=BG, fg=MUTED))
        return btn

    def _build_topbar(self) -> None:
        top = tk.Frame(self.shell, bg=BG, height=32)
        top.pack(fill=tk.X, padx=12, pady=(8, 2))
        drag = {"x": 0, "y": 0}

        def start(e: tk.Event) -> None:
            drag["x"], drag["y"] = e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y()

        def move(e: tk.Event) -> None:
            self.root.geometry(f"+{e.x_root - drag['x']}+{e.y_root - drag['y']}")

        top.bind("<ButtonPress-1>", start)
        top.bind("<B1-Motion>", move)
        top.bind("<ButtonRelease-1>", lambda _e: self._save_position())

        pill = tk.Frame(top, bg="#2c2c38", width=36, height=4)
        pill.place(relx=0.5, rely=0.5, anchor="center")
        pill.bind("<ButtonPress-1>", start)
        pill.bind("<B1-Motion>", move)
        pill.bind("<ButtonRelease-1>", lambda _e: self._save_position())

        self._make_icon_btn(top, "✕", self._close, 10).pack(side=tk.RIGHT)
        self.copy_btn = self._make_icon_btn(top, "Copiar", self._copy_answer, 9)
        self.copy_btn.pack(side=tk.RIGHT, padx=(0, 2))
        self.cfg_btn = self._make_icon_btn(top, "⚙", self._toggle_settings, 10)
        self.cfg_btn.pack(side=tk.LEFT)

    def _build_answer_view(self) -> None:
        self.answer_frame = tk.Frame(self.content_host, bg=BG)
        self.answer_frame.pack(fill=tk.BOTH, expand=True)

        self.badge_wrap = tk.Frame(self.answer_frame, bg=BG)
        self.badge_lbl = tk.Label(
            self.badge_wrap, text="", bg=BADGE_BG, fg=BADGE_FG,
            font=("Segoe UI Semibold", 10), padx=10, pady=4,
        )
        self.badge_lbl.pack(anchor="w")

        self.text_area = tk.Text(
            self.answer_frame, wrap=tk.WORD, bg=BG, fg=FG, insertbackground=FG,
            selectbackground="#2c2c3c", font=("Segoe UI", 10), relief=tk.FLAT,
            borderwidth=0, highlightthickness=0, padx=18, pady=8, spacing1=2, spacing2=3, spacing3=4,
        )
        self.text_area.tag_configure("bold", font=("Segoe UI Semibold", 10), foreground="#ffffff")
        self.text_area.tag_configure("code", font=("Consolas", 9), background="#1a1a24", foreground="#a5f3fc")
        self.text_area.tag_configure("user_q", font=("Segoe UI Semibold", 9), foreground=MUTED)
        self.text_area.pack(fill=tk.BOTH, expand=True)
        self.text_area.bind("<MouseWheel>", self._on_wheel)

    def _build_settings_view(self) -> None:
        self.settings_frame = tk.Frame(self.content_host, bg=BG, padx=18, pady=6)

        tk.Label(
            self.settings_frame, text="Instruções personalizadas (Prompt)",
            bg=BG, fg=MUTED, font=("Segoe UI", 9),
        ).pack(anchor="w")

        self.prompt_input = tk.Text(
            self.settings_frame, height=5, wrap=tk.WORD, bg=SURFACE, fg=FG,
            insertbackground=FG, font=("Segoe UI", 9), relief=tk.FLAT, padx=10, pady=8,
            highlightthickness=1, highlightbackground=BORDER, highlightcolor="#3f3f52",
        )
        self.prompt_input.pack(fill=tk.X, pady=(4, 10))

        row = tk.Frame(self.settings_frame, bg=BG)
        row.pack(fill=tk.X, pady=(0, 8))
        tk.Label(row, text="Modelo:", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.model_var = tk.StringVar()
        tk.Entry(
            row, textvariable=self.model_var, bg=SURFACE, fg=FG, insertbackground=FG,
            font=("Segoe UI", 9), relief=tk.FLAT, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor="#3f3f52",
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 0), ipady=3)

        self.stealth_var = tk.BooleanVar(value=self.cfg.stealth_mode)
        tk.Checkbutton(
            self.settings_frame, text="Modo Stealth (ocultar de prints e gravações)",
            variable=self.stealth_var, bg=BG, fg=FG, selectcolor=SURFACE,
            activebackground=BG, activeforeground=FG, font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(2, 10))

        save_btn = tk.Label(
            self.settings_frame, text="Salvar configurações", bg=BADGE_BG, fg=BADGE_FG,
            font=("Segoe UI Semibold", 9), padx=12, pady=5, cursor="hand2",
        )
        save_btn.pack(anchor="e")
        save_btn.bind("<Button-1>", lambda _e: self._save_settings())

    def _build_footer(self) -> None:
        foot = tk.Frame(self.shell, bg=SURFACE, padx=12, pady=8)
        foot.pack(fill=tk.X, side=tk.BOTTOM)

        modes_row = tk.Frame(foot, bg=SURFACE)
        modes_row.pack(fill=tk.X, pady=(0, 6))

        self.mode_btns: dict[str, tk.Label] = {}
        for key, label in (("direto", "Direto"), ("explicar", "Explicar"), ("traduzir", "Traduzir")):
            lbl = tk.Label(
                modes_row, text=label, font=("Segoe UI", 8), padx=8, pady=3, cursor="hand2"
            )
            lbl.pack(side=tk.LEFT, padx=(0, 4))
            lbl.bind("<Button-1>", lambda _e, m=key: self._select_mode(m))
            self.mode_btns[key] = lbl

        self.provider_btn = tk.Label(
            modes_row, text="", bg=ACCENT, fg=FG, font=("Segoe UI", 8),
            padx=8, pady=3, cursor="hand2",
        )
        self.provider_btn.pack(side=tk.RIGHT)
        self.provider_btn.bind("<Button-1>", lambda _e: self._cycle_provider())
        self._refresh_footer_pills()

        self.followup_var = tk.StringVar()
        entry = tk.Entry(
            foot, textvariable=self.followup_var, bg=BG, fg=FG, insertbackground=FG,
            font=("Segoe UI", 9), relief=tk.FLAT, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor="#3f3f52",
        )
        entry.pack(fill=tk.X, ipady=4)
        entry.insert(0, "Perguntar follow-up sobre esta imagem...")
        entry.configure(fg=MUTED)

        def on_focus_in(_e: tk.Event) -> None:
            if entry.get() == "Perguntar follow-up sobre esta imagem...":
                entry.delete(0, tk.END)
                entry.configure(fg=FG)

        def on_focus_out(_e: tk.Event) -> None:
            if not entry.get().strip():
                entry.insert(0, "Perguntar follow-up sobre esta imagem...")
                entry.configure(fg=MUTED)

        entry.bind("<FocusIn>", on_focus_in)
        entry.bind("<FocusOut>", on_focus_out)
        entry.bind("<Return>", lambda _e: self._send_followup(entry))

    def _refresh_footer_pills(self) -> None:
        for key, lbl in self.mode_btns.items():
            active = key == self.cfg.mode
            lbl.configure(bg=ACCENT if active else SURFACE, fg=FG if active else MUTED)
        self.provider_btn.configure(text=f"{PROVIDER_LABELS.get(self.cfg.provider, self.cfg.provider)} ▾")

    def _on_wheel(self, e: tk.Event) -> str:
        self.text_area.yview_scroll(int(-1 * (e.delta / 120)), "units")
        return "break"

    def _copy_answer(self) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(self.last_text)
        self.copy_btn.configure(text="✓", fg=BADGE_FG)
        self.root.after(1400, lambda: self.copy_btn.configure(text="Copiar", fg=MUTED))

    def _active_model(self) -> str:
        return getattr(self.cfg, f"{self.cfg.provider}_model")

    def _toggle_settings(self) -> None:
        self.in_settings = not self.in_settings
        if self.in_settings:
            self.answer_frame.pack_forget()
            self.prompt_input.delete("1.0", tk.END)
            self.prompt_input.insert("1.0", self.cfg.custom_prompt)
            self.model_var.set(self._active_model())
            self.stealth_var.set(self.cfg.stealth_mode)
            self.settings_frame.pack(fill=tk.BOTH, expand=True)
        else:
            self.settings_frame.pack_forget()
            self.answer_frame.pack(fill=tk.BOTH, expand=True)

    def _save_settings(self) -> None:
        self.cfg.custom_prompt = self.prompt_input.get("1.0", tk.END).strip()
        model_val = self.model_var.get().strip()
        if model_val:
            setattr(self.cfg, f"{self.cfg.provider}_model", model_val)
        self.cfg.stealth_mode = self.stealth_var.get()
        save_config(self.cfg)
        _apply_window_effects(self.root, self.cfg.stealth_mode)
        self._toggle_settings()

    def _select_mode(self, mode: str) -> None:
        if mode == self.cfg.mode and self.last_text:
            return
        self.cfg.mode = mode
        save_config(self.cfg)
        self._refresh_footer_pills()
        self.history.clear()
        if self.image_path:
            self._fetch_answer()

    def _cycle_provider(self) -> None:
        idx = (PROVIDERS.index(self.cfg.provider) + 1) % len(PROVIDERS)
        self.cfg.provider = PROVIDERS[idx]
        save_config(self.cfg)
        self._refresh_footer_pills()

    def _render_answer(self, text: str) -> None:
        self.last_text = text
        badge, body = _split_badge(text)
        if badge:
            self.badge_lbl.configure(text=badge)
            self.badge_wrap.pack(fill=tk.X, padx=18, pady=(4, 2), before=self.text_area)
        else:
            self.badge_wrap.pack_forget()

        self.text_area.configure(state=tk.NORMAL)
        self.text_area.delete("1.0", tk.END)
        _insert_markdown(self.text_area, body)
        self.text_area.configure(state=tk.DISABLED)

    def _fetch_answer(self) -> None:
        if not self.image_path:
            return
        self._render_answer("Analisando imagem...")

        def worker() -> None:
            ans = query_provider(self.image_path, self.cfg, self.cfg.mode, self.history)
            if not self.history:
                self.history.append(("model", ans))
            self.root.after(0, lambda: self._render_answer(ans))

        threading.Thread(target=worker, daemon=True).start()

    def _send_followup(self, entry: tk.Entry) -> None:
        q = entry.get().strip()
        if not q or q == "Perguntar follow-up sobre esta imagem..." or not self.image_path:
            return
        entry.delete(0, tk.END)
        self.history.append(("user", q))
        self.text_area.configure(state=tk.NORMAL)
        self.text_area.insert(tk.END, f"\n\nVocê: {q}\n", "user_q")
        self.text_area.insert(tk.END, "Pensando...")
        self.text_area.see(tk.END)
        self.text_area.configure(state=tk.DISABLED)

        def worker() -> None:
            ans = query_provider(self.image_path, self.cfg, self.cfg.mode, self.history)
            self.history.append(("model", ans))
            def update() -> None:
                self.last_text = ans
                self.text_area.configure(state=tk.NORMAL)
                self.text_area.delete("end-12c", tk.END)
                _insert_markdown(self.text_area, ans)
                self.text_area.see(tk.END)
                self.text_area.configure(state=tk.DISABLED)
            self.root.after(0, update)

        threading.Thread(target=worker, daemon=True).start()

    def run(self) -> None:
        self.root.mainloop()


def show_overlay(
    image_path: Path | None = None,
    initial_text: str | None = None,
    auto_close_ms: int | None = None,
) -> None:
    """Abre o overlay de resposta."""
    StudyOverlay(image_path=image_path, initial_text=initial_text, auto_close_ms=auto_close_ms).run()
