"""Download a revision-pinned TelecomTS snapshot and build a provenance manifest.

The full upstream dataset is large. This script keeps it out of Git and streams
source files into one JSONL file while hashing each source and the combined file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from telecomts_benchmark import DATASET_ID, DATASET_LICENSE, validate_hub_revision


def _hash_and_size(path: Path, chunk_size: int = 1024 * 1024) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def combine_jsonl_files(source_files: list[Path], output_file: Path) -> dict:
    """Concatenate sorted JSONL source files without loading them into memory."""
    sources = sorted((Path(p) for p in source_files), key=lambda p: p.as_posix())
    if not sources:
        raise ValueError("No chunked.jsonl source files were found in the pinned snapshot")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    combined_hash = hashlib.sha256()
    combined_bytes = 0
    source_manifest = []
    common_root = Path(os.path.commonpath([str(p.parent) for p in sources]))
    with output_file.open("wb") as output:
        for source in sources:
            source_hash, source_bytes = _hash_and_size(source)
            source_manifest.append({
                "path": source.relative_to(common_root).as_posix(), "bytes": source_bytes, "sha256": source_hash,
            })
            last_byte = None
            with source.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    output.write(chunk)
                    combined_hash.update(chunk)
                    combined_bytes += len(chunk)
                    last_byte = chunk[-1:]
            if source_bytes and last_byte not in (b"\n", b"\r"):
                output.write(b"\\n")
                combined_hash.update(b"\\n")
                combined_bytes += 1
    return {
        "source_files": source_manifest,
        "source_file_count": len(source_manifest),
        "combined_file_bytes": combined_bytes,
        "combined_file_sha256": combined_hash.hexdigest(),
    }


def download_snapshot(revision: str, output_dir: Path) -> dict:
    revision = validate_hub_revision(revision)
    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:
        raise RuntimeError("Install the optional downloader dependency: python -m pip install huggingface_hub") from exc
    snapshot_path = Path(snapshot_download(
        repo_id=DATASET_ID,
        repo_type="dataset",
        revision=revision,
        allow_patterns=["**/chunked.jsonl"],
    ))
    source_files = sorted(snapshot_path.rglob("chunked.jsonl"))
    output_dir.mkdir(parents=True, exist_ok=True)
    data_path = output_dir / "telecomts.jsonl"
    manifest = combine_jsonl_files(source_files, data_path)
    manifest.update({
        "dataset": DATASET_ID,
        "declared_license": DATASET_LICENSE,
        "dataset_revision": revision,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "output_file": data_path.name,
        "warning": "Dataset card declares MIT; independently verify the license and contents at this exact revision before redistribution or commercial use.",
    })
    manifest_path = output_dir / "download_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {"data_path": str(data_path), "manifest_path": str(manifest_path), **manifest}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-revision", required=True, help="Full immutable 40-character Hugging Face commit SHA")
    parser.add_argument("--output-dir", type=Path, default=Path("data/telecomts"))
    args = parser.parse_args()
    try:
        result = download_snapshot(args.dataset_revision, args.output_dir)
    except (ValueError, RuntimeError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
