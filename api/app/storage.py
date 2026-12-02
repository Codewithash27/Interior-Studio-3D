"""Saving uploaded files to local storage with type and size checks."""
import re
from pathlib import Path

from fastapi import HTTPException, UploadFile

from . import config

CHUNK = 1024 * 1024

# extension -> file type (inputs from designers)
INPUT_TYPES = {
    ".dxf": "drawing", ".pdf": "pdf", ".jpg": "image", ".jpeg": "image", ".png": "image",
    ".xlsx": "furniture", ".csv": "furniture",  # furniture list
}
# extension -> file type (outputs uploaded by the admin)
OUTPUT_TYPES = {".png": "render", ".glb": "model", ".blend": "project", ".fbx": "fbx"}
# fixed file names for single outputs
OUTPUT_NAMES = {"model": "model.glb", "project": "project.blend", "fbx": "model.fbx"}


def _looks_valid(ext: str, head: bytes) -> bool:
    """Check the first bytes of a file match its extension."""
    if ext == ".pdf":
        return head.startswith(b"%PDF")
    if ext == ".png":
        return head.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in (".jpg", ".jpeg"):
        return head.startswith(b"\xff\xd8\xff")
    if ext == ".glb":
        return head.startswith(b"glTF\x02\x00\x00\x00")  # binary glTF, version 2
    if ext == ".blend":
        # plain, or compressed as newer versions save it (zstd or gzip)
        return head.startswith((b"BLENDER", b"\x28\xb5\x2f\xfd", b"\x1f\x8b"))
    if ext == ".fbx":
        return head.startswith(b"Kaydara FBX Binary") or b"FBXHeaderExtension" in head
    if ext == ".xlsx":
        return head.startswith(b"PK\x03\x04")  # Excel files are zip files
    if ext == ".csv":
        return b"\x00" not in head and bool(head.strip())  # plain text
    if ext == ".dxf":
        return head.startswith(b"AutoCAD Binary DXF") or b"SECTION" in head[:200]
    return False


def safe_name(name: str) -> str:
    """Keep only a plain file name with safe characters."""
    name = Path(name or "file").name
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip(" .")
    return name[:120] or "file"


def unique_path(folder: Path, name: str) -> Path:
    path = folder / name
    stem, suffix, n = path.stem, path.suffix, 1
    while path.exists():
        path = folder / f"{stem}_{n}{suffix}"
        n += 1
    return path


def file_type(upload: UploadFile, types: dict) -> tuple[str, str]:
    ext = Path(upload.filename or "").suffix.lower()
    if ext not in types:
        allowed = ", ".join(sorted(types))
        raise HTTPException(415, f"{upload.filename}: file type not allowed. Use {allowed}.")
    return ext, types[ext]


async def save(upload: UploadFile, dest: Path, ext: str) -> int:
    """Stream an upload to dest. Checks size and file signature. Returns size."""
    max_bytes = config.MAX_UPLOAD_MB * 1024 * 1024
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    size = 0
    try:
        with tmp.open("wb") as out:
            first = True
            while chunk := await upload.read(CHUNK):
                if first and not _looks_valid(ext, chunk[:512]):
                    raise HTTPException(415, f"{upload.filename}: the file content does not match its type.")
                first = False
                size += len(chunk)
                if size > max_bytes:
                    raise HTTPException(413, f"{upload.filename}: file is larger than {config.MAX_UPLOAD_MB} MB.")
                out.write(chunk)
        if size == 0:
            raise HTTPException(400, f"{upload.filename}: file is empty.")
        tmp.replace(dest)
        return size
    finally:
        tmp.unlink(missing_ok=True)


def job_dir(job_id: int, kind: str) -> Path:
    return config.STORAGE_DIR / "jobs" / str(job_id) / kind


def abs_path(rel: str) -> Path:
    """Turn a stored relative path into a full path inside storage."""
    path = (config.STORAGE_DIR / rel).resolve()
    if not path.is_relative_to(config.STORAGE_DIR.resolve()):
        raise HTTPException(404, "File not found.")
    return path


def rel_path(path: Path) -> str:
    return path.resolve().relative_to(config.STORAGE_DIR.resolve()).as_posix()
