from fastapi import APIRouter

router = APIRouter(tags=["utils"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/utils/health-check/")
async def health_check() -> bool:
    return True
