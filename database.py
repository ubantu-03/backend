from sqlalchemy import create_engine, Column, String, Integer, Text, DateTime, Boolean, ForeignKey, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import uuid
import os

# On Render, use the persistent disk at /app/data; locally fall back to ./postman_clone.db
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./postman_clone.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class Collection(Base):
    __tablename__ = "collections"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    requests = relationship("SavedRequest", back_populates="collection", cascade="all, delete-orphan")


class SavedRequest(Base):
    __tablename__ = "saved_requests"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    collection_id = Column(String, ForeignKey("collections.id"), nullable=True)
    folder_id = Column(String, ForeignKey("folders.id"), nullable=True)
    name = Column(String, nullable=False)
    method = Column(String, default="GET")
    url = Column(Text, default="")
    headers = Column(Text, default="[]")       # JSON array
    params = Column(Text, default="[]")        # JSON array
    body_type = Column(String, default="none") # none, raw, form-data, urlencoded
    body_content = Column(Text, default="")
    body_raw_lang = Column(String, default="json")
    auth_type = Column(String, default="none") # none, bearer, basic
    auth_data = Column(Text, default="{}")     # JSON object
    description = Column(Text, default="")
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    collection = relationship("Collection", back_populates="requests")
    folder = relationship("Folder", back_populates="requests")


class Folder(Base):
    __tablename__ = "folders"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    collection_id = Column(String, ForeignKey("collections.id"), nullable=False)
    name = Column(String, nullable=False)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    requests = relationship("SavedRequest", back_populates="folder", cascade="all, delete-orphan")


class Environment(Base):
    __tablename__ = "environments"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    is_active = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    variables = relationship("EnvironmentVariable", back_populates="environment", cascade="all, delete-orphan")


class EnvironmentVariable(Base):
    __tablename__ = "environment_variables"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    environment_id = Column(String, ForeignKey("environments.id"), nullable=False)
    key = Column(String, nullable=False)
    value = Column(Text, default="")
    is_enabled = Column(Boolean, default=True)
    environment = relationship("Environment", back_populates="variables")


class History(Base):
    __tablename__ = "history"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    method = Column(String, nullable=False)
    url = Column(Text, nullable=False)
    headers = Column(Text, default="[]")
    params = Column(Text, default="[]")
    body_type = Column(String, default="none")
    body_content = Column(Text, default="")
    body_raw_lang = Column(String, default="json")
    auth_type = Column(String, default="none")
    auth_data = Column(Text, default="{}")
    response_status = Column(Integer, nullable=True)
    response_time = Column(Float, nullable=True)
    response_size = Column(Integer, nullable=True)
    response_body = Column(Text, default="")
    response_headers = Column(Text, default="{}")
    created_at = Column(DateTime, default=datetime.utcnow)
