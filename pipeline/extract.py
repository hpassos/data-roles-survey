"""Download the survey files once and verify them against the published checksums."""
import hashlib
import shutil
import urllib.request
from pathlib import Path

from pipeline.config import RAW_DIR, SOURCES


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(name: str, url: str, expected: str, dest_dir: Path = RAW_DIR) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / name
    if dest.exists() and sha256(dest) == expected:
        print(f"extract: {name} already present, checksum ok")
        return dest
    part = dest.with_suffix(dest.suffix + ".part")
    print(f"extract: downloading {name}")
    with urllib.request.urlopen(url) as resp, part.open("wb") as out:
        shutil.copyfileobj(resp, out)
    actual = sha256(part)
    if actual != expected:
        part.unlink()
        raise ValueError(f"{name}: checksum mismatch (got {actual}, expected {expected})")
    part.replace(dest)
    return dest


def run() -> None:
    for name, src in SOURCES.items():
        fetch(name, src["url"], src["sha256"])
