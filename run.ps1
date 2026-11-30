# Weekly tracker job: collect feeds, draft entries with the local model, rebuild docs.
# Review afterwards with:  python -m tracker review
# Note: classify loads your Ollama model on the GPU and unloads it when done.
param([int]$Max = 0)  # -Max 20 limits how many items the model drafts this run
Set-Location $PSScriptRoot
$env:PYTHONIOENCODING = "utf-8"
if ($Max -gt 0) { python -m tracker run -n $Max } else { python -m tracker run }
