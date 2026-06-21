"""
JSON-file backed storage layer for the LMS.

Each "collection" is stored as a JSON file containing a list of dict records.
This keeps the app dependency-free (no database) while persisting data
between runs, as requested (CSV/JSON file storage).
"""

import json
import os
import threading
import uuid
from datetime import datetime

# Directory that holds all JSON data files.
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# A lock to keep file writes safe across Streamlit's threaded reruns.
_LOCK = threading.Lock()

# All collections used by the app. They are created empty on first run
# (the user asked to start with no seed data).
COLLECTIONS = [
    "users",
    "courses",
    "lessons",
    "enrollments",
    "assignments",
    "submissions",
    "attendance",
    "grades",
    "announcements",
    "links",  # parent <-> student relationships
]


def _path(collection: str) -> str:
    return os.path.join(DATA_DIR, f"{collection}.json")


def init_storage() -> None:
    """Make sure the data directory and all collection files exist."""
    os.makedirs(DATA_DIR, exist_ok=True)
    for collection in COLLECTIONS:
        path = _path(collection)
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                json.dump([], f)


def read(collection: str) -> list:
    """Return all records in a collection as a list of dicts."""
    path = _path(collection)
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def write(collection: str, records: list) -> None:
    """Overwrite a collection with the given list of records."""
    with _LOCK:
        with open(_path(collection), "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2, default=str)


def insert(collection: str, record: dict) -> dict:
    """Insert a single record, auto-assigning an id and created_at timestamp."""
    records = read(collection)
    record = dict(record)
    record.setdefault("id", str(uuid.uuid4()))
    record.setdefault("created_at", datetime.now().isoformat(timespec="seconds"))
    records.append(record)
    write(collection, records)
    return record


def update(collection: str, record_id: str, changes: dict) -> bool:
    """Apply changes to the record matching record_id. Returns True if found."""
    records = read(collection)
    found = False
    for rec in records:
        if rec.get("id") == record_id:
            rec.update(changes)
            found = True
            break
    if found:
        write(collection, records)
    return found


def delete(collection: str, record_id: str) -> bool:
    """Remove the record matching record_id. Returns True if something removed."""
    records = read(collection)
    new_records = [r for r in records if r.get("id") != record_id]
    if len(new_records) != len(records):
        write(collection, new_records)
        return True
    return False


def find(collection: str, **filters) -> list:
    """Return records that match all provided key=value filters."""
    records = read(collection)
    return [r for r in records if all(r.get(k) == v for k, v in filters.items())]


def find_one(collection: str, **filters):
    """Return the first matching record, or None."""
    results = find(collection, **filters)
    return results[0] if results else None
