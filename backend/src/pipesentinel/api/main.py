
from fastapi import FastAPI

app = FastAPI(
    title="PipeSentinel API",
    description="Data and ML Pipeline Reliability Platform",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "service": "pipesentinel-backend",
    }
