import asyncio
import os
import httpx

from typing import Optional
from fastapi import Request, HTTPException

from src.agent.ImageGenerator import generator
from src.utils.cache import increment_generation_count, update_job

from src.config import settings

from src.utils.s3 import s3_client

from src.utils.constants import THEMES

from src.types.models import JobStatus


ALLOWED_SHOP = os.getenv("ALLOWED_SHOP")


async def generate_single_variation(
    i: int, prompt: str, file_key: str, output_format: str, model: str
) -> Optional[str]:
    try:
        image_url = f"https://{settings.S3_BUCKET_NAME}.s3.amazonaws.com/{file_key}"
        print(f"Input image URL: {image_url}")
        image_url_result = await generator.generate_image(
            {
                "prompt": prompt,
                "image_url": image_url,
                "output_format": output_format,
            },
            model,
        )

        if not image_url_result:
            print("Replicate returned None/empty result")
            return None

        print(f"Successfully generated image: {image_url_result}")

        try:
            print("Downloading image from Replicate...")
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(image_url_result)
                response.raise_for_status()
                image_bytes = response.content

            print(f"Downloaded {len(image_bytes)} bytes")

        except httpx.HTTPStatusError as e:
            print(f"HTTP error downloading image: {e.response.status_code}")
            print(f"Response: {e.response.text[:200]}")
            return None

        except httpx.TimeoutException:
            print("Timeout downloading image from Replicate")
            return None

        except Exception as e:
            print(f"Error downloading image: {type(e).__name__} - {str(e)}")
            return None

        try:
            file_name_parts = file_key.rsplit(".", 1)
            if len(file_name_parts) == 2:
                unique_file_key = f"{file_name_parts[0]}_variation_{i}.{file_name_parts[1]}"
            else:
                unique_file_key = f"{file_key}_variation_{i}"

            # Run blocking S3 upload in thread pool to avoid blocking event loop
            save_result = await asyncio.to_thread(s3_client.upload_bytes, image_bytes, unique_file_key)

            if save_result["status"] == "success":
                print(f"✓ Successfully saved to S3: {save_result['url']}")
                return save_result["url"]
            else:
                print(f"S3 upload failed: {save_result}")
                # Return Replicate URL as fallback
                print("Returning original Replicate URL as fallback")
                return image_url_result

        except Exception as e:
            print(f"Error uploading to S3: {type(e).__name__} - {str(e)}")
            print("Returning original Replicate URL as fallback")
            return image_url_result

    except Exception as e:
        print("Unexpected error in generate_single_variation:")
        print(f"Exception type: {type(e).__name__}")
        print(f"Exception message: {str(e)}")
        print(f"Prompt: {prompt[:50]}")
        print(f"File key: {file_key}")
        import traceback

        print(f"Traceback: {traceback.format_exc()}")
        return None


def validate_shop(request: Request) -> str:
    """
    Validate that the request is from the allowed shop.
    Returns the shop parameter if valid, raises HTTPException if not.
    """
    # Get shop parameter from query string
    shop = request.query_params.get("shop")

    if not shop:
        raise HTTPException(status_code=400, detail="Missing shop parameter in request")

    if shop != ALLOWED_SHOP:
        print(f"Unauthorized shop access attempt: {shop}")
        raise HTTPException(
            status_code=403,
            detail=f"Access denied for shop: {shop}. Only {ALLOWED_SHOP} is allowed.",
        )

    return shop


# ---------- ASYNC ENDPOINTS (For Shopify 30s Timeout Issue) ----------
async def process_generation_job(
    job_id: str, theme: str, file_key: str, output_format: str, model: str, ip_address: str
):
    try:
        await update_job(
            job_id, {"status": JobStatus.PROCESSING, "progress": 10, "message": "Starting image generation..."}
        )

        prompts = THEMES[theme]
        print(f"[Job {job_id}] Starting generation")

        total_variations = len(prompts)

        # Create all generation tasks to run in PARALLEL
        tasks = [
            generate_single_variation(i, prompt, file_key, output_format, model) for i, prompt in enumerate(prompts)
        ]

        # Track progress as tasks complete (they run in parallel but we update as each finishes)
        saved_urls = []
        failed_variations = []
        completed_count = 0

        # Use asyncio.as_completed to process results as they finish (still runs in parallel!)
        for coro in asyncio.as_completed(tasks):
            result = await coro
            completed_count += 1

            # Calculate progress based on completed tasks (10% to 95%)
            progress = 10 + int((completed_count / total_variations) * 85)

            if isinstance(result, str):
                saved_urls.append(result)
                print(f"[Job {job_id}] ✓ Variation {completed_count}/{total_variations} completed")
            elif isinstance(result, Exception):
                failed_variations.append(completed_count - 1)
                print(f"[Job {job_id}] ✗ Exception: {type(result).__name__} - {str(result)}")
            else:
                failed_variations.append(completed_count - 1)
                print(f"[Job {job_id}] ✗ Returned None")

            # Update progress after each variation completes
            await update_job(
                job_id,
                {
                    "status": JobStatus.PROCESSING,
                    "progress": progress,
                    "message": f"Completed {completed_count} of {total_variations} designs...",
                },
            )

        await increment_generation_count(ip_address)

        if not saved_urls:
            await update_job(
                job_id,
                {
                    "status": JobStatus.FAILED,
                    "progress": 100,
                    "error": "Failed to generate any variations",
                    "message": "All generation attempts failed",
                },
                ttl_seconds=600,
            )
            return

        await update_job(
            job_id,
            {
                "status": JobStatus.COMPLETED,
                "progress": 100,
                "image_urls": saved_urls,
                "message": f"Generated {len(saved_urls)} variations successfully",
            },
            ttl_seconds=3600,
        )

        print(f"[Job {job_id}] ✓ Completed successfully with {len(saved_urls)} images")

    except Exception as e:
        print(f"[Job {job_id}] ✗ Error: {str(e)}")
        import traceback

        print(f"[Job {job_id}] Traceback: {traceback.format_exc()}")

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
