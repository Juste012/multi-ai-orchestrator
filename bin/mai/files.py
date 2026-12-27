import base64
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

from .errors import OrchestratorError

IMAGES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
          ".webp": "image/webp", ".gif": "image/gif"}
TEXT = {".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".c", ".h", ".cpp",
        ".rs", ".go", ".php", ".rb", ".sh", ".sql", ".html", ".css", ".json", ".csv",
        ".yaml", ".yml", ".toml", ".xml", ".log"}
SENSITIVE = re.compile(r"(^\.env|^id_(rsa|ed25519|ecdsa)|\.pem$|\.key$|\.p12$|^credentials|^\.netrc$)", re.I)
MAX_BYTES = 10 * 1024 * 1024
MAX_TEXT_CHARS = 200_000


def load(path: str, native_pdf: bool) -> tuple[str, dict | None]:
    """Return (text to inline, native attachment or None)."""
    file = Path(path).expanduser().resolve()
    if not file.is_file():
        raise OrchestratorError(f"file not found: {path}", "file")
    if SENSITIVE.search(file.name):
        raise OrchestratorError(f"refusing to send a probable secret file: {file.name}", "file")
    if file.stat().st_size > MAX_BYTES:
        raise OrchestratorError(f"file larger than 10 MB: {file.name}", "file")
    ext = file.suffix.lower()
    if ext in IMAGES or (ext == ".pdf" and native_pdf):
        kind = "pdf" if ext == ".pdf" else "image"
        return "", {"type": kind, "mime": IMAGES.get(ext, "application/pdf"),
                    "data": base64.b64encode(file.read_bytes()).decode()}
    if ext == ".pdf":
        if not shutil.which("pdftotext"):
            raise OrchestratorError("PDF needs pdftotext, or use anthropic/gemini only", "unsupported")
        done = subprocess.run(["pdftotext", "-layout", str(file), "-"],
                              capture_output=True, text=True, timeout=60)
        text = done.stdout
    elif ext == ".docx":
        try:
            with zipfile.ZipFile(file) as archive:
                info = archive.getinfo("word/document.xml")
                if info.file_size > MAX_BYTES:
                    raise OrchestratorError("DOCX too large", "file")
                xml = archive.read(info).decode("utf-8", "replace")
        except (zipfile.BadZipFile, KeyError):
            raise OrchestratorError("invalid DOCX", "file") from None
        text = re.sub(r"<[^>]+>", "", xml.replace("</w:p>", "\n"))
    elif ext in TEXT:
        text = file.read_text(encoding="utf-8", errors="replace")
    else:
        raise OrchestratorError(f"unsupported file type: {ext or file.name}", "unsupported")
    if not text.strip():
        raise OrchestratorError(f"no text could be extracted from {file.name}", "file")
    if len(text) > MAX_TEXT_CHARS:
        raise OrchestratorError(f"text too long ({len(text)} chars): split the file", "file")
    return f"\n\n<file name=\"{file.name}\">\n{text}\n</file>", None
