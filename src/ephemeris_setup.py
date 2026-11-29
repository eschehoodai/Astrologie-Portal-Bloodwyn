"""Download und Integritätsprüfung der offiziellen Swiss-Ephemeris-.se1-Tabellen und Zusatzdateien."""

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

AUX_EPHEMERIS_FILES: dict[str, tuple[str, int]] = {
    "seorbel.txt": ("https://raw.githubusercontent.com/aloistr/swisseph/master/ephe/seorbel.txt", 1500),
    "sefstars.txt": ("https://raw.githubusercontent.com/aloistr/swisseph/master/ephe/sefstars.txt", 20000),
}

_HTML_MARKERS = (b"<!doctype", b"<html", b"<head", b"<body", b"<?xml")


def _check_not_html_and_size(data_head: bytes, size_bytes: int, label: str, min_size: int = MIN_FILE_SIZE_BYTES) -> None:
    """Prüft Mindestgröße und stellt sicher, dass kein HTML-Fehlertext vorliegt."""
    if size_bytes <= min_size:
        raise ValueError(
            f"Ephemeriden-Datei {label} ist zu klein ({size_bytes} Bytes <= {min_size} Bytes)."
        )
    head_stripped = data_head.lstrip().lower()
    if head_stripped.startswith(b"<") or any(marker in head_stripped for marker in _HTML_MARKERS):
        raise ValueError(
            f"Ephemeriden-Datei {label} enthält HTML/XML-Text statt Swiss-Ephemeris-Daten."
        )


def validate_ephemeris_file(file_path: Path) -> int:
    """Validiert eine vorhandene .se1-Datei und gibt deren Größe in Bytes zurück."""
    if not file_path.is_file():
        raise FileNotFoundError(f"Ephemeriden-Datei fehlt: {file_path}")
    size_bytes = file_path.stat().st_size
    with file_path.open("rb") as fh:
        head = fh.read(512)
    _check_not_html_and_size(head, size_bytes, file_path.name, min_size=MIN_FILE_SIZE_BYTES)
    return size_bytes


def validate_aux_ephemeris_file(file_path: Path, min_size: int) -> int:
    """Validiert eine Zusatz-Ephemeriden-Textdatei (seorbel.txt, sefstars.txt)."""
    if not file_path.is_file():
        raise FileNotFoundError(f"Zusatz-Ephemeriden-Datei fehlt: {file_path}")
    size_bytes = file_path.stat().st_size
    with file_path.open("rb") as fh:
        head = fh.read(512)
    _check_not_html_and_size(head, size_bytes, file_path.name, min_size=min_size)
    return size_bytes


def _all_valid_in(directory: Path) -> bool:
    for filename in EPHEMERIS_FILES:
        try:
            validate_ephemeris_file(directory / filename)
        except (OSError, ValueError):
            return False
    return True


def _all_aux_valid_in(directory: Path) -> bool:
    for filename, (_url, min_size) in AUX_EPHEMERIS_FILES.items():
        try:
            validate_aux_ephemeris_file(directory / filename, min_size)
        except (OSError, ValueError):
            return False
    return True


def _download_checked(url: str, filename: str, min_size: int, timeout: int) -> bytes:
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    content_type = response.headers.get("Content-Type", "").lower()
    if "text/html" in content_type:
        raise ValueError(f"Unerwarteter Content-Type '{content_type}' beim Download von {url}.")
    payload = response.content
    _check_not_html_and_size(payload[:512], len(payload), filename, min_size=min_size)
    return payload


def _atomic_write_with_fallback(dest_path: Path, payload: bytes) -> Path:
    try:
        tmp_path = dest_path.with_suffix(dest_path.suffix + ".tmp")
        tmp_path.write_bytes(payload)
        tmp_path.replace(dest_path)
        return dest_path
    except OSError:
        fallback_dir = Path(tempfile.gettempdir()) / "horoskop_ephe"
        fallback_dir.mkdir(parents=True, exist_ok=True)
        fb_dest = fallback_dir / dest_path.name
        tmp_path = fb_dest.with_suffix(fb_dest.suffix + ".tmp")
        tmp_path.write_bytes(payload)
        tmp_path.replace(fb_dest)
        return fb_dest


def ensure_ephemeris_files(
    ephe_dir: str | Path = DEFAULT_EPHE_DIR,
    force: bool = False,
    timeout: int = 60,
) -> dict[str, Path]:
    """Lädt fehlende oder ungültige .se1-Dateien in `ephe_dir` herunter (mit Read-Only-Fallback auf /tmp)."""
    target_dir = Path(ephe_dir)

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
        payload = _download_checked(url, filename, MIN_FILE_SIZE_BYTES, timeout)
        dest_path = _atomic_write_with_fallback(dest_path, payload)
        validate_ephemeris_file(dest_path)
        result_paths[filename] = dest_path

    return result_paths


def ensure_aux_ephemeris_files(
    ephe_dir: str | Path = DEFAULT_EPHE_DIR,
    force: bool = False,
    timeout: int = 60,
) -> dict[str, Path]:
    """Lädt fehlende oder ungültige Zusatzdateien (seorbel.txt, sefstars.txt) herunter."""
    target_dir = Path(ephe_dir)

    if not force and _all_aux_valid_in(target_dir):
        return {filename: target_dir / filename for filename in AUX_EPHEMERIS_FILES}

    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        target_dir = Path(tempfile.gettempdir()) / "horoskop_ephe"
        target_dir.mkdir(parents=True, exist_ok=True)

    result_paths: dict[str, Path] = {}
    for filename, (url, min_size) in AUX_EPHEMERIS_FILES.items():
        dest_path = target_dir / filename
        if not force and dest_path.exists():
            try:
                validate_aux_ephemeris_file(dest_path, min_size)
                result_paths[filename] = dest_path
                continue
            except (OSError, ValueError):
                pass
        payload = _download_checked(url, filename, min_size, timeout)
        dest_path = _atomic_write_with_fallback(dest_path, payload)
        validate_aux_ephemeris_file(dest_path, min_size)
        result_paths[filename] = dest_path

    return result_paths


def ensure_all_ephemeris_files(
    ephe_dir: str | Path = DEFAULT_EPHE_DIR,
    force: bool = False,
    timeout: int = 60,
) -> dict[str, Path]:
    """Stellt sowohl .se1-Tabellen als auch Zusatzdateien (seorbel.txt, sefstars.txt) bereit."""
    base = ensure_ephemeris_files(ephe_dir, force=force, timeout=timeout)
    aux = ensure_aux_ephemeris_files(ephe_dir, force=force, timeout=timeout)
    return {**base, **aux}


if __name__ == "__main__":
    paths = ensure_all_ephemeris_files(DEFAULT_EPHE_DIR)
    print(f"Ephemeriden-Verzeichnis bereit: {DEFAULT_EPHE_DIR}")
    for name, path in paths.items():
        size_kb = path.stat().st_size / 1024.0
        print(f"  - {name}: {size_kb:.1f} KB ({path})")
