from pathlib import Path
from playwright.sync_api import sync_playwright

TASK_PAGE = Path(__file__).parent / "tasks" / "form_task.html"


class FormTaskEnv:
    """A tiny web task: fill in a form and submit it."""

    def __init__(self, name="Asha", email="asha@example.com"):
        self.target = {"name": name, "email": email}
        self.task = f"Fill the form with name '{name}' and email '{email}', then submit it."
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

    def screenshot(self, path):
        self.page.screenshot(path=path)

    def is_really_done(self):
        """The ground truth: was the form submitted with the right values?"""
        result = self.page.evaluate("window.__result")
        return result == self.target

    def close(self):
        self._browser.close()
        self._playwright.stop()