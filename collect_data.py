import random

from doneguard.agents.scripted import BEHAVIORS, run_agent
from doneguard.collect.recorder import RecordedEnv
from doneguard.envs.web_env import FormTaskEnv

NAMES = ["Asha", "Ravi", "Meera", "Kiran", "Sana", "Vikram", "Divya", "Arjun"]
DOMAINS = ["example.com", "mail.com", "test.org"]


def main(n_runs=40, seed=0):
    rng = random.Random(seed)  # same seed = same results every time
    results = []
    for i in range(n_runs):
        name = rng.choice(NAMES)
        email = f"{name.lower()}{rng.randint(1, 99)}@{rng.choice(DOMAINS)}"
        behavior = rng.choices(BEHAVIORS, weights=[35, 13, 13, 13, 13, 13])[0]

        env = FormTaskEnv(name=name, email=email)
        renv = RecordedEnv(env, f"data/runs/run_{i:04d}")
        run_agent(renv, env.target, behavior)
        meta = renv.finish(behavior)
        results.append(meta)
        print(f"run {i:04d}  {behavior:14s}  really done: {meta['really_done']}")

    truly_done = sum(r["really_done"] for r in results)
    print()
    print(f"The robot claimed 'done' {len(results)} times.")
    print(f"It was really done {truly_done} times.")
    print(f"False 'done' claims: {len(results) - truly_done}")


if __name__ == "__main__":
    main()