"""Envia uma captura de tela (ShareX) para a API do Gemini e exibe a resposta em um popup."""

from __future__ import annotations

import base64
import ctypes
import json
import mimetypes
import os
import sys
import tkinter as tk
from pathlib import Path
from urllib import error, request

DEFAULT_MODEL = "gemini-2.5-flash"
ENV_FILE = Path(__file__).resolve().parent / ".env"

STUDY_PROMPT = (
    "Analise a imagem enviada (questão de estudo, exercício ou texto). "
    "Se houver alternativas (múltipla escolha ou V/F), comece indicando claramente "
    "a alternativa correta na primeira linha. "
    "Depois, explique o porquê de forma direta e didática em português. "
    "Se for uma pergunta aberta, responda de forma objetiva."
)


def load_config() -> tuple[str, str]:
    """Carrega GEMINI_API_KEY e GEMINI_MODEL do arquivo .env ou variáveis de ambiente."""
    env_vars: dict[str, str] = {}
    if ENV_FILE.exists():
        for raw_line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            env_vars[key.strip()] = value.strip().strip('"').strip("'")

    api_key = env_vars.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY", "")
    model = env_vars.get("GEMINI_MODEL") or os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    return api_key, model


def query_gemini(image_path: Path, api_key: str, model: str) -> str:
    """Envia a imagem para a API REST do Gemini e retorna o texto da resposta."""
    mime_type, _ = mimetypes.guess_type(str(image_path))
    mime_type = mime_type or "image/png"
    image_b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": STUDY_PROMPT},
                    {"inline_data": {"mime_type": mime_type, "data": image_b64}},
                ]
            }
        ]
    }

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    req = request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return f"Erro HTTP {exc.code} na API do Gemini:\n{body}"
    except Exception as exc:
        return f"Erro de conexão com a API do Gemini:\n{exc}"

    candidates = data.get("candidates", [])
    if not candidates:
        return f"Nenhuma resposta retornada pelo modelo.\nDetalhes: {json.dumps(data, ensure_ascii=False)}"

    parts = candidates[0].get("content", {}).get("parts", [])
    text = "\n".join(p.get("text", "") for p in parts if "text" in p).strip()
    return text or "Resposta vazia recebida do modelo."


def _apply_glass_window(root: tk.Tk) -> None:
    """Aplica cantos arredondados e translucidez suave no Windows."""
    root.update_idletasks()
    try:
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()
        dwmapi = ctypes.windll.dwmapi
        DWMWA_WINDOW_CORNER_PREFERENCE = 33
        DWMWCP_ROUND = ctypes.c_int(2)
        dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, ctypes.byref(DWMWCP_ROUND), ctypes.sizeof(DWMWCP_ROUND)
        )
        DWMWA_BORDER_COLOR = 34
        border_bgr = ctypes.c_int(0x003A3A46)
        dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_BORDER_COLOR, ctypes.byref(border_bgr), ctypes.sizeof(border_bgr)
        )
    except Exception:
        pass


