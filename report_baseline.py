from collections import defaultdict

import matplotlib

matplotlib.use("Agg")  # lets us save charts without opening a window
import matplotlib.pyplot as plt

from doneguard.eval.metrics import claim_stats, load_runs

runs = load_runs()
stats = claim_stats(runs)

print(f"Total runs:            {len(runs)}")
print(f"Robot said 'done':     {stats['claims']}")
print(f"Really done:           {stats['correct_claims']}")
print(f"False 'done' claims:   {stats['false_done']}")
print(f"False-done rate:       {stats['false_done_rate']:.1%}")

# Count, for each kind of behavior, how many were really done vs false claims
by_behavior = defaultdict(lambda: [0, 0])
for r in runs:
    by_behavior[r["behavior"]][0 if r["really_done"] else 1] += 1

names = list(by_behavior)
really_done = [by_behavior[n][0] for n in names]
false_claims = [by_behavior[n][1] for n in names]

fig, ax = plt.subplots(figsize=(9, 5))
ax.bar(names, really_done, label="Really done", color="#4c9f70")
ax.bar(names, false_claims, bottom=really_done, label="False 'done' claim", color="#d9534f")
ax.set_ylabel("Number of runs")
ax.set_title("Baseline: the robot always says 'done'")
ax.legend()
plt.xticks(rotation=20)
plt.tight_layout()
plt.savefig("docs/baseline_false_done.png", dpi=150)
print("Saved chart to docs/baseline_false_done.png")