from fastapi import FastAPI

from app.routers import links

app = FastAPI(title="url-shortener-debug")
app.include_router(links.router)


@app.get("/health")
async def health() -> dict:
    return {"ok": True}
