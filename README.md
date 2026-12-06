<div align="center">

# AI Study Overlay

**Overlay minimalista translúcido (estilo iOS glass) para Windows — aperte `Ctrl + Shift + Q`, arraste sobre qualquer questão e receba a resposta em segundos.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6?style=flat-square&logo=windows&logoColor=white)
![Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(stdlib)-10B981?style=flat-square)
![BYOK](https://img.shields.io/badge/AI-Gemini%20%7C%20OpenRouter%20%7C%20Ollama-6366F1?style=flat-square)

<br />

<img src="assets/preview.jpg" alt="Preview da UI minimalista translúcida" width="820" />

</div>

---

## Como funciona

```mermaid
flowchart LR
    A["⌨️ Ctrl + Shift + Q"] --> B["🖼️ Seleção de área<br/>(Win32 GDI + PNG)"]
    B --> C{"🤖 Provedor BYOK"}
    C --> C1["Gemini API"]
    C --> C2["OpenRouter"]
    C --> C3["Ollama (Local)"]
    C1 & C2 & C3 --> D["✨ Overlay Translúcido<br/>Badge + Markdown + Follow-up"]
    D -->|"Pergunta extra"| C
```

---

## Modos rápidos

| Modo | Comportamento | Ideal para |
| :--- | :--- | :--- |
| **`Direto`** | Destaca `Alternativa correta:` em badge esmeralda + justificativa em até 2 linhas | Simulados, revisão rápida |
| **`Explicar`** | Alternativa correta + resolução passo a passo didática | Exatas, questões complexas |
| **`Traduzir`** | Tradução natural para português + resumo em 2 tópicos | Artigos, documentação, provas em inglês |

---

## Instalação rápida (30 segundos)

```powershell
# 1. Clone o repositório
git clone https://github.com/DanielGodriNeto/sharex-ai-study.git
cd sharex-ai-study

# 2. Configure sua chave do Gemini (grátis em aistudio.google.com/apikey)
powershell -ExecutionPolicy Bypass -File ".\setup.ps1"

# 3. (Opcional) Ative a inicialização automática com o Windows
powershell -ExecutionPolicy Bypass -File ".\install_startup.ps1"
```

Para iniciar manualmente sem esperar o próximo boot:

```powershell
pythonw .\study_hotkey.py
```

---

## Detalhes interativos

<details>
<summary><strong>⚙️ Configurações inline & Modo Stealth</strong></summary>

Clique no ícone **`⚙`** no canto superior esquerdo do overlay para:
- **Prompt personalizado**: adicione instruções fixas (ex: *"explique como se eu fosse iniciante"* ou *"responda sempre com fórmula em texto"*).
- **Modelo**: troque o modelo do provedor ativo na hora (ex: `gemini-3.5-flash-lite`, `google/gemini-2.5-pro`, `llava`).
- **Modo Stealth**: ativa `SetWindowDisplayAffinity (WDA_EXCLUDEFROMCAPTURE)` no Windows, ocultando o overlay de capturas e gravações de tela.

As preferências ficam salvas em `config.json` (ignorado pelo Git).

</details>

<details>
<summary><strong>🔌 Multi-provedor (Gemini, OpenRouter e Ollama)</strong></summary>

Alterne entre provedores clicando no chip no canto inferior direito do overlay (`Gemini ▾`).

Adicione suas chaves no arquivo `.env` na raiz do projeto:

```env
GEMINI_API_KEY=sua_chave_gemini
OPENROUTER_API_KEY=sua_chave_openrouter
OLLAMA_URL=http://localhost:11434
```

</details>

<details>
<summary><strong>🗂️ Arquitetura do projeto</strong></summary>

| Arquivo | Responsabilidade |
| :--- | :--- |
| `study_hotkey.py` | Daemon nativo Win32 (`RegisterHotKey` + captura de região GDI + encoder PNG em stdlib) |
| `ui.py` | Overlay frameless translúcido (`overrideredirect`, DWM rounded corners, scroll invisível, follow-up, configurações) |
| `providers.py` | Adaptadores REST (stdlib `urllib`) para Gemini, OpenRouter e Ollama |
| `config.py` | Leitura/escrita de `config.json` e `.env` (com suporte a UTF-8 BOM) |
| `solve.py` | CLI de entrada (`--check`, `--test-ui`, ou caminho de imagem) |
| `setup.ps1` | Assistente interativo de terminal para gravar a API Key |
| `install_startup.ps1` | Cria o atalho no Startup do Windows |

</details>

<details>
<summary><strong>🧪 Comandos de verificação</strong></summary>

```powershell
# Verifica provedor ativo, modo, stealth e chaves carregadas
python .\solve.py --check

# Testa captura PNG + registro do hotkey Ctrl+Shift+Q
python .\study_hotkey.py --self-test

# Testa renderização do overlay translúcido
python .\solve.py --test-ui
```

</details>
