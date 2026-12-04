"""Tests for deterministic manager-question routing."""

import unittest

from analytics import (
	ProductPerformance,
	SalesSummary,
	StorePerformance,
)
from data_loader import load_data
from query_engine import (
	ClarificationRequiredError,
	UnknownQuestionError,
	recognize_question,
	run_query,
)


class QueryEngineTests(unittest.TestCase):
	@classmethod
	def setUpClass(cls) -> None:
		cls.data = load_data()

	def test_routes_supported_questions(self) -> None:
		examples = {
			"How much did we sell?": "sales_summary",
				"What is our total revenue?": "sales_summary",
				"How much profit did we make?": "sales_summary",
			"Which products sell the most?": "product_performance",
			"which product sell the most": "product_performance",
			"Which product is our best seller?": "product_performance",
			"what are the best selling product": "product_performance",
			"Which products need reordering?": "replenishment_needs",
			"Which products are at risk?": "stockout_risks",
			"What are our daily sales?": "daily_sales_trend",
			"Show sales trends": "sales_trend",
			"Which stores perform best?": "store_performance",
			"How many days of cover do we have?": "days_of_cover",
			"Show slow-moving products": "slow_moving_products",
		}

		for question, expected_name in examples.items():
			with self.subTest(question=question):
				self.assertEqual(recognize_question(question).name, expected_name)

	def test_routing_is_case_and_whitespace_insensitive(self) -> None:
		intent = recognize_question("  WHICH PRODUCTS NEED   REORDERING? ")

		self.assertEqual(intent.name, "replenishment_needs")

	def test_run_query_returns_the_selected_result_type(self) -> None:
		self.assertIsInstance(run_query("How much did we sell?", self.data), SalesSummary)
		self.assertIsInstance(run_query("Which products sell the most?", self.data)[0], ProductPerformance)
		self.assertIsInstance(run_query("Which stores sell the most?", self.data)[0], StorePerformance)
		self.assertTrue(all(len(point.period) == 10 for point in run_query("What are our daily sales?", self.data)))

	def test_unknown_question_fails_clearly(self) -> None:
		with self.assertRaises(UnknownQuestionError):
			recognize_question("What is the weather today?")

	def test_general_sales_keyword_requests_clarification(self) -> None:
		with self.assertRaises(ClarificationRequiredError) as context:
			recognize_question("What are the sales?")

		self.assertIn("sales summary", context.exception.suggestions)
		self.assertIn("sales trends", context.exception.suggestions)

	def test_specific_sales_question_still_routes_directly(self) -> None:
		self.assertEqual(recognize_question("What is our total revenue?").name, "sales_summary")

	def test_question_matching_multiple_intents_requests_clarification(self) -> None:
		with self.assertRaises(ClarificationRequiredError) as context:
			recognize_question("Show sales trends and total revenue")

		self.assertIn("sales trends", context.exception.suggestions)
		self.assertIn("sales summary", context.exception.suggestions)


if __name__ == "__main__":
	unittest.main()