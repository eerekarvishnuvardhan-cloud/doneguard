import json
from pathlib import Path


class RecordedEnv:
    """Wraps the environment and saves a screenshot after every action."""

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

    def finish(self, behavior):
        meta = {
            "task": self.env.task,
            "actions": self.actions,
            "agent_claim": "done",
            "really_done": self.env.is_really_done(),
            "behavior": behavior,
            "num_frames": len(self.actions) + 1,
        }
        (self.out_dir / "meta.json").write_text(json.dumps(meta, indent=2))
        self.env.close()
        return meta