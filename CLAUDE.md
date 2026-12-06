# sharex-ai-study

Overlay para Windows que mostra a resposta de uma IA para a área de tela selecionada (Ctrl+Shift+Q).

Stack: Python (stdlib) e PowerShell.

Como rodar:
- Setup: `powershell -ExecutionPolicy Bypass -File ".\setup.ps1"`
- Iniciar: `pythonw .\study_hotkey.py`
- Atalho no Startup: `powershell -ExecutionPolicy Bypass -File ".\install_startup.ps1"`

Pastas principais: arquivos na raiz (`study_hotkey.py`, `ui.py`, `providers.py`, `solve.py`, `config.py`) e `assets/`.

Mapa do sistema: mapa-sistema/projetos/sharex-ai-study.md (repo privado).
