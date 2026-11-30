from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import os

app = FastAPI()
LOG_FILE = "traces/agent_run.log"

@app.get("/", response_class=HTMLResponse)
def read_root():
    return """
    <html><head><title>Jarvis Live Monitor</title>
    <style>body { background: #1e1e1e; color: #00ff00; font-family: monospace; padding: 20px; } pre { white-space: pre-wrap; }</style>
    <script>
    setInterval(async () => {
        const res = await fetch('/logs');
        const text = await res.text();
        document.getElementById("log").textContent = text;
    }, 1000);
    </script>
    </head><body>
    <h2>Jarvis Agent - Live Audit Trail</h2>
    <pre id="log">Loading...</pre>
    </body></html>
    """

@app.get("/logs")
def get_logs():
    if not os.path.exists(LOG_FILE): return "No logs yet."
    with open(LOG_FILE, 'r') as f:
        return f.read()
