#!/usr/bin/env python3
import argparse
import json
import os
import re
from pathlib import Path
from urllib.parse import quote
import requests


def env_file(path=".env"):
    values = {}
    p = Path(path)
    if p.exists():
        for raw in p.read_text(encoding="utf-8").splitlines():
            if "=" in raw and not raw.lstrip().startswith("#"):
                key, value = raw.split("=", 1)
                values[key.strip()] = value.strip().strip("\"'")
    return values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    config = env_file()
    url = os.getenv("SUPABASE_URL", config.get("SUPABASE_URL"))
    service_key = os.getenv("SUPABASE_SERVICE_KEY", config.get("SUPABASE_SERVICE_KEY"))
    if not args.dry_run and (not url or not service_key):
        raise SystemExit("Set SUPABASE_URL and SUPABASE_SERVICE_KEY")

    questions = json.loads((Path(args.data) / "questions.json").read_text(encoding="utf-8"))
    keep_re = re.compile(r"(all|none|both|neither).*(above|these)|\b[A-E]\s*(and|&)\s*[A-E]\b", re.I)
    rows = []
    for q in questions:
        options = [{"t": o["t"], "c": bool(o["c"])} for o in q["options"]]
        rows.append({
            "qnum": q["qnum"], "text": q["text"], "options": options,
            "explanation": "", "exam": q.get("exam", "unsure"), "priority": q.get("priority", 2),
            "needs_image": bool(q.get("images")), "verified": bool(q.get("verified")),
            "keep_order": any(keep_re.search(o["t"]) for o in options),
            "qtype": q["type"], "answer_text": q.get("answer_text", ""),
            "answer_letters": q.get("answer_letters", ""),
            "votes": q.get("votes", {}), "flags": q.get("flags", []),
            "images": q.get("images", [])
        })

    if args.dry_run:
        print(f"Dry run: would upsert {len(rows)} questions and {sum(len(r['images']) for r in rows)} images")
        return

    headers = {"apikey": service_key, "Authorization": f"Bearer {service_key}", "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates,return=minimal"}
    response = requests.post(f"{url}/rest/v1/questions?on_conflict=qnum", headers=headers, json=rows)
    if not response.ok:
        raise SystemExit(f"Question upload failed: {response.status_code} {response.text}")

    image_count = 0
    image_dir = Path(args.data) / "images_webp"
    for q in questions:
        image_names = []
        for k, image in enumerate(q.get("images", []), 1):
            role = image.get("role", "question") if isinstance(image, dict) else "question"
            source = image_dir / (image.get("path") if isinstance(image, dict) else image)
            if not source.exists():
                continue
            name = f"q{q['qnum']}-{k}.webp"
            image_names.append({"path": name, "role": role})
            with source.open("rb") as f:
                upload_headers = {
                    "apikey": service_key,
                    "Authorization": f"Bearer {service_key}",
                    "Content-Type": "image/webp",
                    "x-upsert": "true"
                }
                upload = requests.post(f"{url}/storage/v1/object/question-images/{quote(name)}", headers=upload_headers, data=f)
            if not upload.ok:
                raise SystemExit(f"Image upload failed: {name}: {upload.status_code} {upload.text}")
            image_count += 1
        if image_names:
            update_headers = {"apikey": service_key, "Authorization": f"Bearer {service_key}", "Content-Type": "application/json"}
            update = requests.patch(f"{url}/rest/v1/questions?qnum=eq.{q['qnum']}", headers=update_headers, json={"images": image_names})
            if not update.ok:
                raise SystemExit(f"Image path update failed: q{q['qnum']}: {update.status_code} {update.text}")
    print(f"Upserted {len(rows)} questions; uploaded {image_count} images")


if __name__ == "__main__":
    main()
