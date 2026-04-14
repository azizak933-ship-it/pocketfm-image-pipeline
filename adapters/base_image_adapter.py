from abc import ABC, abstractmethod
from typing import Optional
from pydantic import BaseModel


class ImageResult(BaseModel):
    image_url: Optional[str] = None
    local_path: Optional[str] = None
    metadata: dict = {}
    generation_time_ms: int = 0


class BaseImageAdapter(ABC):
    @abstractmethod
    async def generate_image(
        self, prompt: str, aspect_ratio: str, model: str
    ) -> ImageResult:
        """Generate an image from a prompt. Returns the result with URL or local path."""
        ...

    @abstractmethod
    async def check_health(self) -> bool:
        """Check if the image generation service is available."""
        ...

    @abstractmethod
    async def close(self):
        """Clean up resources."""
        ...
