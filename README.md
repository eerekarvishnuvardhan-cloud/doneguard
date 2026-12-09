# DoneGuard

A small open-source checker that tells whether an AI agent *really* finished its task.

AI agents often say "Done!" when they haven't finished. DoneGuard is being built to catch that, by looking at what the agent did and what the screen shows.

> **Status: work in progress.** The numbers below come from a scripted test robot that makes mistakes on purpose, not from a real AI agent. They only show that the test setup works.

## What exists so far

- A tiny web-form task with a ground-truth check (was the form really submitted?)
- A recorder that saves screenshots and actions for every attempt
- A baseline report of how often the robot's "done" claim is false

![Baseline](docs/baseline_false_done.png)

## Run it

```
pip install -e .
python -m playwright install chromium
python collect_data.py
python report_baseline.py
```

## Roadmap

1. Replace the scripted robot with real small AI agents
2. Train a small vision-language model as the checker
3. Let the checker reject false "done" claims so the agent can retry
4. Add a robot-simulation environment
5. Package as a pip library with a demo

## License

MIT