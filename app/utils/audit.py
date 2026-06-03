from datetime import datetime, timezone
import json
from database import AsyncSessionLocal
from sqlalchemy import text

async def log_action(user_role: str, action: str, resource: str, metadata: dict = None):
    """Log a user action to the audit_logs database table asynchronously."""
    try:
        meta_str = json.dumps(metadata or {})
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        async with AsyncSessionLocal() as db:
            await db.execute(text("""
                INSERT INTO audit_logs (timestamp, user_role, action, resource, metadata)
                VALUES (:ts, :role, :act, :res, :meta)
            """), {
                "ts": now_str,
                "role": user_role,
                "act": action,
                "res": resource,
                "meta": meta_str
            })
            await db.commit()
    except Exception:
        # Gracefully handle audit logs insertion glitches (ensure high service availability)
        pass
