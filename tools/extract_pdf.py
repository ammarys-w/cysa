#!/usr/bin/env python3
"""Parse an ExamTopics-style PDF export into questions.json + extracted images.
Usage: python tools/extract_pdf.py Exam_Q_As.pdf data
"""
import json
import os
import re
import sys
from collections import Counter

import fitz

pdf_path, out = sys.argv[1], sys.argv[2]
os.makedirs(out + "/images", exist_ok=True)
doc = fitz.open(pdf_path)
pages = [p.get_text("text") for p in doc]
stream = "".join(f"\n@@PAGE {i}@@\n{t}" for i, t in enumerate(pages))
parts = re.split(r"\n\s*Question #(\d+)\s*\n", stream)
questions, report = [], []

def letters(s):
    return re.fullmatch(r"[A-H]+", s.strip()) is not None

for i in range(1, len(parts), 2):
    n, topic, body = int(parts[i]), 1, parts[i + 1]
    page_hits = [int(x) for x in re.findall(r"@@PAGE (\d+)@@", body)]
    body = re.sub(r"@@PAGE \d+@@\n?", "", body)
    body = re.sub(r"(?m)^\s*Topic \d+( - Exam [A-Z])?\s*$\n?", "", body)
    head, _, tail = body.partition("Correct Answer:")
    ans_raw, _, votes_raw = tail.partition("Community vote distribution")
    lines = [l.strip() for l in head.splitlines()]
    text_lines, options = [], []
    for line in lines:
        if not line:
            continue
        match = re.match(r"^([A-H])\.\s*(.*)$", line)
        if match and (len(options) or match.group(1) == "A"):
            options.append({"key": match.group(1), "t": match.group(2)})
        elif options:
            options[-1]["t"] += " " + line
        else:
            text_lines.append(line)
    ans = " ".join(ans_raw.split())
    votes = {k: int(v) for k, v in re.findall(r"\b([A-H]{1,6})\s*\((\d+)%\)", votes_raw)}
    flags = []
    if letters(ans.replace(" ", "")) and len(options) >= 2:
        correct = sorted(set(ans.replace(" ", "")))
        qtype = "multi" if len(correct) > 1 else "mcq"
        for option in options:
            option["c"] = option["key"] in correct
        if any(c not in [o["key"] for o in options] for c in correct):
            flags.append("answer-letter-not-in-options")
    else:
        correct, qtype = [], "scenario"
        flags.append("scenario-or-image-options")
    top = max(votes, key=votes.get) if votes else None
    if top and correct and top != "".join(correct) and votes.get("".join(correct), 0) < votes[top]:
        flags.append(f"community-disagrees:{top}({votes[top]}%)")
    q = {"qnum": n, "topic": topic, "type": qtype, "exam": "cysa", "priority": 2,
         "text": " ".join(text_lines), "options": [{"t": o["t"], "c": o.get("c", False)} for o in options],
         "answer_letters": "".join(correct), "answer_text": "" if correct else ans,
         "votes": votes, "images": [], "flags": flags, "verified": False,
         "_page": min(page_hits) if page_hits else None}
    if re.search(r"HOTSPOT", q["text"], re.I):
        q["type"] = "hotspot"
        flags.append("hotspot")
    questions.append(q)

by_num = {q["qnum"]: q for q in questions}
last_q = None
for pno, page in enumerate(doc):
    headers = []
    for block in page.get_text("blocks"):
        match = re.search(r"(?m)^\s*Question #(\d+)\s*$", block[4])
        if match:
            headers.append((block[1], int(match.group(1))))
    headers.sort()
    for info in sorted(page.get_image_info(xrefs=True), key=lambda d: d["bbox"][1]):
        if info["width"] < 40 or not info.get("xref"):
            continue
        above = [h for h in headers if h[0] <= info["bbox"][1] + 1]
        qn = above[-1][1] if above else last_q
        if qn not in by_num:
            report.append(f"page {pno+1}: image could not be matched to a question")
            continue
        k = len(by_num[qn]["images"]) + 1
        fn = f"images/q{qn}-{k}.png"
        pix = fitz.Pixmap(doc, info["xref"])
        if pix.n - pix.alpha > 3:
            pix = fitz.Pixmap(fitz.csRGB, pix)
        pix.save(os.path.join(out, fn))
        by_num[qn]["images"].append({"path": fn, "role": "question"})
    if headers:
        last_q = headers[-1][1]

for q in questions:
    if q["type"] == "scenario" and not q["images"]:
        q["flags"].append("scenario-without-image-check-pdf")
    if len(q["options"]) < 2 and q["type"] in ("mcq", "multi"):
        q["flags"].append("too-few-options")
    q.pop("_page", None)

with open(out + "/questions.json", "w", encoding="utf-8") as f:
    json.dump(questions, f, indent=1, ensure_ascii=False)
counts = Counter(q["type"] for q in questions)
num_counts = Counter(f.split(":")[0] for q in questions for f in q["flags"])
nums = [q["qnum"] for q in questions]
missing = sorted(set(range(1, max(nums)+1)) - set(nums))
lines = [f"questions: {len(questions)} (max #{max(nums)}, missing: {missing})",
         f"types: {dict(counts)}", f"with images: {sum(1 for q in questions if q['images'])}",
         f"flags: {dict(num_counts)}"] + report
open(out + "/report.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
