"""Append-only activity log for the web application.

The log is a CSV table like every other store so it is easy to export and
inspect.  It records who did what, to which record, in which tenant and when.
Secrets and passwords are never written.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from ..data_access import CsvStore

AUDIT_FIELDS = (
    "id", "organization_id", "user_id", "username", "action", "entity",
    "entity_id", "timestamp", "details",
)


def _store(data_dir) -> CsvStore:
    return CsvStore(Path(data_dir) / "audit_log.csv", AUDIT_FIELDS)


def record(
    data_dir,
    *,
    user_id,
    username: str,
    organization_id,
    action: str,
    entity: str,
    entity_id=None,
    details: str = "",
) -> None:
    """Write one audit row."""
    store = _store(data_dir)
    store.insert(
        {
            "id": store.next_id(),
            "organization_id": organization_id,
            "user_id": user_id,
            "username": username,
            "action": action,
            "entity": entity,
            "entity_id": "" if entity_id is None else entity_id,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "details": details,
        }
    )


def list_entries(data_dir, organization_id=None) -> list[dict]:
    """Return newest first, optionally limited to one organization."""
    rows = _store(data_dir).all()
    if organization_id is not None:
        rows = [
            row for row in rows
            if str(row.get("organization_id")) == str(organization_id)
        ]
    return list(reversed(rows))
