from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn
import os

app = FastAPI(title="ReconAI Finance Control Plane")

@app.get("/", response_class=HTMLResponse)
async def get_overview():
    with open(os.path.join(os.path.dirname(__file__), 'overview.html'), 'r', encoding='utf-8') as f:
        return f.read()

@app.get("/dashboard", response_class=HTMLResponse)
async def get_dashboard():
    with open(os.path.join(os.path.dirname(__file__), 'dashboard.html'), 'r', encoding='utf-8') as f:
        return f.read()

@app.get("/exceptions", response_class=HTMLResponse)
async def get_exceptions():
    with open(os.path.join(os.path.dirname(__file__), 'exceptions.html'), 'r', encoding='utf-8') as f:
        return f.read()

if __name__ == "__main__":
    print("Starting ReconAI High-Fidelity Frontend on port 8000...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
