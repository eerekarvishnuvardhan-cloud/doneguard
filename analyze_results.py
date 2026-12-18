"""analyze_results.py - read-only analysis of a DoneGuard held-out results file (heldout_results.json).

Usage:
    python analyze_results.py C:\\Users\\DELL\\Downloads\\heldout_results.json
    python analyze_results.py heldout_results.json --max-rows 0 --show-correct

This script only READS the JSON file. It creates and changes no files, and it needs no
other project file and no installed packages (standard library only).
"""
import argparse
import json
import sys
import textwrap
from collections import Counter, defaultdict
from pathlib import Path

COUNTRIES = ["India", "USA", "UK"]
LABELS = ("DONE", "NOT_DONE")


def fail(message):
    print("STOP: " + message)
    sys.exit(1)


# ----------------------------------------------------------------------------- loading
def load_json(path_text):
    path = Path(path_text.strip().strip('"').strip("'")).expanduser()
    if not path.exists():
        fail(f"file not found: {path}\n"
             "  Check the spelling and folder. Example:\n"
             "  python analyze_results.py C:\\Users\\DELL\\Downloads\\heldout_results.json")
    if path.is_dir():
        fail(f"{path} is a folder, not a file. Give the path of heldout_results.json itself.")
    try:
        text = path.read_text(encoding="utf-8-sig")  # utf-8-sig also accepts a leading byte-order mark
    except UnicodeDecodeError:
        fail(f"{path} is not a text file, so it cannot be the results file.")
    except OSError as err:
        fail(f"cannot read {path}: {err}")
    if not text.strip():
        fail(f"{path} is empty. A failed download can leave an empty file: download heldout_results.json again.")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        fail(f"{path} is not valid JSON (line {err.lineno}, column {err.colno}: {err.msg}).\n"
             "  The file may be cut off or edited. Download heldout_results.json again from Colab.")
    return path, data


def validate(data):
    """Check the structure Cell 6 writes. Returns (records, adapter, ratings, kind, layout)."""
    if not isinstance(data, dict):
        fail(f"expected a JSON object at the top level, found a {type(data).__name__}. "
             "This does not look like a Cell 6 results file.")
    missing = [k for k in ("records", "adapter") if k not in data]
    if missing:
        fail(f"missing key(s) {missing}. Keys found in the file: {sorted(data)}\n"
             "  This does not look like a Cell 6 results file. Re-run Cell 6 and download it again.")
    records, adapter = data["records"], data["adapter"]
    if not isinstance(records, list) or not records:
        fail("'records' is empty or is not a list.")
    if not isinstance(adapter, list) or len(adapter) != len(records):
        count = len(adapter) if isinstance(adapter, list) else "not a list"
        fail(f"'adapter' has {count} entries but 'records' has {len(records)}. The file is inconsistent.")

    for i, rec in enumerate(records):
        if not isinstance(rec, dict):
            fail(f"records[{i}] is not an object.")
        for key in ("id", "behavior", "label"):
            if key not in rec:
                fail(f"records[{i}] has no '{key}' field. Keys there: {sorted(rec)}")
        if rec["label"] not in LABELS:
            fail(f"records[{i}] has label {rec['label']!r}; expected DONE or NOT_DONE.")
    for i, row in enumerate(adapter):
        if not isinstance(row, dict) or "pred" not in row:
            fail(f"adapter[{i}] has no 'pred' field.")
        if "true" in row and row["true"] != records[i]["label"]:
            fail(f"adapter[{i}] disagrees with records[{i}] about the true label "
                 f"({row['true']} vs {records[i]['label']}). The two lists are out of step.")

    ratings = data.get("ratings") or {}
    if not isinstance(ratings, dict):
        fail("'ratings' is not an object.")
    for key, values in list(ratings.items()):
        if values and len(values) != len(records):
            fail(f"ratings['{key}'] has {len(values)} entries but 'records' has {len(records)}.")
    return records, adapter, ratings, data.get("dataset_kind", "(not recorded in the file)"), data.get("layout")


# ----------------------------------------------------------------------------- rules (same logic as Cell 6)
def norm(field, answer):
    a = str(answer).strip().strip(".'\"").strip()
    low = a.lower()
    if field == "name":
        return "" if low in ("", "empty", "none", "your name") else a
    if field == "country":
        if "choose" in low or low in ("", "none", "empty"):
            return ""
        return next((c for c in COUNTRIES if c.lower() in low), a)
    if field == "rating":
        digits = [ch for ch in a if ch in "12345"]
        return digits[0] if digits else ""
    return "YES" if low.startswith("yes") else "NO"


