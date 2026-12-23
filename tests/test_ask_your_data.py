import unittest

from src.ask_your_data import load_sources, answer_question


class TestAskYourData(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.sources = load_sources()

    def verify(self, question, expected):
        result = answer_question(question, self.sources)

        self.assertTrue(result.get("supported"), question)
        self.assertTrue(result.get("answer"), question)

        combined = (
            result["answer"] + "\n" +
            "\n".join(result.get("evidence", []))
        )

        for value in expected:
            self.assertIn(value, combined, question)

    def test_night_day_aov(self):
        self.verify(
            "Compare night and day average order value",
            ["475.08", "575.30"]
        )

    def test_night_profitability(self):
        self.verify(
            "Is night delivery profitable?",
            ["21.52", "48.71"]
        )

    def test_hyderabad_economics(self):
        self.verify(
            "What is the contribution margin in Hyderabad?",
            ["52.14"]
        )

    def test_free_delivery(self):
        self.verify(
            "What is the impact of free delivery?",
            ["14.85%", "30.96%"]
        )

    def test_repeat_rate(self):
        self.verify(
            "What is the night repeat customer rate?",
            ["85.72%", "7,687", "8,968"]
        )

    def test_four_week_forecast(self):
        self.verify(
            "What is the demand forecast for the next four weeks?",
            ["85,818"]
        )

    def test_duplicate_cleaning(self):
        self.verify(
            "How many duplicate order records were removed?",
            ["3,702"]
        )

    def test_daytime_overlap(self):
        self.verify(
            "How many night users also order during daytime?",
            ["86.31%", "7,740"]
        )


if __name__ == "__main__":
    unittest.main()
