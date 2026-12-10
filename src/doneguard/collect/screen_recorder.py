import json
from pathlib import Path


class RecordedEnv:
    """Wraps an environment, saves a screenshot after every action,
    and writes meta.json only when a run truly completes."""

    def __init__(self, env, out_dir):
        self.env = env
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.actions = []
        self.env.start()
        self._snap()

    def _snap(self):
        n = len(self.actions)
        self.env.screenshot(str(self.out_dir / f"step_{n:02d}.png"))

    def type_text(self, field_id, text):
        self.env.type_text(field_id, text)
        self.actions.append(f"type '{text}' into {field_id}")
        self._snap()

    def click(self, element_id):
        self.env.click(element_id)
        self.actions.append(f"click {element_id}")
        self._snap()

    def check(self, element_id):
        self.env.check(element_id)
        self.actions.append(f"tick checkbox {element_id}")
        self._snap()

    def select(self, field_id, value):
        self.env.select(field_id, value)
        self.actions.append(f"select '{value}' in {field_id}")
        self._snap()

    def choose(self, element_id):
        self.env.choose(element_id)
        self.actions.append(f"choose option {element_id}")
        self._snap()

    def silent_clear(self, field_id):
        """Simulates a hidden page bug: the field empties but the action log does not say so."""
        self.env.type_text(field_id, "")
        self._snap()

    def finish(self, behavior):
        meta = {
            "task": self.env.task,
            "actions": self.actions,
            "agent_claim": "done",
            "really_done": self.env.is_really_done(),
            "behavior": behavior,
            "num_frames": len(self.actions) + 1,
        }
        tmp = self.out_dir / "meta.json.tmp"
        tmp.write_text(json.dumps(meta, indent=2))
        tmp.replace(self.out_dir / "meta.json")
        error_file = self.out_dir / "error.txt"
        if error_file.exists():
            error_file.unlink()
        try:
            self.env.close()
        except Exception:
            pass
        return meta

    def abort(self, error_text):
        (self.out_dir / "error.txt").write_text(error_text)
        try:
            self.env.close()
        except Exception:
            pass