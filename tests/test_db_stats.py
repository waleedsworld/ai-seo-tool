"""Regression tests for utils.csv_helpers.get_db_stats.

Covers two failure modes that previously 500'd or miscounted:
  1. CSV fields containing newlines (e.g. blog HTML) inflated the record count
     because stats counted physical lines instead of CSV rows.
  2. macOS AppleDouble companions (``._name.csv``) on exFAT/SMB volumes are not
     valid UTF-8 and raised UnicodeDecodeError.
"""
import os

from config import Config
from utils import csv_helpers


def _write(tmp_dir, name, data):
    with open(os.path.join(tmp_dir, name), "wb") as fh:
        fh.write(data)


def test_multiline_fields_counted_as_single_records(tmp_path, monkeypatch):
    monkeypatch.setattr(Config, "CSV_DB_PATH", str(tmp_path))
    # 2 records; the second field spans two physical lines.
    content = (
        'id,title,body\r\n'
        '1,First,"line one\nline two"\r\n'
        '2,Second,"a\nb\nc"\r\n'
    )
    _write(tmp_path, "blogs.csv", content.encode("utf-8"))
    stats = csv_helpers.get_db_stats()
    assert stats["blogs.csv"]["records"] == 2


def test_appledouble_companion_is_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr(Config, "CSV_DB_PATH", str(tmp_path))
    _write(tmp_path, "brands.csv", b"id,name\r\n1,Acme\r\n")
    # Non-UTF-8 hidden companion that used to crash the reader.
    _write(tmp_path, "._brands.csv", b"\x00\xb0\xff\xfe garbage")
    stats = csv_helpers.get_db_stats()
    assert stats["brands.csv"]["records"] == 1
    assert "._brands.csv" not in stats
