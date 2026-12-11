import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

from backend.api.routes import status, command
from backend.websocket.events import router as ws_router
from backend.utils import logger
from core.shutdown_manager import shutdown_manager

app = FastAPI(title="J.A.R.V.I.S API Server", version="3.5.0")

# Enable CORS for frontend integrations
app.add_middleware(
    CORSMiddleware,
    # Only our own HUD (served here) and the Vite dev server: "*" let any website
    # you visit POST commands to localhost:5050.
    allow_origins=["http://localhost:5050", "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    import asyncio
    from backend.websocket.socket_manager import manager
    from backend.websocket.diagnostics import start_diagnostics_streamer
    
    loop = asyncio.get_running_loop()
    manager.set_loop(loop)
    
    # Spawn the background diagnostics streaming worker task
    asyncio.create_task(start_diagnostics_streamer())
    
    # Spawn the background connection pruning task
    async def cleanup_loop():
        while not shutdown_manager.is_shutting_down():
            try:
                manager.cleanup_dead_connections()
            except Exception as e:
                logger.error(f"Error in connection manager cleanup loop: {e}")
            await asyncio.sleep(10)
            
    asyncio.create_task(cleanup_loop())
    
    logger.info("FastAPI application instance started successfully. WebSocket loop bound, diagnostics, and connection cleaner initialized.")

# Register routes
app.include_router(status.router, tags=["Status"])
app.include_router(command.router, tags=["Command"])
app.include_router(ws_router, tags=["WebSocket"])


# Setup static files paths
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
dist_dir = os.path.join(root_dir, "frontend", "dist")
fallback_hud_path = os.path.join(root_dir, "jarvis_hud.html")

def _load_hud_fallback():
    try:
        with open(fallback_hud_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Could not load fallback HUD HTML: {e}")
        return "<html><body><h1>J.A.R.V.I.S HUD Fallback</h1></body></html>"

@app.get("/", response_class=HTMLResponse)
@app.get("/hud", response_class=HTMLResponse)
async def serve_index():
    index_path = os.path.join(dist_dir, "index.html")
    if os.path.exists(index_path):
        try:
            with open(index_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading index.html: {e}")
    return _load_hud_fallback()

# Mount the static resources folder if built
if os.path.exists(dist_dir):
    app.mount("/", StaticFiles(directory=dist_dir), name="static")
else:
    logger.warning("Vite distribution folder not found. Running in HTML Fallback mode.")
