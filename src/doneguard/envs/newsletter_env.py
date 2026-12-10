from pathlib import Path
from playwright.sync_api import sync_playwright

TASK_PAGE = Path(__file__).parent / "tasks" / "newsletter_task.html"


class NewsletterTaskEnv:
    """Second web task: fill in a signup form, tick the checkbox, and subscribe."""

    def __init__(self, name="Asha", email="asha@example.com"):
        self.target = {"name": name, "email": email, "agreed": True}
        self.task = (
            f"Sign up for the newsletter with full name '{name}' and email '{email}', "
            "agree to receive updates, then subscribe."
        )
        self._playwright = None
        self._browser = None
        self.page = None

    def start(self):
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch()
        self.page = self._browser.new_page()
        self.page.goto(TASK_PAGE.as_uri())

    def type_text(self, field_id, text):
        self.page.fill(f"#{field_id}", text)

    def click(self, element_id):
        self.page.click(f"#{element_id}")

    def check(self, element_id):
        self.page.check(f"#{element_id}")

    def screenshot(self, path):
        self.page.screenshot(path=path)

    def is_really_done(self):
        result = self.page.evaluate("window.__result")
        return result == self.target

    def close(self):
        self._browser.close()
        self._playwright.stop()