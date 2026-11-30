"""Validate a JSONL manifest and report basic dataset statistics."""
import argparse
import json
from collections import Counter
from pathlib import Path
import torch

def validate_manifest(path):
    root = Path(path).parent
    languages = Counter()
    total_frames = 0
    total_tokens = 0
    problems = []

    with open(path, "r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                video_path = root / row["video"]
                tokens = row["tokens"]
                if not video_path.exists():
                    raise FileNotFoundError(video_path)
                video = torch.load(video_path, map_location="cpu", weights_only=True)
                if video.ndim != 4:
                    raise ValueError(f"Expected T,C,H,W, got {tuple(video.shape)}")
                if not tokens:
                    raise ValueError("Transcript token list is empty")
                total_frames += video.shape[0]
                total_tokens += len(tokens)
                languages[row.get("language", "unspecified")] += 1
            except Exception as exc:
                problems.append(f"line {line_number}: {exc}")

    print(f"Languages: {dict(languages)}")
    print(f"Total frames: {total_frames}")
    print(f"Total target tokens: {total_tokens}")
    print(f"Invalid rows: {len(problems)}")
    for problem in problems[:30]:
        print(" -", problem)
    return not problems

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    args = parser.parse_args()
    if not validate_manifest(args.manifest):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
