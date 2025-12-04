import asyncio
from mangum import Mangum

from src.utils.functions import process_generation_job
from src.database import redis


from src import app


_mangum_handler = None


def handler(event, context):
    global _mangum_handler

    # Ensure event loop exists for Python 3.12 compatibility
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    # Initialize Mangum handler lazily
    if _mangum_handler is None:
        _mangum_handler = Mangum(app)

    if isinstance(event, dict) and event.get("processing_job"):
        print(f"[Lambda] Received background processing job: {event.get('job_id')}")

        return asyncio.run(process_background_job(event))

    return _mangum_handler(event, context)


async def process_background_job(event: dict):
    job_id = event.get("job_id")
    theme = event.get("theme")
    file_key = event.get("file_key")
    output_format = event.get("output_format")
    model = event.get("model")
    ip_address = event.get("ip_address")

    try:
        print(f"[Background Job {job_id}] Starting processing...")

        await redis.init_redis()

        await process_generation_job(
            job_id=job_id,
            theme=theme,
            file_key=file_key,
            output_format=output_format,
            model=model,
            ip_address=ip_address,
        )

        print(f"[Background Job {job_id}] ✓ Completed successfully")

        return {"statusCode": 200, "body": f"Job {job_id} completed successfully"}

    except Exception as e:
        print(f"[Background Job {job_id}] ✗ Error: {str(e)}")
        import traceback

        print(traceback.format_exc())

        # Update job status to failed
        from src.utils.cache import update_job
        from src.types.models import JobStatus

        try:
            await update_job(
                job_id,
                {
                    "status": JobStatus.FAILED,
                    "progress": 100,
                    "error": str(e),
                    "message": "Background processing failed",
                },
                ttl_seconds=600,
            )
        except Exception as update_error:
            print(f"[Background Job {job_id}] Failed to update job status: {str(update_error)}")

        return {"statusCode": 500, "body": f"Job {job_id} failed: {str(e)}"}
