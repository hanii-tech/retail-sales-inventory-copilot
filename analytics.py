"""Business analytics calculated from :mod:`data_loader` records."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date

from data_loader import RetailData


@dataclass(frozen=True, slots=True)
class SalesSummary:
	total_units: int
	total_revenue: float
	total_profit: float
	average_sale_revenue: float
	profit_margin: float


@dataclass(frozen=True, slots=True)
class TrendPoint:
	period: str
	units_sold: int
	revenue: float
	profit: float


@dataclass(frozen=True, slots=True)
class ProductPerformance:
	product_id: int
	product_name: str
	category: str
	units_sold: int
	revenue: float
	profit: float


@dataclass(frozen=True, slots=True)
class StorePerformance:
	store_id: int
	store_name: str
	city: str
	units_sold: int
	revenue: float
	profit: float


@dataclass(frozen=True, slots=True)
class InventoryInsight:
	store_id: int
	store_name: str
	product_id: int
	product_name: str
	current_stock: int
	reorder_level: int
	days_of_cover: float
	lead_time_days: int
	historical_stockouts: int
	recommendation: str


@dataclass(frozen=True, slots=True)
class SlowMovingProduct:
	product_id: int
	product_name: str
	category: str
	units_sold: int
	revenue: float
	current_stock_units: int
	days_of_cover: float


def sales_summary(data: RetailData) -> SalesSummary:
	"""Return total sales, revenue, profit, average sale value, and margin."""

	total_units = sum(sale.units_sold for sale in data.sales)
	total_revenue = sum(sale.sales_revenue for sale in data.sales)
	total_profit = sum(sale.gross_profit for sale in data.sales)
	return SalesSummary(
		total_units=total_units,
		total_revenue=round(total_revenue, 2),
		total_profit=round(total_profit, 2),
		average_sale_revenue=round(total_revenue / len(data.sales), 2) if data.sales else 0.0,
		profit_margin=round(total_profit / total_revenue, 4) if total_revenue else 0.0,
	)


def sales_trend(data: RetailData, period: str = "month") -> list[TrendPoint]:
	"""Aggregate sales by month or day in chronological order."""

	if period not in {"day", "month"}:
		raise ValueError("period must be 'day' or 'month'")
	totals: dict[str, list[float]] = defaultdict(lambda: [0, 0.0, 0.0])
	for sale in data.sales:
		key = sale.sale_date.isoformat() if period == "day" else sale.sale_date.strftime("%Y-%m")
		totals[key][0] += sale.units_sold
		totals[key][1] += sale.sales_revenue
		totals[key][2] += sale.gross_profit
	return [
		TrendPoint(
			period=key,
			units_sold=int(values[0]),
			revenue=round(values[1], 2),
			profit=round(values[2], 2),
		)
		for key, values in sorted(totals.items())
	]


def product_performance(data: RetailData, limit: int | None = None) -> list[ProductPerformance]:
	"""Rank products by units sold, then revenue."""

	products = data.products_by_id
	totals: dict[int, list[float]] = defaultdict(lambda: [0, 0.0, 0.0])
	for sale in data.sales:
		totals[sale.product_id][0] += sale.units_sold
		totals[sale.product_id][1] += sale.sales_revenue
		totals[sale.product_id][2] += sale.gross_profit
	result = [
		ProductPerformance(
			product_id=product.product_id,
			product_name=product.product_name,
			category=product.product_category,
			units_sold=int(totals[product.product_id][0]),
			revenue=round(totals[product.product_id][1], 2),
			profit=round(totals[product.product_id][2], 2),
		)
		for product in data.products
	]
	result.sort(key=lambda item: (item.units_sold, item.revenue), reverse=True)
	return result[:limit] if limit is not None else result


def store_performance(data: RetailData, limit: int | None = None) -> list[StorePerformance]:
	"""Rank stores by units sold, then revenue."""

	stores = data.stores_by_id
	totals: dict[int, list[float]] = defaultdict(lambda: [0, 0.0, 0.0])
	for sale in data.sales:
		totals[sale.store_id][0] += sale.units_sold
		totals[sale.store_id][1] += sale.sales_revenue
		totals[sale.store_id][2] += sale.gross_profit
	result = [
		StorePerformance(
			store_id=store.store_id,
			store_name=store.store_name,
			city=store.store_city,
			units_sold=int(totals[store.store_id][0]),
			revenue=round(totals[store.store_id][1], 2),
			profit=round(totals[store.store_id][2], 2),
		)
		for store in data.stores
	]
	result.sort(key=lambda item: (item.units_sold, item.revenue), reverse=True)
	return result[:limit] if limit is not None else result


def inventory_levels(data: RetailData) -> list[InventoryInsight]:
	"""Return current inventory with its key replenishment indicators."""

	products = data.products_by_id
	stores = data.stores_by_id
	stockouts = _historical_stockouts(data)
	latest_history = _latest_inventory_history(data)
	result = []
	for current in data.inventory_current:
		product = products[current.product_id]
		store = stores[current.store_id]
		history = latest_history[(current.store_id, current.product_id)]
		result.append(
			InventoryInsight(
				store_id=current.store_id,
				store_name=store.store_name,
				product_id=current.product_id,
				product_name=product.product_name,
				current_stock=current.current_stock_on_hand,
				reorder_level=history.reorder_level,
				days_of_cover=round(current.days_of_cover, 1),
				lead_time_days=history.lead_time_days,
				historical_stockouts=stockouts[(current.store_id, current.product_id)],
				recommendation=current.replenishment_recommendation,
			)
		)
	return sorted(result, key=lambda item: (item.current_stock, item.days_of_cover))


def days_of_cover(data: RetailData) -> list[InventoryInsight]:
	"""Return inventory ordered from the fewest days of cover to the most."""

	return sorted(inventory_levels(data), key=lambda item: (item.days_of_cover, item.current_stock))


def stockout_risks(data: RetailData, maximum_days_of_cover: float = 14.0) -> list[InventoryInsight]:
	"""Return items with a stockout history or insufficient cover for lead time."""

	risks = [
		item
		for item in inventory_levels(data)
		if item.current_stock <= item.reorder_level
		or item.days_of_cover <= max(maximum_days_of_cover, item.lead_time_days)
		or item.historical_stockouts > 0
	]
	return sorted(risks, key=lambda item: (item.days_of_cover, -item.historical_stockouts))


def replenishment_needs(data: RetailData) -> list[InventoryInsight]:
	"""Return items whose current stock is at or below the reorder level.

	Days of cover and lead time are useful for identifying risks, but they should
	not alone trigger a replenishment order when stock is still above the reorder
	level.
	"""

	needs = [
		item
		for item in inventory_levels(data)
		if item.current_stock <= item.reorder_level
	]
	return sorted(needs, key=lambda item: (item.current_stock, item.days_of_cover))


def slow_moving_products(data: RetailData) -> list[SlowMovingProduct]:
	"""Return products in the bottom 25% of total units sold."""

	performance = {item.product_id: item for item in product_performance(data)}
	current_by_product: dict[int, list[float]] = defaultdict(lambda: [0, 0.0])
	count_by_product: dict[int, int] = defaultdict(int)
	for item in data.inventory_current:
		current_by_product[item.product_id][0] += item.current_stock_on_hand
		current_by_product[item.product_id][1] += item.days_of_cover
		count_by_product[item.product_id] += 1

	sales_volumes = sorted(item.units_sold for item in performance.values())
	threshold = _quantile(sales_volumes, 0.25)
	result = []
	for item in performance.values():
		if item.units_sold <= threshold:
			result.append(
				SlowMovingProduct(
					product_id=item.product_id,
					product_name=item.product_name,
					category=item.category,
					units_sold=item.units_sold,
					revenue=item.revenue,
					current_stock_units=int(current_by_product[item.product_id][0]),
					days_of_cover=round(
						current_by_product[item.product_id][1]
						/ count_by_product[item.product_id],
						1,
					),
				)
			)
	return sorted(result, key=lambda item: (item.units_sold, -item.current_stock_units))


def _quantile(values: list[int], percentile: float) -> float:
	"""Return a linearly interpolated quantile without a pandas dependency."""

	if not values:
		return 0.0
	if not 0 <= percentile <= 1:
		raise ValueError("percentile must be between 0 and 1")
	if len(values) == 1:
		return float(values[0])

	position = (len(values) - 1) * percentile
	lower_index = int(position)
	upper_index = min(lower_index + 1, len(values) - 1)
	weight = position - lower_index
	return values[lower_index] + (values[upper_index] - values[lower_index]) * weight


def _historical_stockouts(data: RetailData) -> Counter[tuple[int, int]]:
	return Counter(
		(item.store_id, item.product_id)
		for item in data.inventory_history
		if item.stockout_flag
	)


def _latest_inventory_history(data: RetailData) -> dict[tuple[int, int], object]:
	latest: dict[tuple[int, int], object] = {}
	for item in data.inventory_history:
		key = (item.store_id, item.product_id)
		previous = latest.get(key)
		if previous is None or (item.sale_date, item.sale_id) > (previous.sale_date, previous.sale_id):
			latest[key] = item
	return latest
