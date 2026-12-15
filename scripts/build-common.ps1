$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot

function Invoke-GhcBuild {
    param([switch]$AppOnly)

    $envFile = Join-Path $repo '.env'
    if (!(Test-Path -LiteralPath $envFile -PathType Leaf)) {
        throw "Arquivo $envFile ausente. Copie .env.example para .env e configure os caminhos."
    }
    $config = @{}
    foreach ($line in Get-Content -LiteralPath $envFile -Encoding UTF8) {
        if ($line -match '^\s*(#|$)') { continue }
        if ($line -notmatch '^\s*([A-Z_]+)\s*=\s*(.*?)\s*$') {
            throw "Linha invalida em ${envFile}: $line"
        }
        $key = $Matches[1]
        if ($config.ContainsKey($key)) { throw "Configuracao duplicada: $key" }
        $config[$key] = $Matches[2].Trim('"')
    }
    $required = @('GHC_PYTHON', 'GHC_PYINSTALLER_SOURCE', 'GHC_UCRT_DIR', 'GHC_BUILD_DIR', 'GHC_DIST_DIR')
    foreach ($key in $required) {
        if (!$config[$key]) { throw "Configuracao obrigatoria ausente: $key" }
        if (![IO.Path]::IsPathRooted($config[$key])) {
            $config[$key] = Join-Path $repo $config[$key]
        }
        $config[$key] = [IO.Path]::GetFullPath($config[$key])
    }
    if (!(Test-Path -LiteralPath $config.GHC_PYTHON -PathType Leaf)) { throw "Python nao encontrado: $($config.GHC_PYTHON)" }
    if (!(Test-Path -LiteralPath (Join-Path $config.GHC_PYINSTALLER_SOURCE 'PyInstaller\__init__.py') -PathType Leaf)) {
        throw "Fonte do PyInstaller nao encontrada: $($config.GHC_PYINSTALLER_SOURCE)"
    }
    if (!(Test-Path -LiteralPath $config.GHC_UCRT_DIR -PathType Container)) { throw "Universal CRT nao encontrada: $($config.GHC_UCRT_DIR)" }

    $oldPythonPath = $env:PYTHONPATH
    try {
        $env:PYTHONPATH = $config.GHC_PYINSTALLER_SOURCE
        $arguments = @((Join-Path $repo 'installer\build.py'), '--app', (Join-Path $repo 'app'),
            '--ucrt-dir', $config.GHC_UCRT_DIR,
            '--build-dir', $config.GHC_BUILD_DIR, '--dist-dir', $config.GHC_DIST_DIR)
        if ($AppOnly) { $arguments += '--app-only' }
        & $config.GHC_PYTHON @arguments
        if ($LASTEXITCODE -ne 0) { throw "Build falhou (codigo $LASTEXITCODE)." }
    } finally {
        $env:PYTHONPATH = $oldPythonPath
    }
}
