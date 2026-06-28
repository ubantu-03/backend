import json
import uuid
import os
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import desc

from database import Base, engine, get_db, Collection, SavedRequest, Folder, Environment, EnvironmentVariable, History
from schemas import *
from runner import execute_request, get_env_variables
from seed import seed_database

# Create all tables
Base.metadata.create_all(bind=engine)

# Seed on startup
seed_database()

app = FastAPI(title="Postman Clone API", version="1.0.0")

# Allow origins: defaults to localhost; set ALLOWED_ORIGINS on Render (comma-separated)
_raw_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
allow_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Request Runner ───────────────────────────────────────────────────────────
@app.post("/api/run", response_model=RunResponse)
async def run_request(payload: RunRequestPayload, db: Session = Depends(get_db)):
    """Execute an HTTP request and save to history."""
    env_vars = {}
    if payload.environment_id:
        env_vars = get_env_variables(db, payload.environment_id)

    try:
        result = await execute_request(payload, env_vars)

        # Save to history
        history_entry = History(
            id=str(uuid.uuid4()),
            method=payload.method,
            url=payload.url,
            headers=json.dumps([h.dict() for h in payload.headers]),
            params=json.dumps([p.dict() for p in payload.params]),
            body_type=payload.body_type,
            body_content=payload.body_content,
            body_raw_lang=payload.body_raw_lang,
            auth_type=payload.auth_type,
            auth_data=json.dumps(payload.auth_data),
            response_status=result.status_code,
            response_time=result.time_ms,
            response_size=result.size_bytes,
            response_body=result.body[:50000],  # Limit stored body
            response_headers=json.dumps(result.headers),
            created_at=datetime.utcnow()
        )
        db.add(history_entry)
        db.commit()

        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


# ─── Collections ──────────────────────────────────────────────────────────────
@app.get("/api/collections", response_model=List[CollectionWithRequests])
def list_collections(db: Session = Depends(get_db)):
    collections = db.query(Collection).order_by(Collection.created_at).all()
    result = []
    for col in collections:
        requests = db.query(SavedRequest).filter(
            SavedRequest.collection_id == col.id
        ).order_by(SavedRequest.sort_order).all()
        folders = db.query(Folder).filter(Folder.collection_id == col.id).all()
        result.append(CollectionWithRequests(
            id=col.id,
            name=col.name,
            description=col.description,
            created_at=col.created_at,
            updated_at=col.updated_at,
            requests=[SavedRequestOut.model_validate(r) for r in requests],
            folders=[FolderOut.model_validate(f) for f in folders],
        ))
    return result


@app.post("/api/collections", response_model=CollectionOut)
def create_collection(data: CollectionCreate, db: Session = Depends(get_db)):
    col = Collection(id=str(uuid.uuid4()), name=data.name, description=data.description)
    db.add(col)
    db.commit()
    db.refresh(col)
    return col


@app.get("/api/collections/{collection_id}", response_model=CollectionWithRequests)
def get_collection(collection_id: str, db: Session = Depends(get_db)):
    col = db.query(Collection).filter(Collection.id == collection_id).first()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found")
    requests = db.query(SavedRequest).filter(
        SavedRequest.collection_id == collection_id
    ).order_by(SavedRequest.sort_order).all()
    folders = db.query(Folder).filter(Folder.collection_id == collection_id).all()
    return CollectionWithRequests(
        id=col.id, name=col.name, description=col.description,
        created_at=col.created_at, updated_at=col.updated_at,
        requests=[SavedRequestOut.model_validate(r) for r in requests],
        folders=[FolderOut.model_validate(f) for f in folders],
    )


@app.put("/api/collections/{collection_id}", response_model=CollectionOut)
def update_collection(collection_id: str, data: CollectionUpdate, db: Session = Depends(get_db)):
    col = db.query(Collection).filter(Collection.id == collection_id).first()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found")
    if data.name is not None:
        col.name = data.name
    if data.description is not None:
        col.description = data.description
    col.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(col)
    return col


@app.delete("/api/collections/{collection_id}")
def delete_collection(collection_id: str, db: Session = Depends(get_db)):
    col = db.query(Collection).filter(Collection.id == collection_id).first()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found")
    db.delete(col)
    db.commit()
    return {"message": "Collection deleted"}


# ─── Saved Requests ───────────────────────────────────────────────────────────
@app.post("/api/requests", response_model=SavedRequestOut)
def create_request(data: SavedRequestCreate, db: Session = Depends(get_db)):
    req = SavedRequest(id=str(uuid.uuid4()), **data.dict())
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