def show_popup(title: str, content: str, auto_close_ms: int | None = None) -> None:
    """Exibe a resposta em um overlay minimalista translúcido, sem barra de título e sem scrollbar visível."""
    bg = "#0c0c10"
    fg = "#f4f4f6"
    muted = "#8b8b99"
    border = "#282833"
    hover_bg = "#1c1c26"

    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.attributes("-alpha", 0.88)
    root.configure(bg=border)

    width, height = 520, 380
    sx = (root.winfo_screenwidth() - width) // 2
    sy = (root.winfo_screenheight() - height) // 3
    root.geometry(f"{width}x{height}+{sx}+{sy}")

    shell = tk.Frame(root, bg=bg)
    shell.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

    drag = {"x": 0, "y": 0}

    def start_drag(e: tk.Event) -> None:
        drag["x"], drag["y"] = e.x_root - root.winfo_x(), e.y_root - root.winfo_y()

    def on_drag(e: tk.Event) -> None:
        root.geometry(f"+{e.x_root - drag['x']}+{e.y_root - drag['y']}")

    top = tk.Frame(shell, bg=bg, height=30)
    top.pack(fill=tk.X, padx=12, pady=(8, 0))
    top.bind("<ButtonPress-1>", start_drag)
    top.bind("<B1-Motion>", on_drag)

    pill = tk.Frame(top, bg="#2c2c38", width=34, height=4)
    pill.place(relx=0.5, rely=0.5, anchor="center")
    pill.bind("<ButtonPress-1>", start_drag)
    pill.bind("<B1-Motion>", on_drag)

    def copy_text() -> None:
        root.clipboard_clear()
        root.clipboard_append(content)
        copy_btn.configure(text="✓", fg="#6ee7b7")
        root.after(1400, lambda: copy_btn.configure(text="Copiar", fg=muted))

    close_btn = tk.Label(
        top, text="✕", bg=bg, fg=muted, font=("Segoe UI", 10), padx=7, pady=2, cursor="hand2"
    )
    close_btn.pack(side=tk.RIGHT)
    close_btn.bind("<Button-1>", lambda _e: root.destroy())
    close_btn.bind("<Enter>", lambda _e: close_btn.configure(bg=hover_bg, fg=fg))
    close_btn.bind("<Leave>", lambda _e: close_btn.configure(bg=bg, fg=muted))

    copy_btn = tk.Label(
        top, text="Copiar", bg=bg, fg=muted, font=("Segoe UI", 9), padx=8, pady=2, cursor="hand2"
    )
    copy_btn.pack(side=tk.RIGHT, padx=(0, 4))
    copy_btn.bind("<Button-1>", lambda _e: copy_text())
    copy_btn.bind("<Enter>", lambda _e: copy_btn.configure(bg=hover_bg, fg=fg))
    copy_btn.bind("<Leave>", lambda _e: copy_btn.configure(bg=bg, fg=muted))

    text_area = tk.Text(
        shell,
        wrap=tk.WORD,
        bg=bg,
        fg=fg,
        insertbackground=fg,
        selectbackground="#2c2c3c",
        font=("Segoe UI", 11),
        relief=tk.FLAT,
        borderwidth=0,
        highlightthickness=0,
        padx=18,
        pady=12,
        spacing1=2,
        spacing2=3,
        spacing3=4,
    )
    text_area.pack(fill=tk.BOTH, expand=True)
    text_area.insert(tk.END, content)
    text_area.configure(state=tk.DISABLED)

    def on_wheel(e: tk.Event) -> str:
        text_area.yview_scroll(int(-1 * (e.delta / 120)), "units")
        return "break"

    text_area.bind("<MouseWheel>", on_wheel)
    root.bind("<Escape>", lambda _e: root.destroy())

    _apply_glass_window(root)
    if auto_close_ms is not None:
        root.after(auto_close_ms, root.destroy)
    root.mainloop()


def main() -> int:
    api_key, model = load_config()

    if len(sys.argv) == 2 and sys.argv[1] == "--check":
        status = "configurada" if api_key else "NÃO configurada"
        print(f"Modelo: {model} | Chave Gemini: {status}")
        return 0 if api_key else 1

    if len(sys.argv) == 2 and sys.argv[1] == "--test-ui":
        show_popup("Teste", "Alternativa correta: B\n\nOverlay translúcido minimalista validado.", auto_close_ms=400)
        return 0

    if not api_key:
        show_popup(
            "ShareX AI Study — Configuração pendente",
            "Chave GEMINI_API_KEY não encontrada.\n\n"
            "Rode o comando setup.ps1 no terminal para configurar sua chave do Gemini.",
        )
        return 1

    if len(sys.argv) < 2:
        print("Uso: python solve.py <caminho_da_imagem>")
        return 1

    image_path = Path(sys.argv[1])
    if not image_path.exists():
        show_popup("Erro", f"Imagem não encontrada:\n{image_path}")
        return 1

    answer = query_gemini(image_path, api_key, model)
    show_popup(f"Resposta ({model})", answer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
