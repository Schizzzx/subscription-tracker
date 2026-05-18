from django.test import SimpleTestCase

from .agents.extraction_agent import FinanceExtractionAgent


class FinanceExtractionAgentTests(SimpleTestCase):
    def test_detects_subscription_candidates_from_statement_text(self):
        text = """
        2026-05-01 Netflix subscription -15.99 EUR
        2026-05-02 Spotify monthly plan -6.99 EUR
        2026-05-03 Grocery Store -24.50 EUR
        """
        result = FinanceExtractionAgent().extract(text)
        names = {item["service_name"] for item in result["candidate_subscriptions"]}
        self.assertIn("Netflix", names)
        self.assertIn("Spotify", names)
        self.assertGreaterEqual(len(result["transactions"]), 3)
