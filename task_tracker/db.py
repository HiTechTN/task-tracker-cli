"""Database operations for the Task Tracker."""

import os
from contextlib import contextmanager
from datetime import datetime
from typing import Generator, Optional

import psycopg2
import psycopg2.extras
from psycopg2 import sql

def _get_db_url() -> str:
    """Get the database URL from env or fall back to local dev default."""
    return os.getenv(
        "DATABASE_URL",
        "postgresql://opencode:opencode_mcp_pass@localhost:5432/opencode_mcp",
    )


@contextmanager
def _get_connection() -> Generator:
    """Get a database connection as a context manager."""
    conn = psycopg2.connect(_get_db_url())
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def add_task(description: str, priority: str = "medium") -> int:
    """Add a new task and return its ID."""
    with _get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql.SQL(
                    "INSERT INTO tasks (description, priority) VALUES (%s, %s) RETURNING id"
                ),
                [description, priority],
            )
            (task_id,) = cur.fetchone()
            return task_id


def list_tasks(status: Optional[str] = None) -> list[dict]:
    """List tasks, optionally filtered by status."""
    with _get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            if status:
                cur.execute(
                    sql.SQL(
                        "SELECT * FROM tasks WHERE status = %s ORDER BY "
                        "CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 WHEN 'low' THEN 3 END, "
                        "created_at DESC"
                    ),
                    [status],
                )
            else:
                cur.execute(
                    sql.SQL(
                        "SELECT * FROM tasks ORDER BY "
                        "CASE WHEN status = 'pending' THEN 0 ELSE 1 END, "
                        "CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 WHEN 'low' THEN 3 END, "
                        "created_at DESC"
                    )
                )
            return [dict(row) for row in cur.fetchall()]


def complete_task(task_id: int) -> bool:
    """Mark a task as done. Returns True if a task was updated."""
    with _get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql.SQL(
                    "UPDATE tasks SET status = 'done', completed_at = %s WHERE id = %s AND status = 'pending'"
                ),
                [datetime.now(), task_id],
            )
            return cur.rowcount > 0


def delete_task(task_id: int) -> bool:
    """Delete a task by ID. Returns True if a task was deleted."""
    with _get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql.SQL("DELETE FROM tasks WHERE id = %s"),
                [task_id],
            )
            return cur.rowcount > 0


def get_stats() -> dict:
    """Get task statistics."""
    with _get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                sql.SQL(
                    """
                    SELECT
                        COUNT(*) AS total,
                        COUNT(*) FILTER (WHERE status = 'pending') AS pending,
                        COUNT(*) FILTER (WHERE status = 'done') AS done,
                        COUNT(*) FILTER (WHERE priority = 'high' AND status = 'pending') AS high_priority,
                        COUNT(*) FILTER (WHERE priority = 'medium' AND status = 'pending') AS medium_priority,
                        COUNT(*) FILTER (WHERE priority = 'low' AND status = 'pending') AS low_priority
                    FROM tasks
                    """
                )
            )
            return dict(cur.fetchone())
