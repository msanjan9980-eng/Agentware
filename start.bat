@echo off
echo Starting Agentware...
start cmd /k "cd frontend && npm run dev"
start cmd /k ".venv\Scripts\activate && python -m src.web.app"