# AI Study Overlay (Windows)

Overlay minimalista translúcido (estilo iOS glass) acionado por atalho global **`Ctrl + Shift + Q`**: arraste sobre qualquer questão ou texto na tela e receba a resposta em segundos, sem dependências externas (Python stdlib + Win32 + Tkinter).

## Features
- **Visual minimalista translúcido**: sem barra de título, cantos arredondados nativos, scroll invisível e janela arrastável.
- **Badge de destaque + Markdown limpo**: destaca automaticamente a linha `Alternativa correta:` em esmeralda e renderiza negrito e código.
- **Modos rápidos no rodapé**: `Direto`, `Explicar` e `Traduzir`.
- **Follow-up na mesma imagem**: tire dúvidas adicionais sem precisar tirar outro print.
- **Multi-provedor (BYOK)**: alterne entre **Gemini**, **OpenRouter** e **Ollama** direto no rodapé.
- **Configurações inline (`⚙`)**: edite suas instruções personalizadas de prompt, modelo e ative o **Modo Stealth** (oculta o overlay de capturas e gravações de tela).
- **Iniciar com o Windows**: `install_startup.ps1` cria o atalho automático no Startup.

## Uso rápido

1. Configure sua chave da API do Gemini (ou adicione `OPENROUTER_API_KEY` no `.env`):
   ```powershell
   powershell -ExecutionPolicy Bypass -File ".\setup.ps1"
   ```
2. Ative a inicialização automática com o Windows:
   ```powershell
   powershell -ExecutionPolicy Bypass -File ".\install_startup.ps1"
   ```
3. Aperte **`Ctrl + Shift + Q`**, arraste sobre a área desejada e solte.
