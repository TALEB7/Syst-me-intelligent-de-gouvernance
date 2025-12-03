# src/database/models.py

import uuid
from datetime import datetime

from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    ForeignKey,
    JSON,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from .connection import Base


class File(Base):
    """
    Représente un fichier stocké (MinIO / staging).
    On stocke la clé, le bucket, la taille, etc.
    """
    __tablename__ = "files"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    file_key = Column(String(255), unique=True, nullable=False)  # Ajoute longueur
    bucket = Column(String(100), nullable=False, default="staging")
    size = Column(Integer, nullable=False)  # ✅ CHANGE: NOT NULL (un fichier a toujours une taille)
    created_at = Column(DateTime, nullable=False, default=func.now())  # ✅ CHANGE: func.now() pour la DB

    # relation 1 -> N avec Classification
    classifications = relationship("Classification", back_populates="file", cascade="all, delete-orphan")


class Classification(Base):
    """
    Représente une classification LLM + policy pour un fichier.
    """
    __tablename__ = "classifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    file_id = Column(UUID(as_uuid=True), ForeignKey("files.id"), nullable=False)

    sensitivity = Column(String(50), nullable=False)        # ex: "restricted"
    risk_score = Column(Integer, nullable=False)        # ex: 95

    # réponse brute du LLM (classification complète)
    llm_response = Column(JSON, nullable=False)

    # résultat des policies (actions, retention_days, final_risk_score, etc.)
    policy_result = Column(JSON, nullable=False)

    created_at = Column(DateTime, nullable=False, default=func.now())  # ✅ CHANGE: func.now()

    # relation vers File
    file = relationship("File", back_populates="classifications")


class AuditLog(Base):
    """
    Représente un événement d'audit.
    """
    __tablename__ = "audit_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_type = Column(String(100), nullable=False)    # ex: "CLASSIFICATION"
    file_id = Column(UUID(as_uuid=True), ForeignKey("files.id"), nullable=True)

    details = Column(JSON, nullable=True)          # dict libre
    timestamp = Column(DateTime, nullable=False, default=func.now())  # ✅ CHANGE: func.now()