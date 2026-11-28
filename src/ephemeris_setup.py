"""Download und Integritätsprüfung der offiziellen Swiss-Ephemeris-.se1-Tabellen."""

from __future__ import annotations

from pathlib import Path
import tempfile
import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EPHE_DIR = PROJECT_ROOT / "ephe"
MIN_FILE_SIZE_BYTES = 100 * 1024  # 100 KB

EPHEMERIS_FILES: dict[str, str] = {
    "sepl_18.se1": "https://raw.githubusercontent.com/aloistr/swisseph/master/ephe/sepl_18.se1",
    "semo_18.se1": "https://raw.githubusercontent.com/aloistr/swisseph/master/ephe/semo_18.se1",
    "seas_18.se1": "https://raw.githubusercontent.com/aloistr/swisseph/master/ephe/seas_18.se1",
}

_HTML_MARKERS = (b"<!doctype", b"<html", b"<head", b"<body", b"<?xml")


def _check_not_html_and_size(data_head: bytes, size_bytes: int, label: str) -> None:
    """Prüft Mindestgröße (> 100 KB) und stellt sicher, dass kein HTML-Fehlertext vorliegt."""
    if size_bytes <= MIN_FILE_SIZE_BYTES:
        raise ValueError(
            f"Ephemeriden-Datei {label} ist zu klein ({size_bytes} Bytes <= {MIN_FILE_SIZE_BYTES} Bytes)."
        )
    head_stripped = data_head.lstrip().lower()
    if head_stripped.startswith(b"<") or any(marker in head_stripped for marker in _HTML_MARKERS):
        raise ValueError(
            f"Ephemeriden-Datei {label} enthält HTML/XML-Text statt binärer Swiss-Ephemeris-Daten."
        )


def validate_ephemeris_file(file_path: Path) -> int:
    """Validiert eine vorhandene .se1-Datei und gibt deren Größe in Bytes zurück."""
    if not file_path.is_file():
        raise FileNotFoundError(f"Ephemeriden-Datei fehlt: {file_path}")
    size_bytes = file_path.stat().st_size
    with file_path.open("rb") as fh:
        head = fh.read(512)
    _check_not_html_and_size(head, size_bytes, file_path.name)
    return size_bytes


def _all_valid_in(directory: Path) -> bool:
    for filename in EPHEMERIS_FILES:
        try:
            validate_ephemeris_file(directory / filename)
        except (OSError, ValueError):
            return False
    return True


def ensure_ephemeris_files(
    ephe_dir: str | Path = DEFAULT_EPHE_DIR,
    force: bool = False,
    timeout: int = 60,
) -> dict[str, Path]:
    """Lädt fehlende oder ungültige .se1-Dateien in `ephe_dir` herunter (mit Read-Only-Fallback auf /tmp)."""
    target_dir = Path(ephe_dir)

    # Auf schreibgeschützten Serverless-Dateisystemen (z. B. Vercel) direkt zurückgeben, wenn vorhanden
    if not force and _all_valid_in(target_dir):
        return {filename: target_dir / filename for filename in EPHEMERIS_FILES}

    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        target_dir = Path(tempfile.gettempdir()) / "horoskop_ephe"
        target_dir.mkdir(parents=True, exist_ok=True)

    result_paths: dict[str, Path] = {}

    for filename, url in EPHEMERIS_FILES.items():
        dest_path = target_dir / filename
        if not force and dest_path.exists():
            try:
                validate_ephemeris_file(dest_path)
                result_paths[filename] = dest_path
                continue
            except (OSError, ValueError):
                pass

        response = requests.get(url, timeout=timeout)
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "").lower()
        if "text/html" in content_type:
            raise ValueError(
                f"Unerwarteter Content-Type '{content_type}' beim Download von {url}."
            )

        payload = response.content
        _check_not_html_and_size(payload[:512], len(payload), filename)

        try:
            tmp_path = dest_path.with_suffix(".se1.tmp")
            tmp_path.write_bytes(payload)
            tmp_path.replace(dest_path)
        except OSError:
            fallback_dir = Path(tempfile.gettempdir()) / "horoskop_ephe"
            fallback_dir.mkdir(parents=True, exist_ok=True)
            dest_path = fallback_dir / filename
            tmp_path = dest_path.with_suffix(".se1.tmp")
            tmp_path.write_bytes(payload)
            tmp_path.replace(dest_path)

        validate_ephemeris_file(dest_path)
        result_paths[filename] = dest_path

    return result_paths


if __name__ == "__main__":
    paths = ensure_ephemeris_files(DEFAULT_EPHE_DIR)
    print(f"Ephemeriden-Verzeichnis bereit: {DEFAULT_EPHE_DIR}")
    for name, path in paths.items():
        size_kb = path.stat().st_size / 1024.0
        print(f"  - {name}: {size_kb:.1f} KB ({path})")
