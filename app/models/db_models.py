"""Database models for persistent storage."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, JSON,
    ForeignKey, Enum as SAEnum, Index
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class UserRecord(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    telegram_chat_id = Column(String, unique=True, nullable=False, index=True)
    username = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    runs = relationship("RunRecord", back_populates="user")


class RunRecord(Base):
    __tablename__ = "runs"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    chat_id = Column(String, nullable=False, index=True)
    thread_id = Column(String, nullable=False, index=True)
    input_modality = Column(String, nullable=False, default="text")
    raw_input = Column(Text, default="")
    transcript = Column(Text, default="")
    normalized_goal = Column(JSON, nullable=True)
    plan = Column(JSON, nullable=True)
    execution_status = Column(String, nullable=False, default="received")
    current_node = Column(String, default="")
    final_summary = Column(Text, default="")
    error_message = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("UserRecord", back_populates="runs")
    state_snapshots = relationship("RunStateSnapshotRecord", back_populates="run")
    interrupts = relationship("InterruptRecord", back_populates="run")
    critique_events = relationship("CritiqueEventRecord", back_populates="run")
    repair_attempts = relationship("RepairAttemptRecord", back_populates="run")
    artifacts = relationship("ArtifactRecord", back_populates="run")

    __table_args__ = (
        Index("ix_runs_status", "execution_status"),
    )


class RunStateSnapshotRecord(Base):
    __tablename__ = "run_state_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    state_json = Column(JSON, nullable=False)
    node_name = Column(String, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("RunRecord", back_populates="state_snapshots")


class InterruptRecord(Base):
    __tablename__ = "interrupts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    payload = Column(JSON, nullable=False)
    response = Column(JSON, nullable=True)
    resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    run = relationship("RunRecord", back_populates="interrupts")


class CritiqueEventRecord(Base):
    __tablename__ = "critique_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    node_name = Column(String, default="")
    verdict = Column(String, nullable=False)
    score = Column(Float, default=0.0)
    issues = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("RunRecord", back_populates="critique_events")


class RepairAttemptRecord(Base):
    __tablename__ = "repair_attempts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    attempt_number = Column(Integer, nullable=False)
    error_class = Column(String, nullable=False)
    patch_plan = Column(JSON, default=list)
    patched_files = Column(JSON, default=dict)
    validation_result = Column(Text, default="")
    success = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("RunRecord", back_populates="repair_attempts")


class ArtifactRecord(Base):
    __tablename__ = "artifacts"

    id = Column(String, primary_key=True)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    artifact_type = Column(String, nullable=False)
    content = Column(JSON, default=dict)
    artifact_url = Column(String, nullable=True)
    delivery_status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("RunRecord", back_populates="artifacts")