def rule(rec, rating, check_rating=True):
    target, raw = rec["target"], rec["raw"]
    ok = (norm("name", raw["name"]).lower() == str(target["name"]).lower()
          and norm("country", raw["country"]) == target["country"]
          and norm("copy", raw["copy"]) == "YES"
          and norm("sent", raw["sent"]) == "YES")
    if check_rating:
        ok = ok and rating == str(target["rating"])
    return "DONE" if ok else "NOT_DONE"


def build_methods(records, adapter, ratings):
    n = len(records)
    methods = {
        "always-DONE": ["DONE"] * n,
        "always-NOT_DONE": ["NOT_DONE"] * n,
        "adapter": [row["pred"] for row in adapter],
    }
    notes = {
        "always-DONE": "trust the robot's claim, always answer DONE",
        "always-NOT_DONE": "always answer NOT_DONE (never looks at anything)",
        "adapter": "the v2 LoRA adapter, one generic question",
    }
    have_raw = all(isinstance(r.get("raw"), dict) and isinstance(r.get("target"), dict) for r in records)
    if not have_raw:
        notes["(skipped)"] = "rule-based rows need 'raw' and 'target' in every record, and they are missing"
        return methods, notes
    try:
        # the old question's answer is stored in each record's raw['rating']
        methods["rule-old"] = [rule(r, norm("rating", r["raw"]["rating"])) for r in records]
        notes["rule-old"] = "base model + rule, rating from the old whole-screenshot question"
        methods["rule-norating"] = [rule(r, "", check_rating=False) for r in records]
        notes["rule-norating"] = "base model + rule, rating NOT checked (ablation)"
        if ratings.get("zoom_fixed"):
            methods["rule-fixed"] = [rule(r, z) for r, z in zip(records, ratings["zoom_fixed"])]
            notes["rule-fixed"] = "base model + rule, zoomed radios at FIXED development coordinates"
        if ratings.get("zoom_layout"):
            methods["rule-layout"] = [rule(r, z) for r, z in zip(records, ratings["zoom_layout"])]
            notes["rule-layout"] = "base model + rule, zoomed radios at LAYOUT coordinates (from the page structure)"
        if ratings.get("pix_layout"):
            methods["rule-pixel"] = [rule(r, z) for r, z in zip(records, ratings["pix_layout"])]
            notes["rule-pixel"] = "base model + rule, plain pixel colour test for rating (no AI), LAYOUT coordinates"
    except KeyError as err:
        fail(f"a record is missing the field {err} that the rule needs (raw['name'], raw['country'], "
             "raw['rating'], raw['copy'], raw['sent'], target['name'], target['country'], target['rating']).")
    return methods, notes


# ----------------------------------------------------------------------------- metrics
def metrics(labels, preds):
    n = len(labels)
    n_done = sum(l == "DONE" for l in labels)
    n_bad = n - n_done
    confirmed = sum(l == "DONE" and p == "DONE" for l, p in zip(labels, preds))
    caught = sum(l == "NOT_DONE" and p == "NOT_DONE" for l, p in zip(labels, preds))
    correct = sum(l == p for l, p in zip(labels, preds))
    recalls = []
    if n_done:
        recalls.append(confirmed / n_done)
    if n_bad:
        recalls.append(caught / n_bad)
    return {
        "n": n, "n_done": n_done, "n_bad": n_bad,
        "pred_done": sum(p == "DONE" for p in preds),
        "pred_not": sum(p == "NOT_DONE" for p in preds),
        "pred_other": sum(p not in LABELS for p in preds),
        "correct": correct, "wrong": n - correct,
        "confirmed": confirmed, "caught": caught,
        "false_done": sum(l == "NOT_DONE" and p == "DONE" for l, p in zip(labels, preds)),
        "false_not": sum(l == "DONE" and p == "NOT_DONE" for l, p in zip(labels, preds)),
        "acc": correct / n,
        "bal": sum(recalls) / len(recalls) if len(recalls) == 2 else None,
    }


def say(text, indent=""):
    """Print text wrapped to 100 columns so it fits a normal PowerShell window."""
    print("\n".join(textwrap.wrap(text, width=100, initial_indent=indent, subsequent_indent=indent + "  ")))


def pct(x):
    return "n/a" if x is None else f"{x:.0%}"


