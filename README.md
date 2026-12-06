# ShareX AI Study (Gemini)

Captura uma área da tela via **ShareX** e exibe a resposta da questão em um popup flutuante usando a API do **Google Gemini** (sem dependências externas).

## 1. Configurar a chave da API

No PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\Documents\Github\sharex-ai-study\setup.ps1"
```

## 2. Configurar o atalho no ShareX

1. Abra o **ShareX** → **Hotkey settings** → **Add...**
2. Defina o atalho (ex: `Ctrl + Shift + Q`).
3. Em **Task**: `Capture` → `Capture region`.
4. Em **After capture**: marque `Override after capture settings` e deixe marcado apenas **Save image to file** e **Perform actions**.
5. Em **Actions**: marque `Override actions` → **Add...**:
   - **Name**: `Gemini Study`
   - **File path**: caminho do `pythonw.exe` (exibido pelo `setup.ps1`)
   - **Arguments**: `"C:\Users\Mancato\Documents\Github\sharex-ai-study\solve.py" "$input"`
   - Marque a caixinha ao lado da ação criada.

Pronto: aperte o atalho, arraste sobre a questão e a resposta aparece em segundos.
