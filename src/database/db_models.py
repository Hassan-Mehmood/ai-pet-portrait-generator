from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Text,
    CheckConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from src.database.database import Base
import uuid
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY


class Session(Base):
    """Session model for storing user sessions"""

    __tablename__ = "sessions"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.uuid_generate_v4(),
    )

    user_id = Column(UUID(as_uuid=True), nullable=True)
    status = Column(String(50), default="active")

    uploaded_images = Column(ARRAY(UUID(as_uuid=True)), default=[])
    generated_images = Column(ARRAY(UUID(as_uuid=True)), default=[])

    metadata_ = Column("metadata", JSONB, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    # Relationship
    images = relationship(
        "Image", back_populates="session", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return (
            f"<Session(id={self.id}, user_id={self.user_id}, status='{self.status}')>"
        )


class Image(Base):
    """Image model for storing image information"""

    __tablename__ = "images"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.uuid_generate_v4(),
    )
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
    )

    filename = Column(String(255), nullable=False)
    storage_path = Column(String(500), nullable=False)
    public_url = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=True)
    mime_type = Column(String(100), nullable=True)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    type = Column(String(50), nullable=False)  # 'uploaded' or 'generated'
    prompt = Column(Text, nullable=True)
    original_image_id = Column(
        UUID(as_uuid=True), ForeignKey("images.id"), nullable=True
    )
    metadata_ = Column("metadata", JSONB, default=dict)

    # Relationships
    session = relationship("Session", back_populates="images")
    original_image = relationship("Image", remote_side=[id], post_update=True)

    # Add check constraint for type
    __table_args__ = (
        CheckConstraint(type.in_(["uploaded", "generated"]), name="check_image_type"),
    )

    def __repr__(self):
        return f"<Image(id={self.id}, filename='{self.filename}', type='{self.type}')>"
