"""CSV utility helpers for backup, migration, etc."""

import os
import shutil
from datetime import datetime, timezone

from config import Config


def backup_csv(filename):
    """Create a backup of a CSV file."""
    src = os.path.join(Config.CSV_DB_PATH, filename)
    if not os.path.exists(src):
        return None
    backup_dir = os.path.join(Config.CSV_DB_PATH, "backups")
    os.makedirs(backup_dir, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dst = os.path.join(backup_dir, f"{filename}.{timestamp}.bak")
    shutil.copy2(src, dst)
    return dst


def backup_all():
    """Backup all CSV files."""
    backed_up = []
    for f in os.listdir(Config.CSV_DB_PATH):
        if f.endswith(".csv"):
            result = backup_csv(f)
            if result:
                backed_up.append(result)
    return backed_up


def get_db_stats():
    """Get statistics about the CSV database."""
    stats = {}
    csv_dir = Config.CSV_DB_PATH
    if not os.path.exists(csv_dir):
        return stats
    for f in os.listdir(csv_dir):
        if f.endswith(".csv"):
            filepath = os.path.join(csv_dir, f)
            size = os.path.getsize(filepath)
            with open(filepath, 'r') as fh:
                lines = sum(1 for _ in fh) - 1  # subtract header
            stats[f] = {
                "file": f,
                "size_bytes": size,
                "size_readable": _format_size(size),
                "records": max(0, lines),
            }
    return stats


def _format_size(size_bytes):
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


