import httpx
import time
import json
import re
from typing import Dict, Any, List
from schemas import RunRequestPayload, RunResponse, KeyValue
from sqlalchemy.orm import Session
from database import EnvironmentVariable, Environment


def resolve_variables(text: str, variables: Dict[str, str]) -> str:
    """Replace {{variable}} patterns with their values."""
    def replace_var(match):
        key = match.group(1).strip()
        return variables.get(key, match.group(0))
    return re.sub(r'\{\{([^}]+)\}\}', replace_var, text)


def get_env_variables(db: Session, environment_id: str) -> Dict[str, str]:
    """Fetch environment variables as a dict."""
    if not environment_id:
        return {}
    env = db.query(Environment).filter(Environment.id == environment_id).first()
    if not env:
        return {}
    return {v.key: v.value for v in env.variables if v.is_enabled}


async def execute_request(payload: RunRequestPayload, env_vars: Dict[str, str]) -> RunResponse:
    """Execute an HTTP request and return the response."""
    # Resolve variables in URL
    url = resolve_variables(payload.url, env_vars)

    # Build query params
    params = {}
    for p in payload.params:
        if p.enabled and p.key:
            params[resolve_variables(p.key, env_vars)] = resolve_variables(p.value, env_vars)

    # Build headers
    headers = {}
    for h in payload.headers:
        if h.enabled and h.key:
            headers[resolve_variables(h.key, env_vars)] = resolve_variables(h.value, env_vars)

    # Handle authorization
    if payload.auth_type == "bearer":
        token = payload.auth_data.get("bearer_token", "")
        token = resolve_variables(token, env_vars)
        headers["Authorization"] = f"Bearer {token}"
    elif payload.auth_type == "basic":
        import base64
        username = resolve_variables(payload.auth_data.get("basic_username", ""), env_vars)
        password = resolve_variables(payload.auth_data.get("basic_password", ""), env_vars)
        credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
        headers["Authorization"] = f"Basic {credentials}"

    # Build request body
    content = None
    data = None
    files = None

    if payload.body_type == "raw":
        body_content = resolve_variables(payload.body_content, env_vars)
        if payload.body_raw_lang == "json":
            headers.setdefault("Content-Type", "application/json")
        elif payload.body_raw_lang == "xml":
            headers.setdefault("Content-Type", "application/xml")
        elif payload.body_raw_lang == "html":
            headers.setdefault("Content-Type", "text/html")
        else:
            headers.setdefault("Content-Type", "text/plain")
        content = body_content.encode("utf-8") if body_content else None

    elif payload.body_type == "urlencoded":
        try:
            form_data = json.loads(payload.body_content)
            data = {resolve_variables(k, env_vars): resolve_variables(v, env_vars)
                    for k, v in form_data.items()}
        except Exception:
            data = {}

    elif payload.body_type == "formdata":
        try:
            form_items = json.loads(payload.body_content)
            data = {resolve_variables(item["key"], env_vars): resolve_variables(item["value"], env_vars)
                    for item in form_items if item.get("key")}
        except Exception:
            data = {}

    start = time.time()
    try:
        async with httpx.AsyncClient(timeout=payload.timeout, follow_redirects=True) as client:
            response = await client.request(
                method=payload.method.upper(),
                url=url,
                params=params if params else None,
                headers=headers if headers else None,
                content=content,
                data=data,
            )
        elapsed = (time.time() - start) * 1000

        # Try to get body as text
        try:
            body = response.text
        except Exception:
            body = response.content.decode("utf-8", errors="replace")

        return RunResponse(
            status_code=response.status_code,
            status_text=response.reason_phrase or "",
            headers=dict(response.headers),
            body=body,
            time_ms=round(elapsed, 2),
            size_bytes=len(response.content),
        )
    except httpx.TimeoutException:
        elapsed = (time.time() - start) * 1000
        raise ValueError(f"Request timed out after {payload.timeout}s")
    except httpx.ConnectError as e:
        raise ValueError(f"Connection error: {str(e)}")
    except httpx.InvalidURL:
        raise ValueError(f"Invalid URL: {url}")
    except Exception as e:
        raise ValueError(f"Request failed: {str(e)}")
