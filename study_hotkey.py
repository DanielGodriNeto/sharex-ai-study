"""Daemon leve com hotkey global (Ctrl+Shift+Q) para capturar área da tela e consultar o Gemini."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import struct
import sys
import tempfile
import threading
import tkinter as tk
import zlib
from pathlib import Path

from solve import load_config, query_gemini, show_popup

MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_NOREPEAT = 0x4000
VK_Q = 0x51
WM_HOTKEY = 0x0312
HOTKEY_ID = 1

LOG_FILE = Path(__file__).resolve().parent / "study_hotkey.log"

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD),
        ("biWidth", wt.LONG),
        ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD),
        ("biBitCount", wt.WORD),
        ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD),
        ("biXPelsPerMeter", wt.LONG),
        ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD),
        ("biClrImportant", wt.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


def log(msg: str) -> None:
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(f"{msg}\n")


def _encode_png(width: int, height: int, rgb_bytes: bytes) -> bytes:
    """Codifica bytes RGB (top-down) em PNG usando apenas stdlib."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    stride = width * 3
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(rgb_bytes[y * stride : (y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")


def capture_region_png(x: int, y: int, width: int, height: int, out_path: Path) -> Path:
    """Captura uma região da tela via Win32 GDI e salva como PNG."""
    hdc_screen = user32.GetDC(0)
    hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
    hbmp = gdi32.CreateCompatibleBitmap(hdc_screen, width, height)
    old_bmp = gdi32.SelectObject(hdc_mem, hbmp)

    SRCCOPY = 0x00CC0020
    gdi32.BitBlt(hdc_mem, 0, 0, width, height, hdc_screen, x, y, SRCCOPY)

    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = width
    bmi.bmiHeader.biHeight = -height  # top-down
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 24
    bmi.bmiHeader.biCompression = 0

    row_size = ((width * 3 + 3) // 4) * 4
    buf = ctypes.create_string_buffer(row_size * height)
    gdi32.GetDIBits(hdc_mem, hbmp, 0, height, buf, ctypes.byref(bmi), 0)

    gdi32.SelectObject(hdc_mem, old_bmp)
    gdi32.DeleteObject(hbmp)
    gdi32.DeleteDC(hdc_mem)
    user32.ReleaseDC(0, hdc_screen)

    raw_bgr = buf.raw
    rgb = bytearray(width * height * 3)
    for row in range(height):
        src_off = row * row_size
        dst_off = row * width * 3
        for col in range(width):
            s = src_off + col * 3
            d = dst_off + col * 3
            rgb[d] = raw_bgr[s + 2]
            rgb[d + 1] = raw_bgr[s + 1]
            rgb[d + 2] = raw_bgr[s]

    out_path.write_bytes(_encode_png(width, height, bytes(rgb)))
    return out_path


def select_region() -> tuple[int, int, int, int] | None:
    """Abre um overlay transparente para o usuário arrastar a área desejada."""
    result: list[tuple[int, int, int, int]] = []
    start: list[int] = [0, 0]
    rect_id: list[int | None] = [None]

    root = tk.Tk()
    root.attributes("-fullscreen", True)
    root.attributes("-topmost", True)
    root.attributes("-alpha", 0.28)
    root.configure(bg="black", cursor="cross")

    canvas = tk.Canvas(root, bg="black", highlightthickness=0)
    canvas.pack(fill=tk.BOTH, expand=True)

    def on_press(event: tk.Event) -> None:
        start[0], start[1] = event.x_root, event.y_root
        if rect_id[0] is not None:
            canvas.delete(rect_id[0])
        rect_id[0] = canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline="#22d3ee", width=2
        )

    def on_drag(event: tk.Event) -> None:
        if rect_id[0] is not None:
            canvas.coords(rect_id[0], start[0], start[1], event.x_root, event.y_root)

    def on_release(event: tk.Event) -> None:
        x1, y1 = min(start[0], event.x_root), min(start[1], event.y_root)
        x2, y2 = max(start[0], event.x_root), max(start[1], event.y_root)
        if x2 - x1 > 10 and y2 - y1 > 10:
            result.append((x1, y1, x2 - x1, y2 - y1))
        root.destroy()

    canvas.bind("<ButtonPress-1>", on_press)
    canvas.bind("<B1-Motion>", on_drag)
    canvas.bind("<ButtonRelease-1>", on_release)
    root.bind("<Escape>", lambda _e: root.destroy())
    root.mainloop()
    return result[0] if result else None


def handle_capture() -> None:
    """Executa seleção de área, captura PNG e consulta o Gemini."""
    region = select_region()
    if not region:
        return

    x, y, w, h = region
    tmp = Path(tempfile.gettempdir()) / "sharex_ai_study_capture.png"
    capture_region_png(x, y, w, h, tmp)

    api_key, model = load_config()
    if not api_key:
        show_popup(
            "AI Study — Chave pendente",
            "Chave GEMINI_API_KEY não encontrada.\n\n"
            "Rode o setup.ps1 no PowerShell para colar sua chave do Gemini.",
        )
        return

    answer = query_gemini(tmp, api_key, model)
    show_popup(f"Resposta ({model})", answer)


def self_test() -> int:
    """Testa captura PNG e registro de hotkey sem abrir janelas."""
    tmp = Path(tempfile.gettempdir()) / "sharex_ai_study_selftest.png"
    capture_region_png(0, 0, 64, 64, tmp)
    data = tmp.read_bytes()
    tmp.unlink(missing_ok=True)
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        print("FAIL: PNG inválido")
        return 1

    ok = user32.RegisterHotKey(None, HOTKEY_ID, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, VK_Q)
    if not ok:
        print("FAIL: Não foi possível registrar Ctrl+Shift+Q (conflito de atalho)")
        return 1
    user32.UnregisterHotKey(None, HOTKEY_ID)
    print("PASS: Captura PNG (64x64) e hotkey Ctrl+Shift+Q validados.")
    return 0


def run_daemon() -> int:
    """Escuta Ctrl+Shift+Q em background até ser encerrado."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass

    ok = user32.RegisterHotKey(None, HOTKEY_ID, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, VK_Q)
    if not ok:
        log("ERRO: Falha ao registrar hotkey Ctrl+Shift+Q")
        return 1

    log("OK: Hotkey Ctrl+Shift+Q registrado e ouvindo.")
    msg = wt.MSG()
    busy = threading.Lock()
    try:
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                if busy.acquire(blocking=False):
                    def _worker() -> None:
                        try:
                            handle_capture()
                        except Exception as exc:
                            log(f"ERRO no worker: {exc}")
                        finally:
                            busy.release()
                    threading.Thread(target=_worker, daemon=True).start()
    finally:
        user32.UnregisterHotKey(None, HOTKEY_ID)
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--self-test":
        raise SystemExit(self_test())
    raise SystemExit(run_daemon())
