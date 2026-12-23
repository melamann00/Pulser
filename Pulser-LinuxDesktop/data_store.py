import csv
import os
import shutil
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional

def _stable_data_dir() -> Path:
    if sys.platform == "win32":
        base = os.getenv("APPDATA") or str(Path.home())
    elif sys.platform == "darwin":
        base = str(Path.home() / "Library" / "Application Support")
    else:
        base = os.getenv("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    data_dir = Path(base) / "HealthTracker"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir

def _migrate_legacy_csv(new_path: Path) -> None:
    if new_path.exists():
        return
    legacy_path = Path(os.path.dirname(os.path.abspath(__file__))) / "health_data.csv"
    if legacy_path.exists() and legacy_path.resolve() != new_path.resolve():
        try:
            shutil.copy2(legacy_path, new_path)
        except OSError:
            pass

FIELDNAMES = ["id", "timestamp", "systolic", "diastolic", "pulse"]
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M"

def _backup(path: Path) -> None:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    shutil.copy2(path, path.with_name(f"{path.name}.{stamp}.bak"))

def _read_rows(path):
    """Zwraca (nagłówek, wiersze); obsługuje przecinki i średniki."""
    with open(path, "r", newline="", encoding="utf-8-sig", errors="replace") as f:
        first = f.readline()
        f.seek(0)
        delimiter = ";" if first.count(";") > first.count(",") else ","
        reader = csv.DictReader(f, delimiter=delimiter)
        rows = list(reader)
        return reader.fieldnames, rows

def _write_rows(path, rows) -> None:
    """Zapis atomowy: najpierw plik tymczasowy, potem podmiana."""
    tmp = f"{path}.tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)

def _migrate_schema(path: Path) -> None:
    if not path.exists() or path.stat().st_size == 0:
        return
    fields, rows = _read_rows(path)
    with open(path, "rb") as f:
        header = f.readline().decode("utf-8", errors="replace").strip()
    if header == ",".join(FIELDNAMES) and all(r.get("id") for r in rows):
        return
    _backup(path)
    if not fields or not {"timestamp", "pulse"} <= set(fields):
        # Nieznany format: kopia została, zaczynamy nowy plik.
        _write_rows(path, [])
        return
    for row in rows:
        row["id"] = row.get("id") or uuid.uuid4().hex
    _write_rows(path, rows)

DATA_FILE = str(_stable_data_dir() / "health_data.csv")
_migrate_legacy_csv(Path(DATA_FILE))
_migrate_schema(Path(DATA_FILE))

def _parse_timestamp(value: str) -> datetime:
    for fmt in (TIMESTAMP_FORMAT, "%Y-%m-%d %H:%M:%S", "%d.%m.%Y %H:%M", "%d.%m.%Y %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass
    raise ValueError(value)

def _parse_optional_int(value) -> Optional[int]:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None

@dataclass
class Reading:
    timestamp: datetime
    systolic: Optional[int]
    diastolic: Optional[int]
    pulse: int
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    def to_row(self) -> dict:
        return {
            "id": self.id,
            "timestamp": self.timestamp.strftime(TIMESTAMP_FORMAT),
            "systolic": "" if self.systolic is None else self.systolic,
            "diastolic": "" if self.diastolic is None else self.diastolic,
            "pulse": self.pulse,
        }
def ensure_data_file() -> None:
    if not os.path.exists(DATA_FILE) or os.path.getsize(DATA_FILE) == 0:
        _write_rows(DATA_FILE, [])

def load_readings() -> List[Reading]:
    ensure_data_file()
    readings: List[Reading] = []
    _migrate_schema(Path(DATA_FILE))  # plik mógł zostać zmieniony w trakcie działania
    for row in _read_rows(DATA_FILE)[1]:
        try:
            readings.append(
                Reading(
                    timestamp=_parse_timestamp(row["timestamp"]),
                    systolic=_parse_optional_int(row.get("systolic")),
                    diastolic=_parse_optional_int(row.get("diastolic")),
                    pulse=int(row["pulse"]),
                    id=row.get("id") or uuid.uuid4().hex,
                )
            )
        except (ValueError, KeyError, TypeError):
            continue
    readings.sort(key=lambda r: r.timestamp)
    return readings
def add_reading(reading: Reading) -> None:
    ensure_data_file()
    _migrate_schema(Path(DATA_FILE))
    rows = _read_rows(DATA_FILE)[1]
    _write_rows(DATA_FILE, rows + [reading.to_row()])

def delete_reading(reading_id: str) -> None:
    # Filtrujemy surowe wiersze, więc błędne wpisy zostają w pliku.
    rows = _read_rows(DATA_FILE)[1]
    _write_rows(DATA_FILE, [r for r in rows if r.get("id") != reading_id])
