"""
Generic CSV-based CRUD model.
Each entity gets a CSV file. This base class handles all read/write ops.
Thread-safe with file locking via a simple lock dict.
"""

import os
import uuid
import threading
from datetime import datetime, timezone

import pandas as pd

from config import Config

_locks = {}
_lock_master = threading.Lock()


def _get_lock(filepath):
    with _lock_master:
        if filepath not in _locks:
            _locks[filepath] = threading.Lock()
        return _locks[filepath]


class BaseModel:
    """Generic CSV CRUD for any entity."""

    CSV_FILE = ""  # Override in subclass
    COLUMNS = []  # Override in subclass - list of column names
    SEARCHABLE = []  # Columns to search in text search
    SORTABLE = []  # Columns that can be sorted

    @classmethod
    def _filepath(cls):
        return os.path.join(Config.CSV_DB_PATH, cls.CSV_FILE)

    @classmethod
    def _ensure_file(cls):
        fp = cls._filepath()
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        if not os.path.exists(fp):
            df = pd.DataFrame(columns=cls.COLUMNS)
            df.to_csv(fp, index=False)
        return fp

    @classmethod
    def _read(cls):
        fp = cls._ensure_file()
        lock = _get_lock(fp)
        with lock:
            return cls._read_unlocked(fp)

    @classmethod
    def _read_unlocked(cls, fp):
        """Read without locking (caller must hold the lock)."""
        try:
            df = pd.read_csv(fp, dtype=str, keep_default_na=False)
        except pd.errors.EmptyDataError:
            df = pd.DataFrame(columns=cls.COLUMNS)
        for col in cls.COLUMNS:
            if col not in df.columns:
                df[col] = ""
        return df

    @classmethod
    def _write(cls, df):
        fp = cls._ensure_file()
        lock = _get_lock(fp)
        with lock:
            df.to_csv(fp, index=False)

    @classmethod
    def _write_unlocked(cls, fp, df):
        """Write without locking (caller must hold the lock)."""
        df.to_csv(fp, index=False)

    @classmethod
    def list_all(cls, filters=None, search=None, sort_by=None, sort_order="asc",
                 page=1, per_page=50):
        """List with filtering, search, sorting, pagination."""
        df = cls._read()

        # Apply filters (exact match)
        if filters:
            for key, value in filters.items():
                if key in df.columns and value:
                    df = df[df[key].str.lower() == str(value).lower()]

        # Text search across searchable columns
        if search and cls.SEARCHABLE:
            mask = pd.Series([False] * len(df), index=df.index)
            for col in cls.SEARCHABLE:
                if col in df.columns:
                    mask = mask | df[col].str.lower().str.contains(search.lower(), na=False)
            df = df[mask]

        total = len(df)

        # Sort
        if sort_by and sort_by in df.columns:
            ascending = sort_order.lower() != "desc"
            df = df.sort_values(by=sort_by, ascending=ascending)
        else:
            # Default: newest first
            if "created_at" in df.columns:
                df = df.sort_values(by="created_at", ascending=False)

        # Paginate
        start = (page - 1) * per_page
        end = start + per_page
        df_page = df.iloc[start:end]

        return {
            "items": df_page.to_dict("records"),
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": max(1, (total + per_page - 1) // per_page),
        }

    @classmethod
    def get_by_id(cls, record_id):
        """Get single record by ID."""
        df = cls._read()
        match = df[df["id"] == str(record_id)]
        if match.empty:
            return None
        return match.iloc[0].to_dict()

    @classmethod
    def get_by_field(cls, field, value):
        """Get records matching a field value."""
        df = cls._read()
        if field not in df.columns:
            return []
        matches = df[df[field].str.lower() == str(value).lower()]
        return matches.to_dict("records")

    @classmethod
    def create(cls, data):
        """Create a new record. Returns the created record dict."""
        fp = cls._ensure_file()
        lock = _get_lock(fp)
        with lock:
            df = cls._read_unlocked(fp)
            record = {"id": str(uuid.uuid4())}
            now = datetime.now(timezone.utc).isoformat()

            for col in cls.COLUMNS:
                if col == "id":
                    continue
                elif col == "created_at":
                    record[col] = now
                elif col == "updated_at":
                    record[col] = now
                else:
                    record[col] = str(data.get(col, ""))

            new_row = pd.DataFrame([record])
            df = pd.concat([df, new_row], ignore_index=True)
            cls._write_unlocked(fp, df)
            return record

    @classmethod
    def bulk_create(cls, items):
        """Bulk create multiple records."""
        fp = cls._ensure_file()
        lock = _get_lock(fp)
        with lock:
            df = cls._read_unlocked(fp)
            now = datetime.now(timezone.utc).isoformat()
            records = []

            for data in items:
                record = {"id": str(uuid.uuid4())}
                for col in cls.COLUMNS:
                    if col == "id":
                        continue
                    elif col == "created_at":
                        record[col] = now
                    elif col == "updated_at":
                        record[col] = now
                    else:
                        record[col] = str(data.get(col, ""))
                records.append(record)

            new_rows = pd.DataFrame(records)
            df = pd.concat([df, new_rows], ignore_index=True)
            cls._write_unlocked(fp, df)
            return records

    @classmethod
    def update(cls, record_id, data):
        """Update a record by ID. Returns updated record or None."""
        fp = cls._ensure_file()
        lock = _get_lock(fp)
        with lock:
            df = cls._read_unlocked(fp)
            idx = df.index[df["id"] == str(record_id)]
            if idx.empty:
                return None

            now = datetime.now(timezone.utc).isoformat()
            for col in cls.COLUMNS:
                if col in ("id", "created_at"):
                    continue
                elif col == "updated_at":
                    df.loc[idx, col] = now
                elif col in data:
                    df.loc[idx, col] = str(data[col])

            cls._write_unlocked(fp, df)
            return df.loc[idx].iloc[0].to_dict()

    @classmethod
    def delete(cls, record_id):
        """Delete by ID. Returns True if deleted."""
        fp = cls._ensure_file()
        lock = _get_lock(fp)
        with lock:
            df = cls._read_unlocked(fp)
            before = len(df)
            df = df[df["id"] != str(record_id)]
            if len(df) == before:
                return False
            cls._write_unlocked(fp, df)
            return True

    @classmethod
    def delete_by_field(cls, field, value):
        """Delete all records matching field=value."""
        fp = cls._ensure_file()
        lock = _get_lock(fp)
        with lock:
            df = cls._read_unlocked(fp)
            before = len(df)
            df = df[df[field] != str(value)]
            cls._write_unlocked(fp, df)
            return before - len(df)

    @classmethod
    def count(cls, filters=None):
        """Count records, optionally filtered."""
        df = cls._read()
        if filters:
            for key, value in filters.items():
                if key in df.columns and value:
                    df = df[df[key].str.lower() == str(value).lower()]
        return len(df)

    @classmethod
    def exists(cls, field, value):
        """Check if a record with field=value exists."""
        df = cls._read()
        if field not in df.columns:
            return False
        return not df[df[field].str.lower() == str(value).lower()].empty

    @classmethod
    def get_all_values(cls, field):
        """Get all unique values for a field."""
        df = cls._read()
        if field not in df.columns:
            return []
        return df[field].dropna().unique().tolist()

    @classmethod
    def export_all(cls):
        """Export all records as list of dicts."""
        df = cls._read()
        return df.to_dict("records")

    @classmethod
    def import_records(cls, records, replace=False):
        """Import records. If replace=True, replaces all data."""
        fp = cls._ensure_file()
        lock = _get_lock(fp)
        with lock:
            if replace:
                df = pd.DataFrame(records)
            else:
                df = cls._read_unlocked(fp)
                new_rows = pd.DataFrame(records)
                df = pd.concat([df, new_rows], ignore_index=True)
            cls._write_unlocked(fp, df)
            return len(records)


