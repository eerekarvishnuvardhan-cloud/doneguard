BEHAVIORS_SURVEY = [
    "careful",
    "forgot_name",
    "forgot_country",
    "forgot_rating",      # radio buttons: never seen in training
    "forgot_copy",
    "forgot_submit",
    "wrong_country",
    "wrong_rating",
    "silent_wipe",        # the log says the name was typed, but the screen shows it empty
]

COUNTRIES = ["India", "USA", "UK"]


def run_agent_survey(renv, target, behavior):
    name, country, rating = target["name"], target["country"], target["rating"]

    if behavior != "forgot_name":
        renv.type_text("sname", name)

    if behavior != "forgot_country":
        if behavior == "wrong_country":
            country = next(c for c in COUNTRIES if c != country)
        renv.select("country", country)

    if behavior != "forgot_rating":
        if behavior == "wrong_rating":
            rating = 1 if rating != 1 else 2
        renv.choose(f"rate{rating}")

    if behavior != "forgot_copy":
        renv.check("copy")

    if behavior == "silent_wipe":
        renv.silent_clear("sname")

    if behavior != "forgot_submit":
        renv.click("send")