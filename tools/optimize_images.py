#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
from PIL import Image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("images_dir")
    parser.add_argument("questions_json")
    args = parser.parse_args()

    source = Path(args.images_dir)
    out = source.parent / "images_webp"
    out.mkdir(parents=True, exist_ok=True)
    total = 0
    with open(args.questions_json, "r", encoding="utf-8") as f:
        questions = json.load(f)

    for question in questions:
        rewritten = []
        for image in question.get("images", []):
            path = image["path"] if isinstance(image, dict) else str(image)
            src = source / Path(path).name
            if not src.exists():
                continue
            dst = out / (src.stem + ".webp")
            with Image.open(src) as im:
                im.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
                im.save(dst, "WEBP", quality=82)
            rewritten.append({"path": dst.name, "role": image.get("role", "question") if isinstance(image, dict) else "question"})
            total += dst.stat().st_size
        question["images"] = rewritten

    with open(args.questions_json, "w", encoding="utf-8") as f:
        json.dump(questions, f, indent=1, ensure_ascii=False)
    print(f"{len(list(out.glob('*.webp')))} WebP images, {total / 1024 / 1024:.2f} MB")


if __name__ == "__main__":
    main()
