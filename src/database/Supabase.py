"""
Supabase Database Service for Mixtiles Image Generator
Handles file storage, session management, and image metadata
"""

import uuid
import logging
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from supabase import create_client, Client
from src.config import settings

logger = logging.getLogger(__name__)


class SupabaseDB:
    """
    Database service for managing images and sessions with Supabase
    """

    def __init__(self):
        """Initialize Supabase client"""
        try:
            self.supabase: Client = create_client(
                settings.SUPABASE_URL, settings.SUPABASE_KEY
            )
            self.bucket_name = "mixtileBucket"
            logger.info("Supabase client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Supabase client: {e}")
            raise

    async def upload_image(
        self,
        file_content: bytes,
        filename: str,
        mime_type: str = "image/jpeg",
    ) -> Dict[str, Any]:
        """
        Upload image to Supabase Storage and store metadata

        Args:
            file_content: Image file content
            filename: Original filename
            mime_type: MIME type of the image

        Returns:
            Dictionary with upload details
        """
        try:
            # Generate unique filename
            file_extension = filename.split(".")[-1] if "." in filename else "jpg"
            unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
            storage_path = f"uploads/{unique_filename}"

            # Upload to Supabase Storage
            upload_result = self.supabase.storage.from_(self.bucket_name).upload(
                storage_path, file_content, file_options={"content-type": mime_type}
            )

            # Check if upload was successful
            if hasattr(upload_result, "error") and upload_result.error:
                raise Exception(f"Storage upload failed: {upload_result.error}")
            elif (
                hasattr(upload_result, "data")
                and upload_result.data
                and "error" in upload_result.data
            ):
                raise Exception(f"Storage upload failed: {upload_result.data['error']}")

            # Get public URL
            public_url = self.supabase.storage.from_(self.bucket_name).get_public_url(
                storage_path
            )

            # Store metadata in database
            image_data = {
                "id": str(uuid.uuid4()),
                "filename": filename,
                "storage_path": storage_path,
                "public_url": public_url,
                "file_size": len(file_content),
                "mime_type": mime_type,
                "uploaded_at": datetime.now(timezone.utc).isoformat(),
                "type": "uploaded",
            }

            logger.info(f"Image uploaded successfully: {unique_filename}")
            return {
                "success": True,
                "image_id": image_data["id"],
                "public_url": public_url,
                "storage_path": storage_path,
                "filename": unique_filename,
            }

        except Exception as e:
            logger.error(f"Failed to upload image: {e}")
            return {"success": False, "error": str(e)}

    async def save_generated_image(
        self,
        image_url: str,
        prompt: str,
        original_image_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Save generated image URL and metadata

        Args:
            image_url: URL of the generated image
            prompt: Generation prompt used
            original_image_id: ID of the original uploaded image

        Returns:
            Dictionary with save details
        """
        try:
            # Generate unique filename for the generated image
            unique_filename = f"generated_{uuid.uuid4().hex}.jpg"
            storage_path = f"generated/{unique_filename}"

            # Download the generated image
            import httpx

            async with httpx.AsyncClient() as client:
                response = await client.get(image_url)
                response.raise_for_status()
                image_content = response.content

            # Upload to Supabase Storage
            upload_result = self.supabase.storage.from_(self.bucket_name).upload(
                storage_path, image_content, file_options={"content-type": "image/jpeg"}
            )

            # Check if upload was successful
            if hasattr(upload_result, "error") and upload_result.error:
                raise Exception(f"Storage upload failed: {upload_result.error}")
            elif (
                hasattr(upload_result, "data")
                and upload_result.data
                and "error" in upload_result.data
            ):
                raise Exception(f"Storage upload failed: {upload_result.data['error']}")

            # Get public URL
            public_url = self.supabase.storage.from_(self.bucket_name).get_public_url(
                storage_path
            )

            # Store metadata in database
            image_data = {
                "id": str(uuid.uuid4()),
                "filename": unique_filename,
                "storage_path": storage_path,
                "public_url": public_url,
                "file_size": len(image_content),
                "mime_type": "image/jpeg",
                "uploaded_at": datetime.now(timezone.utc).isoformat(),
                "type": "generated",
                "prompt": prompt,
                "original_image_id": original_image_id,
            }

            logger.info(f"Generated image saved successfully: {unique_filename}")
            return {
                "success": True,
                "image_id": image_data["id"],
                "public_url": public_url,
                "storage_path": storage_path,
                "filename": unique_filename,
            }

        except Exception as e:
            logger.error(f"Failed to save generated image: {e}")
            return {"success": False, "error": str(e)}

    async def get_image_by_id(self, image_id: str) -> Optional[Dict[str, Any]]:
        """
        Get image details by ID

        Args:
            image_id: Image ID

        Returns:
            Image data or None
        """
        try:
            result = (
                self.supabase.table("images").select("*").eq("id", image_id).execute()
            )
            return result.data[0] if result.data else None

        except Exception as e:
            logger.error(f"Failed to get image by ID: {e}")
            return None

    async def get_image_by_url(self, public_url: str) -> Optional[Dict[str, Any]]:
        """
        Get image details by public URL

        Args:
            public_url: Public URL of the image

        Returns:
            Image data or None
        """
        try:
            result = (
                self.supabase.table("images")
                .select("*")
                .eq("public_url", public_url)
                .execute()
            )
            return result.data[0] if result.data else None

        except Exception as e:
            logger.error(f"Failed to get image by URL: {e}")
            return None

    async def delete_image(self, image_id: str) -> bool:
        """
        Delete image from storage and database

        Args:
            image_id: Image ID

        Returns:
            Success status
        """
        try:
            # Get image details
            image = await self.get_image_by_id(image_id)
            if not image:
                return False

            # Delete from storage
            self.supabase.storage.from_(self.bucket_name).remove(
                [image["storage_path"]]
            )

            # Delete from database
            self.supabase.table("images").delete().eq("id", image_id).execute()

            logger.info(f"Image deleted successfully: {image_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to delete image: {e}")
            return False

    async def get_public_url(self, storage_path: str) -> str:
        """
        Get public URL for a storage path

        Args:
            storage_path: Path in Supabase Storage

        Returns:
            Public URL
        """
        try:
            return self.supabase.storage.from_(self.bucket_name).get_public_url(
                storage_path
            )
        except Exception as e:
            logger.error(f"Failed to get public URL: {e}")
            return ""

    async def get_recent_sessions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent sessions with their images and metadata

        Args:
            limit: Maximum number of sessions to return

        Returns:
            List of recent sessions with their data
        """
        try:
            # Get recent sessions
            sessions_result = (
                self.supabase.table("sessions")
                .select("*")
                .order("created_at", desc=True)
                .limit(limit)
                .execute()
            )

            recent_sessions = []
            for session in sessions_result.data:
                # Get images for each session
                session_images = await self.get_session_images(session["id"])

                # Add images to session data
                session_with_images = {**session, "images": session_images}
                recent_sessions.append(session_with_images)

            return recent_sessions

        except Exception as e:
            logger.error(f"Failed to get recent sessions: {e}")
            return []


# Global instance
supabase = SupabaseDB()
