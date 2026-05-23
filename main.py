"""
app_skeleton/main.py
--------------------
Skeleton backend for a Noderouter mini-app.

Rename every occurrence of "app_skeleton" to your app name before deploying.

Sync channel  → POST /api/sync/app_skeleton     (target < 5 s)
Async channel → POST /api/async/app_skeleton    (long-running, via job queue)

Action routing via data["action"]:
  (none)              → default response
  "my_sync_action"    → example sync database read
  "my_async_action"   → example long-running async job with progress milestones
"""

import contextlib
import os
import time

import psycopg2


# ── Helpers ───────────────────────────────────────────────────────────────────

def _dsn() -> str:
    dsn = os.getenv("DATABASE_URL", "").strip()
    if not dsn:
        raise RuntimeError("DATABASE_URL is not configured in the runner environment")
    return dsn


@contextlib.contextmanager
def _get_conn(conn=None):
    """
    Use the runner-injected pooled connection when available (sync path),
    or open a fresh short-lived connection (async subprocess path).
    Never close a runner-provided connection.
    """
    if conn is not None:
        yield conn
    else:
        with psycopg2.connect(_dsn()) as own:
            yield own


# ── Sync Actions ──────────────────────────────────────────────────────────────

def _my_sync_action(data: dict, conn=None) -> dict:
    """
    Example synchronous database operation.
    Receives a pooled connection from the runner (conn injection) when available,
    or opens its own connection as a fallback.
    """
    with _get_conn(conn) as c:
        with c.cursor() as cur:
            cur.execute("SELECT NOW()")
            ts = cur.fetchone()[0]
    return {"server_time": ts.isoformat()}


# ── Async Actions ─────────────────────────────────────────────────────────────

def _my_async_action(data: dict) -> dict:
    """
    Example long-running job.
    Runs inside a ProcessPoolExecutor subprocess — no shared state with the
    daemon. Open your own connection; write progress at 10 % milestones only
    to avoid PostgreSQL MVCC dead-tuple bloat.
    Hard timeout: 300 seconds (enforced by the runner).
    """
    job_id        = data.get("_job_id", "")
    dsn           = os.getenv("DATABASE_URL", "")
    total         = 100
    milestone     = 10
    last_reported = 0

    for i in range(total):
        # --- replace with your real work ---
        time.sleep(0.05)

        progress = int(((i + 1) / total) * 100)

        if job_id and dsn and progress >= last_reported + milestone:
            last_reported = (progress // milestone) * milestone
            try:
                with psycopg2.connect(dsn) as c:
                    with c.cursor() as cur:
                        cur.execute(
                            "UPDATE noderouter_core.job_queue "
                            "SET progress = %s, updated_at = NOW() WHERE id = %s",
                            (last_reported, job_id),
                        )
                    c.commit()
            except Exception:
                pass  # never crash the job over a progress write

    return {"message": "done", "processed": total}


# ── Entrypoint ────────────────────────────────────────────────────────────────

def execute(data: dict, conn=None) -> dict:
    """
    Single entrypoint called by the runner on both channels.

    Declare `conn=None` to opt in to pooled connection injection on the sync
    channel. The async subprocess always calls execute(data) without conn.

    Raise any Exception to return HTTP 500 (sync) or mark the job failed (async).
    """
    action = str(data.get("action", "")).strip()

    if action == "my_sync_action":
        return _my_sync_action(data, conn=conn)

    if action == "my_async_action":
        return _my_async_action(data)

    # Default / fallback
    return {
        "message":         "app_skeleton is running",
        "action_received": action or "(none)",
    }
