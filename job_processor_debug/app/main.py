from fastapi import FastAPI

from app.routers import jobs

app = FastAPI(title="job-processor-debug")
app.include_router(jobs.router)


@app.get("/health")
async def health() -> dict:
    return {"ok": True}
