import json
import shutil
from pathlib import Path

RUNS = Path("data/runs_news")
OUT = Path("data/dataset_news")
(OUT / "images").mkdir(parents=True, exist_ok=True)

lines, incomplete = [], []
for run_dir in sorted(RUNS.glob("run_*")):
    meta_file = run_dir / "meta.json"
    if not meta_file.exists():
        incomplete.append(run_dir.name)  # no metadata: skipped, never guessed
        continue
    meta = json.loads(meta_file.read_text())
    frame = run_dir / f"step_{meta['num_frames'] - 1:02d}.png"
    shutil.copy(frame, OUT / "images" / f"{run_dir.name}.png")
    lines.append(json.dumps({
        "id": run_dir.name,
        "image": f"images/{run_dir.name}.png",
        "task": meta["task"],
        "actions": meta["actions"],
        "label": "DONE" if meta["really_done"] else "NOT_DONE",
        "behavior": meta["behavior"],
    }))

(OUT / "test.jsonl").write_text("\n".join(lines))
done = sum('"label": "DONE"' in line for line in lines)
print(f"Wrote {len(lines)} test examples: {done} DONE, {len(lines) - done} NOT_DONE")
if incomplete:
    print(f"Skipped {len(incomplete)} incomplete runs (no meta.json): {incomplete}")