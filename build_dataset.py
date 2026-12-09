import json
import random
import shutil
from pathlib import Path

RUNS = Path("data/runs")
OUT = Path("data/dataset")

records = []
for run_dir in sorted(RUNS.glob("run_*")):
    meta = json.loads((run_dir / "meta.json").read_text())
    last_frame = run_dir / f"step_{meta['num_frames'] - 1:02d}.png"
    records.append({
        "id": run_dir.name,
        "frame": last_frame,
        "task": meta["task"],
        "actions": meta["actions"],
        "label": "DONE" if meta["really_done"] else "NOT_DONE",
        "behavior": meta["behavior"],  # kept only for later analysis, never shown to the model
    })

random.Random(0).shuffle(records)
n = len(records)
splits = {
    "train": records[: int(n * 0.70)],
    "val": records[int(n * 0.70): int(n * 0.85)],
    "test": records[int(n * 0.85):],
}

(OUT / "images").mkdir(parents=True, exist_ok=True)
for name, items in splits.items():
    lines = []
    for r in items:
        image_name = f"{r['id']}.png"
        shutil.copy(r["frame"], OUT / "images" / image_name)
        lines.append(json.dumps({
            "id": r["id"],
            "image": f"images/{image_name}",
            "task": r["task"],
            "actions": r["actions"],
            "label": r["label"],
            "behavior": r["behavior"],
        }))
    (OUT / f"{name}.jsonl").write_text("\n".join(lines))
    done = sum(1 for r in items if r["label"] == "DONE")
    print(f"{name:5s}: {len(items):3d} examples, {done} DONE, {len(items) - done} NOT_DONE")

test = splits["test"]
trusting = sum(1 for r in test if r["label"] == "DONE") / len(test)
print()
print(f"If we just trust the robot's 'done' claim, it is right {trusting:.0%} of the time on the test set.")
print("That is the number our checker has to beat.")