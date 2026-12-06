"""Adaptadores de API para Gemini, OpenRouter e Ollama (stdlib pura)."""

from __future__ import annotations

import base64
import json
import mimetypes
from pathlib import Path
from urllib import error, request

from config import AppConfig, build_prompt, load_env


def _encode_image(image_path: Path) -> tuple[str, str]:
    mime, _ = mimetypes.guess_type(str(image_path))
    mime = mime or "image/png"
    b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return mime, b64


def _post_json(url: str, payload: dict, headers: dict[str, str], timeout: int = 50) -> dict:
    req = request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _query_gemini(
    image_path: Path, prompt: str, history: list[tuple[str, str]], cfg: AppConfig, api_key: str
) -> str:
    mime, b64 = _encode_image(image_path)
    contents: list[dict] = [
        {
            "role": "user",
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": mime, "data": b64}},
            ],
        }
    ]
    for role, text in history:
        contents.append({"role": role, "parts": [{"text": text}]})

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{cfg.gemini_model}:generateContent"
    data = _post_json(url, {"contents": contents}, {"x-goog-api-key": api_key})
    candidates = data.get("candidates", [])
    if not candidates:
        return "Nenhuma resposta retornada pelo Gemini."
    parts = candidates[0].get("content", {}).get("parts", [])
    return "\n".join(p.get("text", "") for p in parts if "text" in p).strip() or "Resposta vazia."


def _query_openrouter(
    image_path: Path, prompt: str, history: list[tuple[str, str]], cfg: AppConfig, api_key: str
) -> str:
    mime, b64 = _encode_image(image_path)
    messages: list[dict] = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
            ],
        }
    ]
    for role, text in history:
        or_role = "assistant" if role == "model" else "user"
        messages.append({"role": or_role, "content": text})

    data = _post_json(
        "https://openrouter.ai/api/v1/chat/completions",
        {"model": cfg.openrouter_model, "messages": messages},
        {"Authorization": f"Bearer {api_key}"},
    )
    choices = data.get("choices", [])
    if not choices:
        return "Nenhuma resposta retornada pelo OpenRouter."
    return choices[0].get("message", {}).get("content", "").strip() or "Resposta vazia."


def _query_ollama(
    image_path: Path, prompt: str, history: list[tuple[str, str]], cfg: AppConfig
) -> str:
    _, b64 = _encode_image(image_path)
    messages: list[dict] = [{"role": "user", "content": prompt, "images": [b64]}]
    for role, text in history:
        ol_role = "assistant" if role == "model" else "user"
        messages.append({"role": ol_role, "content": text})

    url = f"{cfg.ollama_url.rstrip('/')}/api/chat"
    data = _post_json(url, {"model": cfg.ollama_model, "messages": messages, "stream": False}, {})
    return data.get("message", {}).get("content", "").strip() or "Resposta vazia do Ollama."


def query_provider(
    image_path: Path,
    cfg: AppConfig,
    mode: str | None = None,
    history: list[tuple[str, str]] | None = None,
) -> str:
    """Envia a imagem (e histórico de follow-up) ao provedor configurado."""
    env = load_env()
    prompt = build_prompt(cfg, mode)
    turns = history or []

    try:
        if cfg.provider == "gemini":
            key = env.get("GEMINI_API_KEY", "")
            if not key:
                return "Chave GEMINI_API_KEY não configurada. Rode setup.ps1 para adicionar."
            return _query_gemini(image_path, prompt, turns, cfg, key)

        if cfg.provider == "openrouter":
            key = env.get("OPENROUTER_API_KEY", "")
            if not key:
                return "Chave OPENROUTER_API_KEY não configurada no .env."
            return _query_openrouter(image_path, prompt, turns, cfg, key)

        if cfg.provider == "ollama":
            return _query_ollama(image_path, prompt, turns, cfg)

        return f"Provedor desconhecido: {cfg.provider}"
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return f"Erro HTTP {exc.code} ({cfg.provider}):\n{body[:500]}"
    except Exception as exc:
        return f"Erro de conexão ({cfg.provider}):\n{exc}"