@app.get("/api/requests/{request_id}", response_model=SavedRequestOut)
def get_request(request_id: str, db: Session = Depends(get_db)):
    req = db.query(SavedRequest).filter(SavedRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    return req


@app.put("/api/requests/{request_id}", response_model=SavedRequestOut)
def update_request(request_id: str, data: SavedRequestUpdate, db: Session = Depends(get_db)):
    req = db.query(SavedRequest).filter(SavedRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    update_data = data.dict(exclude_none=True)
    for k, v in update_data.items():
        setattr(req, k, v)
    req.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(req)
    return req


@app.delete("/api/requests/{request_id}")
def delete_request(request_id: str, db: Session = Depends(get_db)):
    req = db.query(SavedRequest).filter(SavedRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    db.delete(req)
    db.commit()
    return {"message": "Request deleted"}


# ─── Folders ──────────────────────────────────────────────────────────────────
@app.post("/api/folders", response_model=FolderOut)
def create_folder(data: FolderCreate, db: Session = Depends(get_db)):
    folder = Folder(id=str(uuid.uuid4()), **data.dict())
    db.add(folder)
    db.commit()
    db.refresh(folder)
    return folder


@app.delete("/api/folders/{folder_id}")
def delete_folder(folder_id: str, db: Session = Depends(get_db)):
    folder = db.query(Folder).filter(Folder.id == folder_id).first()
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    db.delete(folder)
    db.commit()
    return {"message": "Folder deleted"}


# ─── Environments ─────────────────────────────────────────────────────────────
@app.get("/api/environments", response_model=List[EnvironmentOut])
def list_environments(db: Session = Depends(get_db)):
    envs = db.query(Environment).order_by(Environment.created_at).all()
    result = []
    for env in envs:
        vars_ = db.query(EnvironmentVariable).filter(EnvironmentVariable.environment_id == env.id).all()
        result.append(EnvironmentOut(
            id=env.id, name=env.name, is_active=env.is_active,
            created_at=env.created_at, updated_at=env.updated_at,
            variables=[EnvironmentVariableOut.model_validate(v) for v in vars_]
        ))
    return result


@app.post("/api/environments", response_model=EnvironmentOut)
def create_environment(data: EnvironmentCreate, db: Session = Depends(get_db)):
    env = Environment(id=str(uuid.uuid4()), name=data.name)
    db.add(env)
    db.flush()
    for var in data.variables:
        db.add(EnvironmentVariable(
            id=str(uuid.uuid4()), environment_id=env.id,
            key=var.key, value=var.value, is_enabled=var.is_enabled
        ))
    db.commit()
    db.refresh(env)
    vars_ = db.query(EnvironmentVariable).filter(EnvironmentVariable.environment_id == env.id).all()
    return EnvironmentOut(
        id=env.id, name=env.name, is_active=env.is_active,
        created_at=env.created_at, updated_at=env.updated_at,
        variables=[EnvironmentVariableOut.model_validate(v) for v in vars_]
    )


@app.put("/api/environments/{env_id}", response_model=EnvironmentOut)
def update_environment(env_id: str, data: EnvironmentUpdate, db: Session = Depends(get_db)):
    env = db.query(Environment).filter(Environment.id == env_id).first()
    if not env:
        raise HTTPException(status_code=404, detail="Environment not found")
    if data.name is not None:
        env.name = data.name
    if data.is_active is not None:
        if data.is_active:
            # Deactivate all others
            db.query(Environment).filter(Environment.id != env_id).update({"is_active": False})
        env.is_active = data.is_active
    if data.variables is not None:
        db.query(EnvironmentVariable).filter(EnvironmentVariable.environment_id == env_id).delete()
        for var in data.variables:
            db.add(EnvironmentVariable(
                id=str(uuid.uuid4()), environment_id=env_id,
                key=var.key, value=var.value, is_enabled=var.is_enabled
            ))
    env.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(env)
    vars_ = db.query(EnvironmentVariable).filter(EnvironmentVariable.environment_id == env_id).all()
    return EnvironmentOut(
        id=env.id, name=env.name, is_active=env.is_active,
        created_at=env.created_at, updated_at=env.updated_at,
        variables=[EnvironmentVariableOut.model_validate(v) for v in vars_]
    )


@app.delete("/api/environments/{env_id}")
def delete_environment(env_id: str, db: Session = Depends(get_db)):
    env = db.query(Environment).filter(Environment.id == env_id).first()
    if not env:
        raise HTTPException(status_code=404, detail="Environment not found")
    db.delete(env)
    db.commit()
    return {"message": "Environment deleted"}


# ─── History ──────────────────────────────────────────────────────────────────
@app.get("/api/history", response_model=List[HistoryOut])
def list_history(limit: int = Query(100, le=500), db: Session = Depends(get_db)):
    items = db.query(History).order_by(desc(History.created_at)).limit(limit).all()
    return items


@app.delete("/api/history")
def clear_history(db: Session = Depends(get_db)):
    db.query(History).delete()
    db.commit()
    return {"message": "History cleared"}


@app.delete("/api/history/{history_id}")
def delete_history_item(history_id: str, db: Session = Depends(get_db)):
    item = db.query(History).filter(History.id == history_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="History item not found")
    db.delete(item)
    db.commit()
    return {"message": "History item deleted"}


@app.get("/api/health")
def health():
    return {"status": "ok", "message": "Postman Clone API running"}
