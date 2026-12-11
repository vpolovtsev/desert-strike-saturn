"""Summarize recorded OMP usage without exposing prompts or counting worker rollups twice."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


FIELDS = ("input", "output", "cacheRead", "cacheWrite", "totalTokens")


def session_files(paths: list[Path], include_workers: bool) -> list[Path]:
    files = set()
    for path in paths:
        path = path.resolve(strict=True)
        if not path.is_file():
            raise ValueError(f"expected a session JSONL file: {path}")
        files.add(path)
        if include_workers:
            worker_dir = path.with_suffix("")
            if worker_dir.is_dir():
                files.update(worker_dir.rglob("*.jsonl"))
    return sorted(files)


def summarize(paths: list[Path], include_workers: bool = False) -> dict:
    models = {}
    sessions = []
    incomplete_tails = []
    for path in session_files(paths, include_workers):
        with path.open(encoding="utf-8-sig") as stream:
            header = {}
            header_line = 0
            for header_line, line in enumerate(stream, 1):
                try:
                    header = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"invalid session header: {path}:{header_line}") from exc
                # OMP may prepend the mutable title before its session header.
                if header.get("type") != "title":
                    break
            # changes.jsonl and other task artifacts are not model sessions.
            if header.get("type") != "session":
                continue
            sessions.append(str(path))
            seen_ids = set()
            for number, line in enumerate(stream, header_line + 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    if not line.endswith("\n") and stream.read(1) == "":
                        incomplete_tails.append(str(path))
                        break
                    raise ValueError(f"malformed JSONL at {path}:{number}") from exc
                identity = row.get("id")
                if identity and identity in seen_ids:
                    continue
                if identity:
                    seen_ids.add(identity)
                if row.get("type") == "message" and row.get("message", {}).get("role") == "assistant":
                    message = row["message"]
                    purpose = "assistant"
                elif row.get("type") == "model_usage":
                    message = row
                    purpose = row.get("purpose", "maintenance")
                else:
                    continue
                usage = message.get("usage")
                if not usage:
                    continue
                provider = message.get("provider", "unknown")
                model = message.get("model", "unknown")
                selector = model if model.startswith(provider + "/") else f"{provider}/{model}"
                bucket = models.setdefault(selector, {"requests": 0, **dict.fromkeys(FIELDS, 0),
                                                     "recorded_cost_usd": 0.0, "purposes": {}})
                bucket["requests"] += 1
                bucket["purposes"][purpose] = bucket["purposes"].get(purpose, 0) + 1
                for field in FIELDS:
                    bucket[field] += usage.get(field, 0) or 0
                cost = usage.get("cost", {})
                if isinstance(cost, dict):
                    bucket["recorded_cost_usd"] += cost.get("total", 0) or 0
    if not sessions:
        raise ValueError("no OMP session headers found")
    for bucket in models.values():
        bucket["recorded_cost_usd"] = round(bucket["recorded_cost_usd"], 8)
    return {"sessions": sessions, "models": models, "incomplete_live_tails": incomplete_tails,
            "note": "Recorded model cost is not an invoice. Includes assistant and separately recorded maintenance requests; no percentage savings inferred."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sessions", nargs="+", type=Path)
    parser.add_argument("--include-workers", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = summarize(args.sessions, args.include_workers)
        text = json.dumps(report, indent=2)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0
    except (OSError, ValueError) as exc:
        parser.exit(1, f"usage: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
