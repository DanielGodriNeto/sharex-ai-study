$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$envPath = Join-Path $scriptDir ".env"
$solvePath = Join-Path $scriptDir "solve.py"
$pythonw = (Get-Command pythonw -ErrorAction SilentlyContinue).Source
if (-not $pythonw) {
    $pythonw = (Get-Command python).Source
}

Write-Host "=== Configuracao ShareX AI Study (Gemini) ===" -ForegroundColor Cyan
Write-Host "Obtenha sua chave gratuita em: https://aistudio.google.com/apikey" -ForegroundColor DarkGray
Write-Host ""

$secureKey = Read-Host "Cole sua GEMINI_API_KEY (oculto)" -AsSecureString
$bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureKey)
try {
    $apiKey = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr).Trim()
} finally {
    [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
}

if ([string]::IsNullOrWhiteSpace($apiKey)) {
    Write-Host "Erro: chave vazia. Abortando." -ForegroundColor Red
    exit 1
}

$modelInput = Read-Host "Modelo Gemini (Enter para padrao: gemini-3.5-flash-lite)"
$model = if ([string]::IsNullOrWhiteSpace($modelInput)) { "gemini-3.5-flash-lite" } else { $modelInput.Trim() }

@(
    "GEMINI_API_KEY=$apiKey"
    "GEMINI_MODEL=$model"
) | Set-Content -Path $envPath -Encoding UTF8

Write-Host ""
Write-Host "Chave salva em: $envPath" -ForegroundColor Green
Write-Host ""
Write-Host "=== Como ligar no ShareX (1 vez so) ===" -ForegroundColor Cyan
Write-Host "1. Abra o ShareX -> Hotkey settings -> Add..."
Write-Host "2. Escolha um atalho (ex: Ctrl + Shift + Q)."
Write-Host "3. Em Task: Capture -> Capture region."
Write-Host "4. Marque 'Override after capture settings' -> ative apenas 'Save image to file' e 'Perform actions'."
Write-Host "5. Marque 'Override actions' -> Add... e preencha:"
Write-Host "   - Name: Gemini Study"
Write-Host "   - File path: $pythonw" -ForegroundColor Yellow
Write-Host "   - Arguments: `"$solvePath`" `"`$input`"" -ForegroundColor Yellow
Write-Host ""
