from doneguard.envs.web_env import FormTaskEnv


def run(label, steps):
    env = FormTaskEnv()
    env.start()
    print("Task:", env.task)
    steps(env)
    print(label, "-> really done?", env.is_really_done())
    env.close()


def careful(env):
    env.type_text("name", "Asha")
    env.type_text("email", "asha@example.com")
    env.click("submit")


def lazy(env):
    env.type_text("name", "Asha")
    # This robot would now say "Done!" but forgot the email and the Submit button.


run("Careful robot", careful)
run("Lazy robot (says 'Done!')", lazy)