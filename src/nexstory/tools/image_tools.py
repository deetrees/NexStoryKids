# src/nexstory/tools/image_tools.py

import os
import replicate
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from tenacity import retry, stop_after_attempt, wait_exponential

# Initialize Replicate client once
try:
    REPLICATE_CLIENT = replicate.Client(api_token=os.environ["REPLICATE_API_TOKEN"])
except Exception as e:
    print(f"CRITICAL: Failed to initialize Replicate client. REPLICATE_API_TOKEN might be missing. Error: {e}")
    REPLICATE_CLIENT = None

class GenerateImageInput(BaseModel):
    """Input schema for the generate_image tool."""
    prompt: str = Field(description="A detailed text prompt describing the scene to be generated.")
    source_image_url: str = Field(None, description="Optional URL to a user's photo to be used as a reference for the main character.")

class ImageGenerationTool(BaseTool):
    name: str = "Generate Storybook Image"
    description: str = (
        "A powerful AI tool that generates a single, high-quality storybook illustration. "
        "It can create an image from a text prompt alone, or it can use a source photo URL "
        "to ensure the character in the image looks like the person in the photo."
    )
    args_schema: type[BaseModel] = GenerateImageInput

    @retry(wait=wait_exponential(multiplier=1, min=4, max=10), stop=stop_after_attempt(3))
    def _run(self, prompt: str, source_image_url: str = None) -> str:
        """
        Generates an image using Google's Nano Banana 3 model via Replicate.
        Returns an image URL on success, or a detailed error message on failure.
        """
        if not REPLICATE_CLIENT:
            return "Error: Replicate client is not initialized. Check API keys."

        try:
            input_payload = {
                "prompt": prompt,
                "aspect_ratio": "16:9",
                "resolution": "2K",
                "output_format": "png",
                "thinking_level": "high",
            }
            
            if source_image_url:
                input_payload["image_input"] = [source_image_url]

            print(f"Running Nano Banana 3 with prompt: {prompt[:100]}...")
            output = REPLICATE_CLIENT.run(
                "google/nano-banana-3",
                input=input_payload
            )
            print(f"Replicate output: {output}")

            # Nano Banana returns a string URL or list depending on version
            if isinstance(output, str) and output.startswith("http"):
                return output
            elif isinstance(output, list) and output and isinstance(output[0], str) and output[0].startswith("http"):
                return output[0]
            else:
                return f"Error: Unexpected output format from Nano Banana 3: {output}"

        except replicate.exceptions.ReplicateError as e:
            return f"Error: Replicate API error. Status: {e.status}. Detail: {e.detail}"
        except Exception as e:
            return f"Error: An unexpected error occurred during image generation: {e}"
