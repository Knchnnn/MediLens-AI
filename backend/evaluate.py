"""Score extraction. Put report files in ../datasets, each with a same-name .json:
[{"test_name": "Sodium", "value": 139, "status": "Within"}]
Add a same-name .txt (exact report text) to get character error rate."""
import json, pathlib
from app.services.upload_service import extract_lines
from app.services.report_analysis import analyze_report_text

def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]

hit = found = expected = status_ok = 0
for label in sorted(pathlib.Path("../datasets").glob("*.json")):
    files = [f for f in label.parent.glob(label.stem + ".*") if f.suffix.lower() in (".pdf", ".png", ".jpg", ".jpeg")]
    if not files: continue
    lines = extract_lines(files[0].read_bytes(), files[0].name)
    got = {p["test_name"].lower(): p for line, _ in lines for p in analyze_report_text(line)}
    truth = json.loads(label.read_text())
    expected += len(truth); found += len(got)
    for t in truth:
        p = got.get(t["test_name"].lower())
        if p and p["value"] == t["value"]:
            hit += 1; status_ok += p["status"].startswith(t["status"])
    text = label.with_suffix(".txt")
    if text.exists():
        a, b = " ".join(l for l, _ in lines), text.read_text()
        print(label.stem, "CER", round(distance(" ".join(b.split()), " ".join(a.split())) / max(1, len(" ".join(b.split()))), 3))

precision, recall = hit / max(found, 1), hit / max(expected, 1)
print(f"Precision {precision:.2f}  Recall {recall:.2f}  F1 {2 * precision * recall / max(precision + recall, 1e-9):.2f}")
print(f"Range status agreement {status_ok}/{hit}")
