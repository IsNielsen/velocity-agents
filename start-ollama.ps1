# start-ollama.ps1
# Opens two PowerShell windows running Ollama, then pulls required models.
#   Port 11434 — qwen2.5-coder:7b  (coder agent)
#   Port 11435 — gemma4:latest     (cto/tester/disruptor agents)

Write-Host "Starting Ollama on port 11434 (new window)..."
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:OLLAMA_HOST = ''0.0.0.0:11434''; ollama serve'

Write-Host "Starting Ollama on port 11435 (new window)..."
Start-Process powershell -ArgumentList '-NoExit', '-Command', '$env:OLLAMA_HOST = ''0.0.0.0:11435''; ollama serve'

Write-Host "Waiting for servers to come up..."
Start-Sleep -Seconds 5

Write-Host "Pulling qwen2.5-coder:7b on port 11434..."
$env:OLLAMA_HOST = "0.0.0.0:11434"
ollama pull qwen2.5-coder:7b

Write-Host "Pulling gemma4:latest on port 11435..."
$env:OLLAMA_HOST = "0.0.0.0:11435"
ollama pull gemma4:latest

Write-Host "Done."
