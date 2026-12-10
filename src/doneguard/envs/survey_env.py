from pathlib import Path
from playwright.sync_api import sync_playwright

TASK_PAGE = Path(__file__).parent / "tasks" / "survey_task.html"


class SurveyTaskEnv:
    """Third web task: name, dropdown, radio rating, checkbox, then send."""

    def __init__(self, name="Asha", country="India", rating=4):
        self.target = {"name": name, "country": country, "rating": rating, "copy": True}
        self.task = (
            f"Send feedback as '{name}' from {country} with a rating of {rating} out of 5, "
            "ask for an emailed copy of your answers, then send it."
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

    def select(self, field_id, value):
        self.page.select_option(f"#{field_id}", value)

    def choose(self, element_id):
        self.page.check(f"#{element_id}")

    def screenshot(self, path):
        self.page.screenshot(path=path)

    def is_really_done(self):
        return self.page.evaluate("window.__result") == self.target

    def close(self):
        self._browser.close()
        self._playwright.stop()