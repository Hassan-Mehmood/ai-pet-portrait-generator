import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

# from src.routers.image_router import router as image_router
from src.routers.shopify_router import router as shopify_router

from src.config import settings
from src.database import redis

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Flag to track Redis initialization (per Lambda container)
_redis_initialized = False


class RedisInitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        global _redis_initialized

        # Initialize Redis on first request only
        if not _redis_initialized:
            _redis_initialized = True
            try:
                logger.info("Initializing Redis for Lambda (cold start)...")
                redis_initialized = await redis.init_redis()
                if redis_initialized:
                    logger.info("✓ Redis initialized successfully for Lambda")
                else:
                    logger.warning("⚠ Redis initialization failed or not configured - rate limiting will not work")
            except Exception as e:
                logger.error(f"✗ Error initializing Redis in Lambda: {str(e)}")

        # Continue with the request
        response = await call_next(request)
        return response


app = FastAPI(
    title=settings.API_TITLE,
    description=settings.API_DESCRIPTION,
    version=settings.API_VERSION,
)

app.add_middleware(RedisInitMiddleware)

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=[
#         "*",
#         # "http://localhost:3000",
#         # "http://localhost:8080",
#     ],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# app.include_router(image_router)
app.include_router(shopify_router)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    print(f"Unhandled exception: {str(exc)}")
    return JSONResponse(status_code=500, content={"detail": "Internal server error", "error": str(exc)})


@app.get("/health")
async def health_check():
    """
    Health check endpoint that includes Redis connection status.
    """
    redis_status = "available" if await redis.check_redis_health() else "unavailable"

    return {
        "status": "healthy and updated",
        "service": "MixtilesImageGenerator API",
        "version": settings.API_VERSION,
        "redis": redis_status,
    }
