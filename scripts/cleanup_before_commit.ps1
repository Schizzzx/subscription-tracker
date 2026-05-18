$ErrorActionPreference = "SilentlyContinue"

Remove-Item -Recurse -Force backend\media
Remove-Item -Force backend\db.sqlite3
Remove-Item -Recurse -Force docs
Remove-Item -Force HOTFIX_1_README_RU.md
Remove-Item -Force README_START_HERE_RU.md
Remove-Item -Force PATCH_README.txt
Remove-Item -Force DEVELOPER_DIARY.md
Remove-Item -Force demo\demo_script.md
Remove-Item -Force demo\sample_bank_statement.txt
Remove-Item -Force demo\mixed_month_statement.txt
Remove-Item -Force backend\subscriptions\agents\ai_client.py

Get-ChildItem -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
Get-ChildItem -Recurse -Directory -Filter .pytest_cache | Remove-Item -Recurse -Force
Get-ChildItem -Recurse -File -Include *.pyc,*.pyo,*.log | Remove-Item -Force

Write-Host "Cleanup finished. Run: git status --short"
