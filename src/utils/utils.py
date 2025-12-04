"""
Utility functions for file operations and image management
"""

import os
import shutil
import uuid
from pathlib import Path
from typing import Optional, List
import aiofiles
import aiohttp
from datetime import datetime


class ImageManager:
    """Class for managing image files and operations"""
    
    def __init__(self, base_dir: str = "outputs"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(exist_ok=True)
    
    def generate_unique_filename(self, original_filename: str, prefix: str = "") -> str:
        """Generate a unique filename with timestamp and UUID"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        name, ext = os.path.splitext(original_filename)
        
        if prefix:
            return f"{prefix}_{timestamp}_{unique_id}{ext}"
        return f"{timestamp}_{unique_id}{ext}"
    
    async def save_uploaded_file(self, file_content: bytes, filename: str) -> str:
        """Save uploaded file to disk"""
        unique_filename = self.generate_unique_filename(filename, "upload")
        file_path = self.base_dir / unique_filename
        
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(file_content)
        
        return str(file_path)
    
    async def download_and_save_image(self, image_url: str, prefix: str = "generated") -> str:
        """Download image from URL and save to disk"""
        async with aiohttp.ClientSession() as session:
            async with session.get(image_url) as response:
                if response.status == 200:
                    content = await response.read()
                    filename = f"{prefix}_{uuid.uuid4().hex[:8]}.jpg"
                    file_path = self.base_dir / filename
                    
                    async with aiofiles.open(file_path, 'wb') as f:
                        await f.write(content)
                    
                    return str(file_path)
                else:
                    raise Exception(f"Failed to download image: {response.status}")
    
    def get_image_info(self, file_path: str) -> dict:
        """Get image file information"""
        path = Path(file_path)
        if not path.exists():
            return {"error": "File not found"}
        
        stat = path.stat()
        return {
            "filename": path.name,
            "file_path": str(path),
            "file_size": stat.st_size,
            "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat()
        }
    
    def list_images(self, prefix: Optional[str] = None) -> List[dict]:
        """List all images in the output directory"""
        images = []
        for file_path in self.base_dir.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.webp']:
                if prefix is None or file_path.name.startswith(prefix):
                    images.append(self.get_image_info(str(file_path)))
        return sorted(images, key=lambda x: x['created_at'], reverse=True)
    
    def delete_image(self, file_path: str) -> bool:
        """Delete an image file"""
        try:
            path = Path(file_path)
            if path.exists() and path.is_file():
                path.unlink()
                return True
            return False
        except Exception:
            return False
    
    def cleanup_old_images(self, days: int = 7) -> int:
        """Clean up images older than specified days"""
        cutoff_time = datetime.now().timestamp() - (days * 24 * 60 * 60)
        deleted_count = 0
        
        for file_path in self.base_dir.iterdir():
            if file_path.is_file() and file_path.stat().st_mtime < cutoff_time:
                try:
                    file_path.unlink()
                    deleted_count += 1
                except Exception:
                    pass
        
        return deleted_count


# Global instance
image_manager = ImageManager()
