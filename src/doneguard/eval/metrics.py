import json
from pathlib import Path


def load_runs(runs_dir="data/runs"):
    """Read the meta.json file of every recorded run."""
    runs = []
    for meta_file in sorted(Path(runs_dir).glob("run_*/meta.json")):
        runs.append(json.loads(meta_file.read_text()))
    return runs


def claim_stats(runs):
    """How often did the robot say 'done' when it was NOT really done?"""
    claims = [r for r in runs if r["agent_claim"] == "done"]
    correct = sum(r["really_done"] for r in claims)
    false_done = len(claims) - correct
    return {
        "claims": len(claims),
        "correct_claims": correct,
        "false_done": false_done,
        "false_done_rate": false_done / len(claims) if claims else 0.0,
    }