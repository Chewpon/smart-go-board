import secrets
import time
from typing import Dict, Optional
from fastapi import HTTPException, Header, Depends
from pydantic import BaseModel

# In-memory session store (simple for single-instance app)
# Map token -> SessionData
SESSIONS: Dict[str, "SessionData"] = {}

class SessionData(BaseModel):
    username: str
    created_at: float
    usage_count: int = 0
    max_quota: int = 50

def create_session(username: str) -> str:
    token = secrets.token_hex(16)
    SESSIONS[token] = SessionData(
        username=username,
        created_at=time.time()
    )
    return token

def get_session(x_token: Optional[str] = Header(None, alias="X-Token")) -> Optional[SessionData]:
    """Retrieve session from header token."""
    if not x_token:
        return None
    return SESSIONS.get(x_token)

async def verify_session(x_token: str = Header(..., alias="X-Token")):
    """
    FastAPI Dependency: Verifies the session token exists.
    Raises 401 if invalid.
    """
    session = SESSIONS.get(x_token)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session token")
    
    return x_token
