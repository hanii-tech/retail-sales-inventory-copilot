"""Load and validate the five retail source CSV files."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Callable, TypeVar


class DataLoadError(ValueError):
	"""Raised when a source CSV is missing, malformed, or inconsistent."""


@dataclass(frozen=True, slots=True)
class Product:
	product_id: int
	product_name: str
	product_category: str
	product_cost: float
	product_price: float


@dataclass(frozen=True, slots=True)
class Store:
	store_id: int
	store_name: str
	store_city: str
	store_location: str
	store_open_date: date


@dataclass(frozen=True, slots=True)
class Sale:
	sale_id: int
	sale_date: date
	store_id: int
	product_id: int
	units_sold: int
	sales_revenue: float
	gross_profit: float


@dataclass(frozen=True, slots=True)
class InventoryHistory:
	sale_id: int
	sale_date: date
	store_id: int
	product_id: int
	opening_stock: int
	units_received: int
	units_sold: int
	closing_stock: int
	reorder_level: int
	lead_time_days: int
	stockout_flag: bool


@dataclass(frozen=True, slots=True)
class CurrentInventory:
	store_id: int
	product_id: int
	current_stock_on_hand: int
	inventory_status: str
	days_of_cover: float
	replenishment_recommendation: str


@dataclass(frozen=True, slots=True)
class RetailData:
	"""All source tables, parsed into typed records and cross-validated."""

	products: list[Product]
	stores: list[Store]
	sales: list[Sale]
	inventory_history: list[InventoryHistory]
	inventory_current: list[CurrentInventory]

	@property
	def products_by_id(self) -> dict[int, Product]:
		return {product.product_id: product for product in self.products}

	@property
	def stores_by_id(self) -> dict[int, Store]:
		return {store.store_id: store for store in self.stores}


T = TypeVar("T")


def _read_csv(path: Path, required_columns: set[str]) -> list[dict[str, str]]:
	if not path.is_file():
		raise DataLoadError(f"Dataset not found: {path}")
	try:
		with path.open("r", newline="", encoding="utf-8-sig") as file:
			reader = csv.DictReader(file)
			actual_columns = set(reader.fieldnames or [])
			missing_columns = required_columns - actual_columns
			if missing_columns:
				missing = ", ".join(sorted(missing_columns))
				raise DataLoadError(f"{path.name} is missing columns: {missing}")
			return [dict(row) for row in reader]
	except OSError as error:
		raise DataLoadError(f"Could not read {path}: {error}") from error


def _text(row: dict[str, str], field: str, row_number: int, file_name: str) -> str:
	value = row.get(field, "").strip()
	if not value:
		raise DataLoadError(f"Empty {field} in {file_name}, row {row_number}")
	return value


def _int(row: dict[str, str], field: str, row_number: int, file_name: str) -> int:
	value = row.get(field, "")
	try:
		return int(value)
	except (TypeError, ValueError) as error:
		raise DataLoadError(
			f"Invalid integer for {field} in {file_name}, row {row_number}: {value!r}"
		) from error


def _float(row: dict[str, str], field: str, row_number: int, file_name: str) -> float:
	value = row.get(field, "")
	try:
		return float(value)
	except (TypeError, ValueError) as error:
		raise DataLoadError(
			f"Invalid number for {field} in {file_name}, row {row_number}: {value!r}"
		) from error


def _date(row: dict[str, str], field: str, row_number: int, file_name: str) -> date:
	value = row.get(field, "")
	try:
		return date.fromisoformat(value)
	except (TypeError, ValueError) as error:
		raise DataLoadError(
			f"Invalid date for {field} in {file_name}, row {row_number}: {value!r}"
		) from error


def _unique_ids(records: list[T], get_id: Callable[[T], int], file_name: str) -> None:
	ids = [get_id(record) for record in records]
	if len(ids) != len(set(ids)):
		raise DataLoadError(f"{file_name} contains duplicate IDs")


def _validate_nonnegative(value: int | float, field: str, file_name: str, row_number: int) -> None:
	if value < 0:
		raise DataLoadError(f"{field} cannot be negative in {file_name}, row {row_number}")


def load_data(data_dir: str | Path | None = None) -> RetailData:
	"""Load all five source CSVs from *data_dir* and validate their relationships."""

	directory = Path(data_dir) if data_dir is not None else Path(__file__).parent / "data"
	product_rows = _read_csv(
		directory / "products.csv",
		{"Product_ID", "Product_Name", "Product_Category", "Product_Cost", "Product_Price"},
	)
	store_rows = _read_csv(
		directory / "stores.csv",
		{"Store_ID", "Store_Name", "Store_City", "Store_Location", "Store_Open_Date"},
	)
	sales_rows = _read_csv(
		directory / "sales.csv",
		{"Sale_ID", "Sale_Date", "Store_ID", "Product_ID", "Units_Sold", "Sales_Revenue", "Gross_Profit"},
	)
	history_rows = _read_csv(
		directory / "inventory_history.csv",
		{
			"Sale_ID", "Sale_Date", "Store_ID", "Product_ID", "Opening_Stock",
			"Units_Received", "Units_Sold", "Closing_Stock", "Reorder_Level",
			"Lead_Time_Days", "Stockout_Flag",
		},
	)
	current_rows = _read_csv(
		directory / "inventory_current.csv",
		{
			"Store_ID", "Product_ID", "Current_Stock_On_Hand", "Inventory_Status",
			"Days_Of_Cover", "Replenishment_Recommendation",
		},
	)

	products = [
		Product(
			product_id=_int(row, "Product_ID", number, "products.csv"),
			product_name=_text(row, "Product_Name", number, "products.csv"),
			product_category=_text(row, "Product_Category", number, "products.csv"),
			product_cost=_float(row, "Product_Cost", number, "products.csv"),
			product_price=_float(row, "Product_Price", number, "products.csv"),
		)
		for number, row in enumerate(product_rows, start=2)
	]
	stores = [
		Store(
			store_id=_int(row, "Store_ID", number, "stores.csv"),
			store_name=_text(row, "Store_Name", number, "stores.csv"),
			store_city=_text(row, "Store_City", number, "stores.csv"),
			store_location=_text(row, "Store_Location", number, "stores.csv"),
			store_open_date=_date(row, "Store_Open_Date", number, "stores.csv"),
		)
		for number, row in enumerate(store_rows, start=2)
	]
	sales = [
		Sale(
			sale_id=_int(row, "Sale_ID", number, "sales.csv"),
			sale_date=_date(row, "Sale_Date", number, "sales.csv"),
			store_id=_int(row, "Store_ID", number, "sales.csv"),
			product_id=_int(row, "Product_ID", number, "sales.csv"),
			units_sold=_int(row, "Units_Sold", number, "sales.csv"),
			sales_revenue=_float(row, "Sales_Revenue", number, "sales.csv"),
			gross_profit=_float(row, "Gross_Profit", number, "sales.csv"),
		)
		for number, row in enumerate(sales_rows, start=2)
	]
	inventory_history = [
		InventoryHistory(
			sale_id=_int(row, "Sale_ID", number, "inventory_history.csv"),
			sale_date=_date(row, "Sale_Date", number, "inventory_history.csv"),
			store_id=_int(row, "Store_ID", number, "inventory_history.csv"),
			product_id=_int(row, "Product_ID", number, "inventory_history.csv"),
			opening_stock=_int(row, "Opening_Stock", number, "inventory_history.csv"),
			units_received=_int(row, "Units_Received", number, "inventory_history.csv"),
			units_sold=_int(row, "Units_Sold", number, "inventory_history.csv"),
			closing_stock=_int(row, "Closing_Stock", number, "inventory_history.csv"),
			reorder_level=_int(row, "Reorder_Level", number, "inventory_history.csv"),
			lead_time_days=_int(row, "Lead_Time_Days", number, "inventory_history.csv"),
			stockout_flag=_int(row, "Stockout_Flag", number, "inventory_history.csv") == 1,
		)
		for number, row in enumerate(history_rows, start=2)
	]
	inventory_current = [
		CurrentInventory(
			store_id=_int(row, "Store_ID", number, "inventory_current.csv"),
			product_id=_int(row, "Product_ID", number, "inventory_current.csv"),
			current_stock_on_hand=_int(row, "Current_Stock_On_Hand", number, "inventory_current.csv"),
			inventory_status=_text(row, "Inventory_Status", number, "inventory_current.csv"),
			days_of_cover=_float(row, "Days_Of_Cover", number, "inventory_current.csv"),
			replenishment_recommendation=_text(row, "Replenishment_Recommendation", number, "inventory_current.csv"),
		)
		for number, row in enumerate(current_rows, start=2)
	]

	_unique_ids(products, lambda item: item.product_id, "products.csv")
	_unique_ids(stores, lambda item: item.store_id, "stores.csv")
	_unique_ids(sales, lambda item: item.sale_id, "sales.csv")
	_unique_ids(inventory_history, lambda item: item.sale_id, "inventory_history.csv")

	product_ids = {item.product_id for item in products}
	store_ids = {item.store_id for item in stores}
	sale_by_id = {item.sale_id: item for item in sales}
	history_by_id = {item.sale_id: item for item in inventory_history}

	for number, product in enumerate(products, start=2):
		_validate_nonnegative(product.product_cost, "Product_Cost", "products.csv", number)
		_validate_nonnegative(product.product_price, "Product_Price", "products.csv", number)
		if product.product_price < product.product_cost:
			raise DataLoadError(f"Product_Price is below Product_Cost in products.csv, row {number}")

	for number, sale in enumerate(sales, start=2):
		_validate_nonnegative(sale.units_sold, "Units_Sold", "sales.csv", number)
		_validate_nonnegative(sale.sales_revenue, "Sales_Revenue", "sales.csv", number)
		_validate_nonnegative(sale.gross_profit, "Gross_Profit", "sales.csv", number)
		if sale.store_id not in store_ids or sale.product_id not in product_ids:
			raise DataLoadError(f"sales.csv has an unknown store/product reference, row {number}")
		product = next(item for item in products if item.product_id == sale.product_id)
		if round(sale.sales_revenue, 2) != round(sale.units_sold * product.product_price, 2):
			raise DataLoadError(f"Sales_Revenue does not match price and units in sales.csv, row {number}")
		if round(sale.gross_profit, 2) != round(sale.units_sold * (product.product_price - product.product_cost), 2):
			raise DataLoadError(f"Gross_Profit does not match cost, price, and units in sales.csv, row {number}")

	current_keys: set[tuple[int, int]] = set()
	latest_history: dict[tuple[int, int], InventoryHistory] = {}
	for number, item in enumerate(inventory_history, start=2):
		key = (item.store_id, item.product_id)
		if item.store_id not in store_ids or item.product_id not in product_ids:
			raise DataLoadError(f"inventory_history.csv has an unknown store/product reference, row {number}")
		if item.opening_stock < 0 or item.units_received < 0 or item.units_sold < 0 or item.closing_stock < 0:
			raise DataLoadError(f"Inventory values cannot be negative in inventory_history.csv, row {number}")
		if item.reorder_level < 0 or item.lead_time_days < 0:
			raise DataLoadError(f"Reorder level and lead time cannot be negative in inventory_history.csv, row {number}")
		if item.opening_stock + item.units_received - item.units_sold != item.closing_stock:
			raise DataLoadError(f"Inventory calculation is invalid in inventory_history.csv, row {number}")
		if item.stockout_flag != (item.closing_stock == 0):
			raise DataLoadError(f"Stockout_Flag is invalid in inventory_history.csv, row {number}")
		sale = sale_by_id.get(item.sale_id)
		if sale is None or (sale.sale_date, sale.store_id, sale.product_id, sale.units_sold) != (
			item.sale_date, item.store_id, item.product_id, item.units_sold
		):
			raise DataLoadError(f"inventory_history.csv does not match sales.csv for Sale_ID {item.sale_id}")
		current_keys.add(key)
		previous = latest_history.get(key)
		if previous is None or (item.sale_date, item.sale_id) > (previous.sale_date, previous.sale_id):
			latest_history[key] = item

	seen_current_keys: set[tuple[int, int]] = set()
	for number, item in enumerate(inventory_current, start=2):
		key = (item.store_id, item.product_id)
		if key in seen_current_keys:
			raise DataLoadError(f"inventory_current.csv contains duplicate store/product pair, row {number}")
		seen_current_keys.add(key)
		if item.store_id not in store_ids or item.product_id not in product_ids:
			raise DataLoadError(f"inventory_current.csv has an unknown store/product reference, row {number}")
		_validate_nonnegative(item.current_stock_on_hand, "Current_Stock_On_Hand", "inventory_current.csv", number)
		_validate_nonnegative(item.days_of_cover, "Days_Of_Cover", "inventory_current.csv", number)
		latest = latest_history.get(key)
		if latest is not None and item.current_stock_on_hand != latest.closing_stock:
			raise DataLoadError(
				f"Current stock does not match latest closing stock for store/product {key}"
			)

	if set(sale_by_id) != set(history_by_id):
		raise DataLoadError("sales.csv and inventory_history.csv do not contain the same Sale_ID values")
	if seen_current_keys != current_keys:
		raise DataLoadError("inventory_current.csv does not cover the inventory history store/product pairs")

	return RetailData(
		products=products,
		stores=stores,
		sales=sales,
		inventory_history=inventory_history,
		inventory_current=inventory_current,
	)


if __name__ == "__main__":
	data = load_data()
	print(
		f"Loaded {len(data.products)} products, {len(data.stores)} stores, "
		f"{len(data.sales)} sales, {len(data.inventory_history)} inventory movements, "
		f"and {len(data.inventory_current)} current inventory records."
	)
