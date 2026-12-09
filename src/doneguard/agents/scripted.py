BEHAVIORS = [
    "careful",        # does everything right
    "forgot_email",   # skips the email field
    "forgot_submit",  # never clicks Submit
    "forgot_name",    # skips the name field
    "typo_email",     # leaves out the @ sign
    "wrong_name",     # types the wrong name
]


def run_agent(renv, target, behavior):
    """A pretend robot that sometimes makes mistakes. It will claim 'done' either way."""
    name, email = target["name"], target["email"]

    if behavior != "forgot_name":
        renv.type_text("name", "Unknown" if behavior == "wrong_name" else name)

    if behavior != "forgot_email":
        renv.type_text("email", email.replace("@", "") if behavior == "typo_email" else email)

    if behavior != "forgot_submit":
        renv.click("submit")