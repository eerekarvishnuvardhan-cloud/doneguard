import random
import traceback
from pathlib import Path

from doneguard.agents.scripted_newsletter import BEHAVIORS_NEWS, run_agent_news
from doneguard.collect.screen_recorder import RecordedEnv
from doneguard.envs.newsletter_env import NewsletterTaskEnv

NAMES = ["Neha", "Rohan", "Lakshmi", "Imran", "Pooja", "Suresh", "Anita", "Dev"]
DOMAINS = ["inbox.com", "webmail.net", "company.io"]


def main(n_runs=200, seed=7):
    rng = random.Random(seed)
    completed, skipped, failed = 0, 0, []

    for i in range(n_runs):
        # Draw the random choices first, so run number i always gets the
        # same behavior, even when earlier runs are skipped.
        name = rng.choice(NAMES)
        email = f"{name.lower()}{rng.randint(1, 99)}@{rng.choice(DOMAINS)}"
        behavior = rng.choices(BEHAVIORS_NEWS, weights=[30, 10, 10, 15, 10, 10, 15])[0]

        out_dir = Path(f"data/runs_news/run_{i:04d}")
        if (out_dir / "meta.json").exists():
            skipped += 1
            continue

        env = NewsletterTaskEnv(name=name, email=email)
        renv = None
        try:
            renv = RecordedEnv(env, out_dir)
            run_agent_news(renv, env.target, behavior)
            meta = renv.finish(behavior)
            completed += 1
            print(f"run {i:04d}  {behavior:16s}  really done: {meta['really_done']}")
        except Exception:
            err = traceback.format_exc()
            failed.append(i)
            print(f"run {i:04d}  {behavior:16s}  FAILED:")
            print(err)
            if renv is not None:
                renv.abort(err)
            else:
                try:
                    env.close()
                except Exception:
                    pass
            if len(failed) >= 3:
                print("Stopping after 3 failures. Fix the error above first.")
                break

    print()
    print(f"Completed: {completed}   already done (skipped): {skipped}   failed: {len(failed)}")
    if failed:
        print("Failed run numbers:", failed)


if __name__ == "__main__":
    main()