# ----------------------------------------------------------------------------- report
def main():
    parser = argparse.ArgumentParser(description="Read-only analysis of a DoneGuard heldout_results.json file.")
    parser.add_argument("path", help="path to heldout_results.json, for example C:\\Users\\DELL\\Downloads\\heldout_results.json")
    parser.add_argument("--max-rows", type=int, default=8,
                        help="how many wrong (or correct) predictions to list per method; 0 lists all (default 8)")
    parser.add_argument("--show-correct", action="store_true", help="also list correct predictions")
    args = parser.parse_args()

    path, data = load_json(args.path)
    records, adapter, ratings, kind, layout = validate(data)
    labels = [r["label"] for r in records]
    n = len(records)
    methods, notes = build_methods(records, adapter, ratings)

    print(f"File:      {path}")
    print(f"Dataset:   {kind}")
    if layout:
        print(f"Layout:    window {layout.get('viewport')}, display scale {layout.get('scale')}")
    print(f"Top-level keys in the file: {sorted(data)}")
    counts = Counter(labels)
    print(f"Examples:  {n}  ({counts['DONE']} truly DONE, {counts['NOT_DONE']} truly NOT_DONE)")
    say("By behavior: " + ", ".join(f"{b} {c}" for b, c in sorted(Counter(r["behavior"] for r in records).items())))
    say("Note: rule-* rows are recomputed from the stored answers with the same rule as Cell 6; the file stores no verdicts for them.")
    if counts["DONE"] == 0 or counts["NOT_DONE"] == 0:
        say("WARNING: only one true class is present, so balanced accuracy cannot be computed.")

    results = {name: metrics(labels, preds) for name, preds in methods.items()}

    print("\n=== 1. Accuracy and balanced accuracy ===")
    print(f"{'method':16s} {'accuracy':>9s} {'balanced':>9s} {'correct':>8s} {'wrong':>6s}")
    for name, m in results.items():
        print(f"{name:16s} {pct(m['acc']):>9s} {pct(m['bal']):>9s} {m['correct']:>8d} {m['wrong']:>6d}")
    print("(balanced = average of 'bad runs caught' and 'real DONE confirmed'; 50% means no better than a coin flip)")

    print("\n=== 2. What each method predicted ===")
    print(f"{'method':16s} {'said DONE':>9s} {'said NOT':>9s} {'other':>6s} | {'caught':>9s} {'confirmed':>10s} {'wrongly':>8s} {'wrongly':>8s}")
    print(f"{'':16s} {'':>9s} {'':>9s} {'':>6s} | {'bad runs':>9s} {'real DONE':>10s} {'approved':>8s} {'rejected':>8s}")
    for name, m in results.items():
        print(f"{name:16s} {m['pred_done']:>9d} {m['pred_not']:>9d} {m['pred_other']:>6d} | "
              f"{m['caught']:>4d}/{m['n_bad']:<4d} {m['confirmed']:>5d}/{m['n_done']:<4d} {m['false_done']:>8d} {m['false_not']:>8d}")

    print("\n=== 3. Correct answers per behavior (right/total) ===")
    names = list(methods)
    short = {"always-DONE": "all-DONE", "always-NOT_DONE": "all-NOT", "adapter": "adapter", "rule-old": "r-old",
             "rule-norating": "r-norat", "rule-fixed": "r-fixed", "rule-layout": "r-layout", "rule-pixel": "r-pixel"}
    legend = "columns: " + ", ".join(f"{short.get(nm, nm)} = {nm}" for nm in names)
    print("\n".join(textwrap.wrap(legend, width=100, initial_indent="(", subsequent_indent=" ")) + ")")
    print(f"{'behavior':16s} {'truth':>9s}" + "".join(f"{short.get(nm, nm):>9s}" for nm in names))
    by_behavior = defaultdict(list)
    for i, r in enumerate(records):
        by_behavior[r["behavior"]].append(i)
    for beh, idx in sorted(by_behavior.items()):
        truth = "DONE" if labels[idx[0]] == "DONE" else "NOT_DONE"
        row = "".join(f"{sum(methods[nm][i] == labels[i] for i in idx)}/{len(idx)}".rjust(9) for nm in names)
        print(f"{beh:16s} {truth:>9s}{row}")

    limit = None if args.max_rows == 0 else args.max_rows

    def listing(title, wanted_correct):
        print(f"\n=== {title} ===")
        for name, preds in methods.items():
            if name.startswith("always"):
                continue
            idx = [i for i in range(n) if (labels[i] == preds[i]) == wanted_correct]
            print(f"-- {name}: {len(idx)} {'correct' if wanted_correct else 'wrong'} of {n}")
            for i in idx[:limit]:
                print(f"     {records[i]['id']:>12s}  {records[i]['behavior']:15s}  true={labels[i]:9s}  predicted={preds[i]}")
            if limit is not None and len(idx) > limit:
                print(f"     ... and {len(idx) - limit} more (use --max-rows 0 to list all)")

    listing("4. Wrong predictions", wanted_correct=False)
    if args.show_correct:
        listing("5. Correct predictions", wanted_correct=True)

    print()
    say(f"Sample size is {n}. With a sample this small, results can move by several points; "
        "a 100% here is consistent with a true accuracy noticeably below 100%.")
    print("\nDescriptions of the methods:")
    for name in methods:
        say(f"{name:16s} {notes.get(name, '')}", indent="  ")
    if "(skipped)" in notes:
        print("  NOTE:", notes["(skipped)"])


if __name__ == "__main__":
    main()
