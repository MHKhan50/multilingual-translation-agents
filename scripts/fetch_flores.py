"""Download the English and Urdu FLORES+ devtest sentences into data/flores_plus/.

FLORES+ (openlanguagedata/flores_plus, CC BY-SA 4.0) is gated on Hugging Face: accept its terms on the dataset
page first, then run this script and paste a Hugging Face read token when asked. The token is not stored.
The data stay on this computer and are not committed (see .gitignore).
"""

from __future__ import annotations

import getpass
import hashlib
import json
import os
from pathlib import Path

import pandas as pd
from huggingface_hub import HfApi, hf_hub_download

REPO = "openlanguagedata/flores_plus"
OUT = Path("data/flores_plus")


def main():
    token = os.environ.get("HF_TOKEN") or getpass.getpass("Hugging Face read token (input hidden): ").strip()
    files = HfApi(token=token).list_repo_files(REPO, repo_type="dataset")
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {"dataset": REPO, "licence": "CC BY-SA 4.0", "split": "devtest", "files": {}}
    for code in ("eng_Latn", "urd_Arab"):
        match = [f for f in files if f in (f"devtest/{code}.jsonl", f"devtest/{code}.parquet")]
        if len(match) != 1:
            raise SystemExit(f"Expected one devtest file for {code}, found {match}")
        path = hf_hub_download(REPO, match[0], repo_type="dataset", token=token)
        df = (pd.read_json(path, lines=True) if path.endswith(".jsonl") else pd.read_parquet(path)).sort_values("id")
        text = "\n".join(s.replace("\n", " ").strip() for s in df["text"]) + "\n"
        (OUT / f"devtest.{code}").write_text(text, encoding="utf-8")
        manifest["files"][code] = {
            "source_file": match[0],
            "rows": len(df),
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        }
        print(code, len(df), "sentences")
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
