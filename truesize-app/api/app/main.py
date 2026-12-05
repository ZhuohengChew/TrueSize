"""TrueSize backend. Run from api/:  .venv\\Scripts\\python -m uvicorn app.main:app --port 8000"""
import mimetypes
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from . import framing, storage
from .db import init_db
from .routes import buyer, seller, worker

# AR viewers refuse models served with the wrong type
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("model/vnd.usdz+zip", ".usdz")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    framing.warm_up()
    yield


app = FastAPI(title="TrueSize API", lifespan=lifespan)
app.include_router(buyer.router)
app.include_router(seller.router)
app.include_router(worker.router)



@app.get("/files/{rel:path}")
def files(rel: str):
    """Photos, models and renders."""
    try:
        p = storage.abs_path(rel)
    except ValueError:
        raise HTTPException(404, "Not found")
    if not p.is_file():
        raise HTTPException(404, "Not found")
    return FileResponse(p, headers={"Cache-Control": "public, max-age=300"})
