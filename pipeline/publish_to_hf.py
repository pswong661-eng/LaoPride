"""One-command publisher for uploading hf_release/SounadaConcept to Hugging Face Hub."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RELEASE_DIR = ROOT / "hf_release" / "SounadaConcept"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Publish SounadaConcept dataset to Hugging Face Hub")
    parser.add_argument("--repo-id", type=str, required=True, help="Target HF dataset repo ID, e.g. username/SounadaConcept")
    parser.add_argument("--release-dir", type=Path, default=DEFAULT_RELEASE_DIR)
    parser.add_argument("--private", action="store_true", help="Create as private dataset repo")
    parser.add_argument(
        "--delete-patterns",
        nargs="*",
        default=None,
        help="Optional glob patterns to delete from the remote HF repo during upload",
    )
    args = parser.parse_args(argv)

    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    if not token:
        print("ERROR: Set HF_TOKEN environment variable with a Hugging Face write token first.", file=sys.stderr)
        return 1

    try:
        from huggingface_hub import HfApi
    except ImportError:
        print("ERROR: Install huggingface_hub first: pip install huggingface_hub", file=sys.stderr)
        return 1

    if not (args.release_dir / "README.md").exists():
        print(f"ERROR: Release directory {args.release_dir} not built yet. Run: python3 -m pipeline.build_hf_release", file=sys.stderr)
        return 1

    api = HfApi(token=token)
    api.create_repo(repo_id=args.repo_id, repo_type="dataset", private=args.private, exist_ok=True)
    api.upload_folder(
        folder_path=str(args.release_dir),
        repo_id=args.repo_id,
        repo_type="dataset",
        delete_patterns=args.delete_patterns,
        commit_message="Update SounadaConcept release (strict license separation)",
    )
    print(f"Published successfully: https://huggingface.co/datasets/{args.repo_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
