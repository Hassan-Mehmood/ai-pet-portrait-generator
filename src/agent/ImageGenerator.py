import asyncio
import traceback
import replicate
from replicate.exceptions import ReplicateError, ModelError
from httpx import ConnectTimeout, ConnectError, ReadTimeout, TimeoutException
from src.config import settings


class ImageGenerator:
    def __init__(self, api_token: str):
        """Initialize the image generator with Replicate API token."""
        self.client = replicate.Client(api_token=api_token)

    async def generate_image(self, data: dict, model: str):
        try:
            print(f"Starting image generation with model: {model}")

            if not data.get("image_url"):
                print("Missing image_url in input data")
                return None

            if not data.get("prompt"):
                print("Missing prompt in input data")
                return None

            if model == "seedream":
                input_params = {
                    "prompt": data["prompt"],
                    "image_input": [data["image_url"]],
                    "size": "2K",
                    "aspect_ratio": "1:1",
                    "enhance_prompt": True,
                }
                model_id = "bytedance/seedream-4"
                print(f"Using seedream model: {model_id}")

            elif model == "nano-banana":
                input_params = {
                    "prompt": data["prompt"],
                    "image_input": [data["image_url"]],
                    "aspect_ratio": "1:1",
                    "output_format": data.get("output_format", "jpg"),
                }
                model_id = "google/nano-banana"
                print(f"Using nano-banana model: {model_id}")

            else:
                print(f"Unknown model: {model}")
                return None

            # Retry logic for handling connection failures
            max_retries = 3
            retry_delay = 2  # Initial delay in seconds
            last_exception = None

            for attempt in range(max_retries):
                try:
                    print(f"Attempt {attempt + 1}/{max_retries} to call Replicate API")
                    output = await asyncio.to_thread(self.client.run, model_id, input=input_params)

                    # Extract URL from output
                    if isinstance(output, list):
                        result_url = output[0].url if hasattr(output[0], "url") else str(output[0])
                        print(f"Extracted URL from list output: {result_url}")
                    else:
                        result_url = output.url if hasattr(output, "url") else str(output)
                        print(f"Extracted URL from single output: {result_url}")

                    return result_url

                except (ConnectTimeout, ConnectError, ReadTimeout, TimeoutException) as e:
                    last_exception = e
                    print(f"Connection error on attempt {attempt + 1}/{max_retries}: {type(e).__name__} - {str(e)}")

                    if attempt < max_retries - 1:
                        # Exponential backoff: 2s, 4s, 8s
                        wait_time = retry_delay * (2**attempt)
                        print(f"Retrying in {wait_time} seconds...")
                        await asyncio.sleep(wait_time)
                    else:
                        print(f"All {max_retries} attempts failed due to connection issues")
                        raise last_exception

            return None

        except ReplicateError as e:
            print("ReplicateError occurred:")
            print(f"- Status: {e.status}")
            print(f"- Title: {e.title}")
            print(f"- Detail: {e.detail}")
            print(f"- Type: {e.type}")
            print(f"- Instance: {e.instance}")
            print(f"Model: {model}, Image URL: {data.get('image_url', 'N/A')}")

            # Additional context for 500 errors
            if e.status == 500:
                print("HTTP 500 - Possible causes:")
                print("1. Image URL not accessible by Replicate")
                print("2. Invalid image format or corrupted file")
                print("3. Model server error or overload")
                print("4. Input parameters incompatible with model")

            return None

        except ModelError as e:
            print("ModelError - Error from model's code:")
            print(f"- Prediction ID: {e.prediction.id if hasattr(e.prediction, 'id') else 'N/A'}")
            print(f"- Error: {e.prediction.error if hasattr(e.prediction, 'error') else str(e)}")
            print(f"- Full traceback: {traceback.format_exc()}")
            return None

        except (ConnectTimeout, ConnectError, ReadTimeout, TimeoutException) as e:
            print("Connection timeout error after all retries:")
            print(f"- Exception type: {type(e).__name__}")
            print(f"- Exception message: {str(e)}")
            print(f"- Model: {model}")
            print(f"- Image URL: {data.get('image_url', 'N/A')}")
            print("Suggestion: Check network connectivity to Replicate API")
            return None

        except asyncio.TimeoutError:
            print("Timeout waiting for Replicate API response")
            print(f"Model: {model}, Image URL: {data.get('image_url', 'N/A')}")
            return None

        except Exception as e:
            print("Unexpected error in generate_image:")
            print(f"- Exception type: {type(e).__name__}")
            print(f"- Exception message: {str(e)}")
            print(f"- Model: {model}")
            print(f"- Data: {data}")
            print(f"- Full traceback: {traceback.format_exc()}")
            return None


generator = ImageGenerator(settings.REPLICATE_API_TOKEN)
