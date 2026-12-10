BEHAVIORS_NEWS = [
    "careful",
    "forgot_email",
    "forgot_name",
    "forgot_checkbox",   # a mistake type the checker has never seen
    "forgot_submit",
    "typo_email",
    "wrong_name",
]


def run_agent_news(renv, target, behavior):
    name, email = target["name"], target["email"]

    if behavior != "forgot_name":
        renv.type_text("fullname", "Unknown" if behavior == "wrong_name" else name)

    if behavior != "forgot_email":
        renv.type_text("mail", email.replace("@", "") if behavior == "typo_email" else email)

    if behavior != "forgot_checkbox":
        renv.check("agree")

    if behavior != "forgot_submit":
        renv.click("subscribe")