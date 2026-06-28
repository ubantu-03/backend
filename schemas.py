from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from datetime import datetime


# ─── Request Runner ───────────────────────────────────────────────────────────
class KeyValue(BaseModel):
    key: str
    value: str
    enabled: bool = True
    description: str = ""


class AuthData(BaseModel):
    type: str = "none"
    bearer_token: Optional[str] = None
    basic_username: Optional[str] = None
    basic_password: Optional[str] = None


class RunRequestPayload(BaseModel):
    method: str
    url: str
    headers: List[KeyValue] = []
    params: List[KeyValue] = []
    body_type: str = "none"
    body_content: str = ""
    body_raw_lang: str = "json"
    auth_type: str = "none"
    auth_data: Dict[str, Any] = {}
    environment_id: Optional[str] = None
    timeout: int = 30


class RunResponse(BaseModel):
    status_code: int
    status_text: str
    headers: Dict[str, str]
    body: str
    time_ms: float
    size_bytes: int


# ─── Collections ──────────────────────────────────────────────────────────────
class CollectionCreate(BaseModel):
    name: str
    description: str = ""


class CollectionUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class CollectionOut(BaseModel):
    id: str
    name: str
    description: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ─── Folders ──────────────────────────────────────────────────────────────────
class FolderCreate(BaseModel):
    name: str
    collection_id: str


class FolderOut(BaseModel):
    id: str
    collection_id: str
    name: str
    sort_order: int
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Saved Requests ───────────────────────────────────────────────────────────
class SavedRequestCreate(BaseModel):
    collection_id: Optional[str] = None
    folder_id: Optional[str] = None
    name: str
    method: str = "GET"
    url: str = ""
    headers: str = "[]"
    params: str = "[]"
    body_type: str = "none"
    body_content: str = ""
    body_raw_lang: str = "json"
    auth_type: str = "none"
    auth_data: str = "{}"
    description: str = ""


class SavedRequestUpdate(BaseModel):
    name: Optional[str] = None
    method: Optional[str] = None
    url: Optional[str] = None
    headers: Optional[str] = None
    params: Optional[str] = None
    body_type: Optional[str] = None
    body_content: Optional[str] = None
    body_raw_lang: Optional[str] = None
    auth_type: Optional[str] = None
    auth_data: Optional[str] = None
    description: Optional[str] = None
    collection_id: Optional[str] = None
    folder_id: Optional[str] = None


class SavedRequestOut(BaseModel):
    id: str
    collection_id: Optional[str]
    folder_id: Optional[str]
    name: str
    method: str
    url: str
    headers: str
    params: str
    body_type: str
    body_content: str
    body_raw_lang: str
    auth_type: str
    auth_data: str
    description: str
    sort_order: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CollectionWithRequests(BaseModel):
    id: str
    name: str
    description: str
    created_at: datetime
    updated_at: datetime
    requests: List[SavedRequestOut] = []
    folders: List[FolderOut] = []

    class Config:
        from_attributes = True


# ─── Environments ─────────────────────────────────────────────────────────────
class EnvironmentVariableCreate(BaseModel):
    key: str
    value: str = ""
    is_enabled: bool = True


class EnvironmentVariableOut(BaseModel):
    id: str
    environment_id: str
    key: str
    value: str
    is_enabled: bool

    class Config:
        from_attributes = True


class EnvironmentCreate(BaseModel):
    name: str
    variables: List[EnvironmentVariableCreate] = []


class EnvironmentUpdate(BaseModel):
    name: Optional[str] = None
    variables: Optional[List[EnvironmentVariableCreate]] = None
    is_active: Optional[bool] = None


class EnvironmentOut(BaseModel):
    id: str
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    variables: List[EnvironmentVariableOut] = []

    class Config:
        from_attributes = True


# ─── History ──────────────────────────────────────────────────────────────────
class HistoryOut(BaseModel):
    id: str
    method: str
    url: str
    headers: str
    params: str
    body_type: str
    body_content: str
    body_raw_lang: str
    auth_type: str
    auth_data: str
    response_status: Optional[int]
    response_time: Optional[float]
    response_size: Optional[int]
    response_body: str
    response_headers: str
    created_at: datetime

    class Config:
        from_attributes = True
