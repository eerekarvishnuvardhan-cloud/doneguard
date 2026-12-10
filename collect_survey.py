import random
import traceback
from pathlib import Path

from doneguard.agents.scripted_survey import BEHAVIORS_SURVEY, run_agent_survey
from doneguard.collect.screen_recorder import RecordedEnv
from doneguard.envs.survey_env import SurveyTaskEnv

NAMES = ["Kavya", "Nikhil", "Farah", "Gautam", "Tara", "Omar", "Isha", "Yash"]
COUNTRIES = ["India", "USA", "UK"]


def main(n_runs=200, seed=11):
    rng = random.Random(seed)
    completed, skipped, failed = 0, 0, []

    for i in range(n_runs):
        name = rng.choice(NAMES)
        country = rng.choice(COUNTRIES)
        rating = rng.randint(1, 5)
        behavior = rng.choices(BEHAVIORS_SURVEY, weights=[30, 8, 8, 10, 8, 8, 8, 10, 10])[0]

        out_dir = Path(f"data/runs_survey/run_{i:04d}")
        if (out_dir / "meta.json").exists():
            skipped += 1
            continue

        env = SurveyTaskEnv(name=name, country=country, rating=rating)
        renv = None
        try:
            renv = RecordedEnv(env, out_dir)
            run_agent_survey(renv, env.target, behavior)
            meta = renv.finish(behavior)
            completed += 1
            print(f"run {i:04d}  {behavior:15s}  really done: {meta['really_done']}")
        except Exception:
            err = traceback.format_exc()
            failed.append(i)
            print(f"run {i:04d}  {behavior:15s}  FAILED:")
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