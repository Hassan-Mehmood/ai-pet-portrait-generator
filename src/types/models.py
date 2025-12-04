from pydantic import BaseModel
from typing import Optional, List
from enum import Enum


class ImageResponse(BaseModel):
    success: bool
    image_urls: Optional[List[str]] = None
    image_url: Optional[str] = None  # For single image responses
    message: Optional[str] = None
    error: Optional[str] = None


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    message: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: JobStatus
    progress: int  # 0-100
    image_urls: Optional[List[str]] = None
    error: Optional[str] = None
    message: Optional[str] = None
