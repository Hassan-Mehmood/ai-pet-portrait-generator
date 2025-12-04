import asyncio
import os
import uuid
import time
import re
import json

from fastapi import APIRouter, Request, HTTPException


from src.types.models import ImageResponse, JobResponse, JobStatusResponse, JobStatus

from src.utils.functions import validate_shop, generate_single_variation
from src.utils.cache import get_generation_count, increment_generation_count, create_job, get_job, update_job
from src.utils.constants import THEMES
from src.utils.s3_async import async_s3_client

from src.config import settings

# For async Lambda invocation
try:
    import boto3

    lambda_client = boto3.client("lambda")
    LAMBDA_AVAILABLE = True
except ImportError:
    LAMBDA_AVAILABLE = False
    print("Warning: boto3 not available - async Lambda invocation will not work")


router = APIRouter(prefix="/shopify/proxy", tags=["shopify-proxy"])


# Allowed shop - update this to match your specific shop
ALLOWED_SHOP = os.getenv("ALLOWED_SHOP")

# Lambda function name for async processing
# Can be the same function or a separate processor function
LAMBDA_FUNCTION_NAME = os.getenv("LAMBDA_FUNCTION_NAME", "MixtilesIG-lambda")
USE_LAMBDA_ASYNC_INVOCATION = os.getenv("USE_LAMBDA_ASYNC_INVOCATION", "true").lower() == "true"


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to be S3-safe by replacing special characters.
    Keeps only alphanumeric, dots, hyphens, and underscores.
    """
    # Replace spaces and plus signs with underscores
    filename = filename.replace(" ", "_").replace("+", "_")
    # Remove any other special characters except dots, hyphens, and underscores
    filename = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)
    return filename


# ---------- UPLOAD (shopify -> delegates to image router upload) ----------
@router.get("/generate-presigned-url")
async def proxy_upload(request: Request, file_name: str, ip_address: str):
    # Validate shop before processing
    shop = validate_shop(request)
    print(f"Upload request from authorized shop: {shop}")

    try:
        if not ip_address:
            raise HTTPException(
                status_code=400,
                detail="ip_address is required",
            )

        print(f"Processing edit request for IP: {ip_address}")

        # Check current generation count for this IP
        current_count = await get_generation_count(ip_address)
        print(f"Current generation count for IP {ip_address}: {current_count}")

        # Check if daily limit reached (5 free generations per day)
        if current_count >= settings.DAILY_REQ_LIMIT_FOR_FREE_USER:
            print(f"Daily limit reached for IP {ip_address}: {current_count}/{settings.DAILY_REQ_LIMIT_FOR_FREE_USER}")
            raise HTTPException(
                status_code=429,
                detail="Daily Limit Reached",
            )

        # Sanitize filename to avoid issues with special characters in S3 keys
        sanitized_filename = sanitize_filename(file_name)
        unique_file_name = f"{uuid.uuid4()}.{sanitized_filename}"
        print(f"Original filename: {file_name} -> Sanitized: {sanitized_filename} -> S3 key: {unique_file_name}")

        # Generate presigned URL for file upload
        presigned_url = await async_s3_client.generate_presigned_url(
            "put_object",
            {
                "Bucket": settings.S3_BUCKET_NAME,
                "Key": unique_file_name,
            },
            60,
        )

        return {
            "success": True,
            "uploadUrl": presigned_url,
            "fileKey": unique_file_name,
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error uploading image: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to upload image: {str(e)}")


# ---------- EDIT (Generate) ----------
@router.post("/edit", response_model=ImageResponse)
async def proxy_edit(request: Request):
    try:
        # validate_shop(request)

        body = await request.json()

        print(f"Request body: {body}")

        theme = body.get("prompt_id")
        model = body.get("model_name")
        file_key = body.get("file_key")
        output_format = body.get("output_format", "jpg")
        ip_address = body.get("ip_address")

        if not ip_address:
            print("Missing ip_address in request")
            raise HTTPException(
                status_code=400,
                detail="ip_address is required",
            )

        print(f"Checking rate limit for IP: {ip_address}")
        current_count = await get_generation_count(ip_address)
        print(f"Current generation count: {current_count}/{settings.DAILY_REQ_LIMIT_FOR_FREE_USER}")

        if current_count >= settings.DAILY_REQ_LIMIT_FOR_FREE_USER:
            print(f"Daily limit reached for IP {ip_address}: {current_count}/{settings.DAILY_REQ_LIMIT_FOR_FREE_USER}")
            raise HTTPException(
                status_code=429,
                detail="Daily Limit Reached",
            )

        if not file_key:
            print("Missing file_key in request")
            raise HTTPException(
                status_code=400,
                detail="image key is required (use the URL returned by /upload)",
            )

        if theme not in THEMES:
            print(f"Invalid theme '{theme}'. Valid themes are: {', '.join(THEMES.keys())}")
            raise HTTPException(
                status_code=400,
                detail=f"Invalid theme: {theme}. Valid themes are: {', '.join(THEMES.keys())}",
            )

        prompts = THEMES[theme]
        print(f"Theme '{theme}' has {len(prompts)} prompts")

        print(f"Starting concurrent generation of {len(prompts)} variations...")
        generation_start = time.time()

        tasks = [
            generate_single_variation(i, prompt, file_key, output_format, model) for i, prompt in enumerate(prompts)
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        generation_time = time.time() - generation_start
        print(f"All variations completed in {generation_time:.2f}s")

        new_count = await increment_generation_count(ip_address)
        print(f"Incremented generation count for IP {ip_address}: {new_count}/{settings.DAILY_REQ_LIMIT_FOR_FREE_USER}")

        saved_urls = []
        failed_variations = []

        for i, result in enumerate(results):
            if isinstance(result, str):
                saved_urls.append(result)
                print("✓ Success")
            elif isinstance(result, Exception):
                failed_variations.append(i)
                print(f"✗ Exception: {type(result).__name__} - {str(result)}")
            else:
                failed_variations.append(i)
                print("✗ Returned None")

        print("=== SUMMARY ===")
        print(f"Successful variations: {len(saved_urls)}/{len(prompts)}")
        print(f"Failed variations: {failed_variations}")
        print(f"Generated URLs: {saved_urls}")

        if not saved_urls:
            print("All variations failed - returning error response")
            return ImageResponse(
                success=False,
                message="Failed to generate any variations",
                error="All generation attempts failed. Check logs for details.",
            )

        print(f"Request completed successfully with {len(saved_urls)} images")
        response = ImageResponse(
            success=True,
            image_urls=saved_urls,
            message=f"Generated {len(saved_urls)} variations successfully",
        )
        print(f"Returning response: {response.model_dump()}")
        return response

    except HTTPException:
        raise
    except Exception as e:
        print("Unexpected error in proxy_edit:")
        print(f"Exception type: {type(e).__name__}")
        print(f"Exception message: {str(e)}")
        import traceback

        print(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/edit-async", response_model=JobResponse)
async def proxy_edit_async(request: Request):
    try:
        validate_shop(request)

        body = await request.json()

        theme = body.get("prompt_id")
        model = body.get("model_name")
        file_key = body.get("file_key")
        output_format = body.get("output_format", "jpg")
        ip_address = body.get("ip_address")

        if not ip_address:
            raise HTTPException(status_code=400, detail="ip_address is required")

        current_count = await get_generation_count(ip_address)
        if current_count >= settings.DAILY_REQ_LIMIT_FOR_FREE_USER:
            raise HTTPException(status_code=429, detail="Daily Limit Reached")

        if not file_key:
            raise HTTPException(
                status_code=400,
                detail="image key is required (use the URL returned by /upload)",
            )

        if theme not in THEMES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid theme: {theme}. Valid themes are: {', '.join(THEMES.keys())}",
            )

        job_id = str(uuid.uuid4())
        await create_job(
            job_id,
            {
                "status": JobStatus.PENDING,
                "progress": 0,
                "message": "Job queued for processing...",
            },
        )

        if LAMBDA_AVAILABLE and USE_LAMBDA_ASYNC_INVOCATION:
            try:
                print(f"[Job {job_id}] Invoking Lambda async for background processing...")

                lambda_client.invoke(
                    FunctionName=LAMBDA_FUNCTION_NAME,
                    InvocationType="Event",  # Async invocation - returns immediately
                    Payload=json.dumps(
                        {
                            "processing_job": True,  # Special flag to identify processor invocation
                            "job_id": job_id,
                            "theme": theme,
                            "file_key": file_key,
                            "output_format": output_format,
                            "model": model,
                            "ip_address": ip_address,
                        }
                    ),
                )

                print(f"[Job {job_id}] Successfully queued for background processing")

                # Return immediately - processing happens in background
                return JobResponse(
                    job_id=job_id,
                    status=JobStatus.PENDING,
                    message="Generation queued. Use /status/{job_id} to check progress.",
                )

            except Exception as invoke_error:
                print(f"[Job {job_id}] Error invoking Lambda async: {str(invoke_error)}")
                raise HTTPException(status_code=500, detail=f"Error invoking Lambda async: {str(invoke_error)}")

        else:
            print(f"[Job {job_id}] Lambda async invocation disabled, using synchronous processing")

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in async job endpoint: {str(e)}")
        await update_job(
            job_id,
            {
                "status": JobStatus.FAILED,
                "progress": 100,
                "error": str(e),
                "message": "Internal error during generation",
            },
            ttl_seconds=600,
        )
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str, request: Request):
    """
    Get the status of an async job.
    Frontend should poll this endpoint every 2-3 seconds until status is COMPLETED or FAILED.
    """
    try:
        validate_shop(request)

        job_data = await get_job(job_id)

        if not job_data:
            raise HTTPException(status_code=404, detail="Job not found or expired")

        return JobStatusResponse(
            job_id=job_id,
            status=job_data.get("status", JobStatus.PENDING),
            progress=job_data.get("progress", 0),
            image_urls=job_data.get("image_urls"),
            error=job_data.get("error"),
            message=job_data.get("message", "Processing..."),
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting job status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
