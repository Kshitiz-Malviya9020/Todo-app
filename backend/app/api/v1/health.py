from fastapi import APIRouter

health = APIRouter(tags=["Health"])


@health.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy", "message": "Todo API is running"}
