"""General utility functions for diff handling, sanitization, and packaging."""

from __future__ import annotations

import os
import re
import stat
import tempfile
import zipfile
from pathlib import Path

PROTECTED_PATTERNS = (
    r"(^|/)tests?/",
    r"(^|/)testing/",
    r"(^|/)test_[^/]+\.py$",
    r"(^|/)[^/]+_test\.py$",
    r"(^|/)conftest\.py$",
    r"(^|/)pytest\.ini$",
    r"(^|/)pyproject\.toml$",
    r"(^|/)tox\.ini$",
    r"(^|/)setup\.cfg$",
    r"(^|/)\.pytest\.ini$",
    r"(^|/)sitecustomize\.py$",
    r"(^|/)usercustomize\.py$",
    r"(^|/)_swegemma_stubs\.py$",
)


def is_protected_path(filepath: str) -> bool:
    """Check if a file path is a protected test or runner configuration file."""
    norm = filepath.replace("\\", "/").strip().lstrip("/")
    for pat in PROTECTED_PATTERNS:
        if re.search(pat, norm, flags=re.IGNORECASE):
            return True
    return False


def strip_protected_files_from_patch(patch_text: str) -> str:
    """Filter common diff formats for local diagnostics. Use a sandbox to apply patches."""
    if not patch_text or not patch_text.strip():
        return ""

    chunks = re.split(r"(?=^(?:diff --git |--- (?:[a-zA-Z0-9_\-\.\/]+|\/dev\/null)))", patch_text, flags=re.MULTILINE)
    kept_chunks: list[str] = []

    for chunk in chunks:
        if not chunk.strip():
            continue
        header_match = re.search(r"^diff --git a/(.*?) b/(.*?)$", chunk, flags=re.MULTILINE)
        if header_match:
            path_a, path_b = header_match.group(1), header_match.group(2)
            if is_protected_path(path_a) or is_protected_path(path_b):
                continue
        else:
            unified_match = re.search(
                r"^---\s+(?:[a-zA-Z]/)?(.*?)(?:\t.*)?\n\+\+\+\s+(?:[a-zA-Z]/)?(.*?)(?:\t.*)?$",
                chunk,
                flags=re.MULTILINE,
            )
            if unified_match:
                path_a, path_b = unified_match.group(1), unified_match.group(2)
                if (path_a != "/dev/null" and is_protected_path(path_a)) or (
                    path_b != "/dev/null" and is_protected_path(path_b)
                ):
                    continue
        kept_chunks.append(chunk)

    return "".join(kept_chunks)


def count_patch_stats(patch_text: str) -> dict[str, int]:
    """Calculate lines added, deleted, and total files modified in a git patch."""
    added = 0
    deleted = 0
    git_diff_files = 0
    unified_files = 0

    for line in patch_text.splitlines():
        if line.startswith("diff --git "):
            git_diff_files += 1
        elif line.startswith("+++ ") and not line.startswith("+++ /dev/null"):
            unified_files += 1
        elif line.startswith("+") and not line.startswith("+++"):
            added += 1
        elif line.startswith("-") and not line.startswith("---"):
            deleted += 1

    files = git_diff_files if git_diff_files > 0 else unified_files

    return {
        "files_changed": files,
        "lines_added": added,
        "lines_deleted": deleted,
    }


def bundle_submission_zip(source_dir: Path, output_zip_path: Path) -> Path:
    """Archive regular submission files from a reviewed directory on Unix."""
    source = Path(source_dir)
    if source.is_symlink():
        raise ValueError("Submission source must be a real directory.")
    source = source.resolve(strict=True)
    output_zip_path = Path(output_zip_path)
    destination = output_zip_path.parent.resolve() / output_zip_path.name
    if destination.is_relative_to(source) or output_zip_path.is_symlink():
        raise ValueError("Place the output ZIP outside the source directory at a regular path.")
    output_zip_path.parent.mkdir(parents=True, exist_ok=True)

    root_configs = {"agent.yaml", "agent.yml", "root_agent.yaml", "root_agent.yml"}
    max_size = 3 * 1024**3
    total_bytes = 0
    has_root_config = False

    def raise_walk_error(error: OSError) -> None:
        raise error

    with tempfile.TemporaryDirectory(dir=destination.parent) as staging_dir:
        staged_zip = Path(staging_dir) / "submission.zip"
        with zipfile.ZipFile(staged_zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            source_fd = os.open(source, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                for root, dirs, files, directory_fd in os.fwalk(".", dir_fd=source_fd, onerror=raise_walk_error):
                    for name in dirs + files:
                        path = Path(root) / name
                        mode = os.stat(name, dir_fd=directory_fd, follow_symlinks=False).st_mode
                        if name.startswith(".") or "\\" in name or stat.S_ISLNK(mode):
                            raise ValueError(f"Hidden paths, backslashes and symlinks are excluded: {path}")
                        if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                            raise ValueError(f"Unsupported file type: {path}")

                    for name in files:
                        path = Path(root) / name
                        _validate_submission_member(path)
                        has_root_config |= path.parent == Path(".") and name in root_configs
                        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                        fd = os.open(name, flags, dir_fd=directory_fd)
                        with os.fdopen(fd, "rb") as member:
                            info = os.fstat(member.fileno())
                            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                                raise ValueError(f"Expected a regular file without aliases: {path}")
                            if total_bytes + info.st_size >= max_size:
                                raise ValueError("Unpacked submission must be smaller than 3 GiB.")
                            with archive.open(path.as_posix(), "w", force_zip64=info.st_size > zipfile.ZIP64_LIMIT) as entry:
                                while chunk := member.read(1024 * 1024):
                                    total_bytes += len(chunk)
                                    if total_bytes >= max_size:
                                        raise ValueError("Unpacked submission must be smaller than 3 GiB.")
                                    entry.write(chunk)
            finally:
                os.close(source_fd)

        if not has_root_config:
            raise FileNotFoundError("Missing root agent config such as agent.yaml.")
        os.replace(staged_zip, destination)

    return output_zip_path


def _validate_submission_member(path: Path) -> None:
    suffix = path.suffix.lower()
    if path.stem.lower() in {"credential", "credentials", "kaggle", "secret", "secrets", "id_rsa", "id_ed25519"}:
        raise ValueError(f"Potential credential file: {path}")
    if suffix in {".yaml", ".yml", ".md", ".txt"}:
        return
    if suffix == ".py" and path.parts[0] == "skills" and len(path.parts) > 1:
        return
    if len(path.parts) == 3 and path.parts[0] == "adapters":
        if path.name in {"adapter_config.json", "adapter_model.safetensors"}:
            return
    raise ValueError(f"Unsupported submission file: {path}")
