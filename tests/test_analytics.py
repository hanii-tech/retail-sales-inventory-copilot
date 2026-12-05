"""Tests for business analytics over the retail source tables."""

import unittest

from analytics import (
	days_of_cover,
	inventory_levels,
	product_performance,
	replenishment_needs,
	sales_summary,
	sales_trend,
	slow_moving_products,
	stockout_risks,
	store_performance,
)
from data_loader import load_data


class AnalyticsTests(unittest.TestCase):
	@classmethod
	def setUpClass(cls) -> None:
		cls.data = load_data()

	def test_sales_summary_has_positive_totals(self) -> None:
		result = sales_summary(self.data)

		self.assertGreater(result.total_units, 0)
		self.assertGreater(result.total_revenue, 0)
		self.assertGreater(result.total_profit, 0)
		self.assertGreater(result.profit_margin, 0)

	def test_sales_trends_are_chronological(self) -> None:
		monthly = sales_trend(self.data)
		daily = sales_trend(self.data, period="day")

		self.assertEqual([point.period for point in monthly], sorted(point.period for point in monthly))
		self.assertEqual([point.period for point in daily], sorted(point.period for point in daily))
		self.assertEqual(sum(point.units_sold for point in monthly), sales_summary(self.data).total_units)
		with self.assertRaises(ValueError):
			sales_trend(self.data, period="year")

	def test_product_and_store_rankings(self) -> None:
		products = product_performance(self.data)
		stores = store_performance(self.data)

		self.assertEqual(len(products), len(self.data.products))
		self.assertEqual(len(stores), len(self.data.stores))
		self.assertGreaterEqual(products[0].units_sold, products[-1].units_sold)
		self.assertGreaterEqual(stores[0].units_sold, stores[-1].units_sold)
		self.assertEqual(len(product_performance(self.data, limit=3)), 3)

	def test_inventory_insights_cover_all_current_records(self) -> None:
		levels = inventory_levels(self.data)
		cover = days_of_cover(self.data)

		self.assertEqual(len(levels), len(self.data.inventory_current))
		self.assertEqual(len(cover), len(levels))
		self.assertLessEqual(cover[0].days_of_cover, cover[-1].days_of_cover)
		self.assertTrue(all(item.current_stock >= 0 for item in levels))

	def test_stockout_and_replenishment_results_are_actionable(self) -> None:
		risks = stockout_risks(self.data)
		needs = replenishment_needs(self.data)

		self.assertTrue(risks)
		self.assertTrue(needs)
		self.assertTrue(all(item.current_stock <= item.reorder_level for item in needs))
		self.assertIn((1, 5), {(item.store_id, item.product_id) for item in needs})
		self.assertIn((1, 6), {(item.store_id, item.product_id) for item in needs})

	def test_slow_movers_respect_threshold(self) -> None:
		product_totals = sorted(item.units_sold for item in product_performance(self.data))
		position = (len(product_totals) - 1) * 0.25
		lower_index = int(position)
		threshold = product_totals[lower_index] + (
			product_totals[lower_index + 1] - product_totals[lower_index]
		) * (position - lower_index)
		result = slow_moving_products(self.data)

		self.assertTrue(result)
		self.assertTrue(all(item.units_sold <= threshold for item in result))
		self.assertEqual(len(result), 3)


if __name__ == "__main__":
	unittest.main()