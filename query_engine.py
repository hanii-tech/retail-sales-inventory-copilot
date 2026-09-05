"""Deterministic routing from manager questions to analytics functions."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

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
from data_loader import RetailData


class UnknownQuestionError(ValueError):
	"""Raised when a manager question does not match a supported intent."""


@dataclass(frozen=True, slots=True)
class QueryIntent:
	"""The intent and analytics function selected for a manager question."""

	name: str
	function: Callable[..., Any]


def _daily_sales_trend(data: RetailData) -> list[Any]:
	"""Calculate daily sales for questions that explicitly request daily data."""

	return sales_trend(data, period="day")


_ROUTES: tuple[tuple[str, tuple[str, ...], Callable[..., Any]], ...] = (
	("replenishment_needs", ("reorder", "replenish", "restock", "buy more", "place an order"), replenishment_needs),
	("stockout_risks", ("stockout", "stock out", "run out", "at risk", "risk", "going out of stock", ), stockout_risks),
	("slow_moving_products", ("slow moving", "slow-moving", "not moving", "not selling", "dead stock", "low selling products", "poor selling products", "least selling products"), slow_moving_products),
	("daily_sales_trend", ("daily", "per day", "each day", "day by day"), _daily_sales_trend),
	("sales_trend", ("trend", "trending", "over time", "month by month", "monthly"), sales_trend),
	("product_performance", ("top product", "best product", "best seller", "best-selling", "products sell", "products selling", "product performance", "highest selling products", "best performing products"), product_performance),
	("store_performance", ("top store", "best store", "stores sell", "store performance", "store comparison", "highest selling store", "best performing store", "highest selling store", "compare stores" ), store_performance),
	("days_of_cover", ("days of cover", "how long will store last", "stock coverage", "how long will stock last", "days of stock", "how many days will stock last"), days_of_cover),
	("inventory_levels", ("inventory", "stock level", "stock levels", "current stock", "how much stock", "stock availability", "available stock", "stock status", "what stock do we have", "stocks left in the stores", ), inventory_levels),
	("sales_summary", ("how much did we sell", "total sales", "sales summary", "revenue", "profit", "sales performance", "total units sold", "overall sales", "overall revenue", "total profit", "overall profit"), sales_summary),
)


def _normalize(question: str) -> str:
	return re.sub(r"\s+", " ", question.casefold().strip())


def recognize_question(question: str) -> QueryIntent:
	"""Recognize a supported manager question without calling an AI service."""

	if not isinstance(question, str) or not question.strip():
		raise UnknownQuestionError("Please enter a manager question.")

	normalized = _normalize(question)
	for name, phrases, function in _ROUTES:
		if any(phrase in normalized for phrase in phrases):
			return QueryIntent(name=name, function=function)
	raise UnknownQuestionError(
		"I do not recognize that question yet. Ask about sales, trends, products, "
		"stores, inventory, stockout risks, days of cover, replenishment, or slow-moving products."
	)


def run_query(question: str, data: RetailData) -> Any:
	"""Route *question* and execute the selected analytics function."""

	intent = recognize_question(question)
	return intent.function(data)