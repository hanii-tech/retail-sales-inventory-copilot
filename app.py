"""Streamlit orchestrator and user interface for the retail copilot."""

from __future__ import annotations

import argparse
from dataclasses import asdict, is_dataclass
import re
import subprocess
import sys
from typing import Any

import streamlit as st

from analytics import (
	replenishment_needs,
	sales_summary,
	slow_moving_products,
	stockout_risks,
)
from data_loader import RetailData, load_data
from gemini_service import GeminiServiceError, generate_response
from query_engine import UnknownQuestionError, recognize_question


@st.cache_resource
def get_data() -> RetailData:
	"""Load and validate the source tables once per Streamlit session."""

	return load_data()


def _apply_styles() -> None:
	"""Apply consistent typography and spacing to the Streamlit dashboard."""

	st.markdown(
		"""
		<style>
		@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');

		:root {
			--app-font: 'DM Sans', 'Segoe UI', sans-serif;
		}

		html, body, [class*="css"], .stApp {
			font-family: var(--app-font) !important;
		}

		.stApp h1, .stApp h2, .stApp h3 {
			font-family: var(--app-font) !important;
			font-weight: 700;
			letter-spacing: 0;
		}

		.stMetric label {
			font-size: 0.85rem;
			font-weight: 600;
		}

		.stMetric [data-testid="stMetricValue"] {
			font-size: 1.7rem;
			line-height: 1.2;
			font-weight: 700;
		}

		[data-testid="stDataFrame"] {
			font-size: 0.88rem;
		}
		</style>
		""",
		unsafe_allow_html=True,
	)


def _records_for_display(result: Any, limit: int = 10) -> list[dict[str, Any]]:
	if not isinstance(result, (list, tuple)):
		return []
	label_overrides = {
		"product_id": "Product ID",
		"product_name": "Product",
		"store_id": "Store ID",
		"store_name": "Store",
		"current_stock": "Stock",
		"reorder_level": "Reorder Level",
		"days_of_cover": "Days of Cover",
		"lead_time_days": "Lead Time (Days)",
		"historical_stockouts": "Historical Stockouts",
		"current_stock_units": "Current Stock",
		"units_sold": "Units Sold",
		"category": "Category",
		"revenue": "Revenue",
		"profit": "Profit",
		"recommendation": "Action",
	}
	rows = []
	for item in result[:limit]:
		values = asdict(item) if is_dataclass(item) else {"value": item}
		rows.append({label_overrides.get(key, key.replace("_", " ").title()): value for key, value in values.items()})
	return rows


def _evidence_text(result: Any, limit: int = 10) -> str:
	if isinstance(result, (list, tuple)):
		items = result[:limit]
		return "\n\n".join(_format_result(item) for item in items) or "No matching results."
	return str(result)


def _format_result(result: Any) -> str:
	"""Convert analytics dataclasses into concise manager-readable evidence."""

	if not is_dataclass(result):
		return str(result)
	fields = asdict(result)
	labels = {
		"product_id": "Product ID",
		"product_name": "Product",
		"store_id": "Store ID",
		"store_name": "Store",
		"city": "City",
		"category": "Category",
		"units_sold": "Units sold",
		"revenue": "Revenue",
		"profit": "Profit",
		"current_stock": "Stock",
		"reorder_level": "Reorder level",
		"days_of_cover": "Days of cover",
		"lead_time_days": "Lead time",
		"historical_stockouts": "Historical stockouts",
		"recommendation": "Action",
		"current_stock_units": "Current stock",
	}
	return " | ".join(f"{labels.get(key, key.replace('_', ' ').title())}: {value}" for key, value in fields.items())


def _deterministic_fallback(intent_name: str, result: Any) -> str:
	if isinstance(result, (list, tuple)) and not result:
		return "No matching records were found."
	if intent_name == "sales_summary":
		return (
			f"Total units sold: {result.total_units:,}\n"
			f"Revenue: ${result.total_revenue:,.2f}\n"
			f"Gross profit: ${result.total_profit:,.2f}\n"
			f"Profit margin: {result.profit_margin:.1%}"
		)
	return _format_result(result) if is_dataclass(result) else _evidence_text(result)


def _clean_answer_for_display(answer: str) -> str:
	"""Normalize malformed emphasis and glued words from model output."""

	cleaned = answer.replace("∗", "*").replace("`", "")
	cleaned = cleaned.replace("**", "").replace("__", "")
	cleaned = re.sub(r"([,;:)])(?=[A-Za-z])", r"\1 ", cleaned)
	cleaned = re.sub(
		r"(?<=[A-Za-z0-9])(?=(?:and|each|followed|above|below|with|for|from|into|to|is|was)\b)",
		" ",
		cleaned,
		flags=re.IGNORECASE,
	)
	cleaned = re.sub(r"(?<=[A-Za-z])(?=\d|\()", " ", cleaned)
	cleaned = re.sub(r" {2,}", " ", cleaned)
	return cleaned.strip()


def _show_dashboard(data: RetailData) -> None:
	st.subheader("Dashboard")
	summary = sales_summary(data)
	needs = replenishment_needs(data)
	risks = stockout_risks(data)
	slow_movers = slow_moving_products(data)

	metric_columns = st.columns(4)
	metric_columns[0].metric("Units sold", f"{summary.total_units:,}")
	metric_columns[1].metric("Revenue", f"${summary.total_revenue:,.2f}")
	metric_columns[2].metric("Replenishment needs", len(needs))
	metric_columns[3].metric("Stockout risks", len(risks))

	with st.expander("Products needing replenishment", expanded=True):
		st.dataframe(_records_for_display(needs), use_container_width=True, hide_index=True)
	with st.expander("Stockout risks"):
		st.dataframe(_records_for_display(risks), use_container_width=True, hide_index=True)
	with st.expander("Slow-moving products"):
		st.dataframe(_records_for_display(slow_movers), use_container_width=True, hide_index=True)


def _show_chat(data: RetailData) -> None:
	st.subheader("Ask the copilot")
	if "conversation" not in st.session_state:
		st.session_state.conversation = []

	for message in st.session_state.conversation:
		with st.chat_message(message["role"]):
			st.markdown(message["content"])

	question = st.chat_input("Ask about sales, inventory, or replenishment")
	if not question or not question.strip():
		return

	st.session_state.conversation.append({"role": "user", "content": question.strip()})
	with st.chat_message("user"):
		st.markdown(question.strip())

	with st.chat_message("assistant"):
		try:
			intent = recognize_question(question)
			result = intent.function(data)
			try:
				answer = generate_response(question, result)
			except GeminiServiceError as error:
				answer = (
					f"Gemini is currently unavailable ({error}). Here are the deterministic results "
					f"for **{intent.name.replace('_', ' ')}**:\n\n"
					f"```text\n{_deterministic_fallback(intent.name, result)}\n```"
				)
		except UnknownQuestionError as error:
			answer = str(error)
		except Exception:
			answer = "I could not process that question right now. Please try again."
		st.markdown(_clean_answer_for_display(answer))

	st.session_state.conversation.append({"role": "assistant", "content": answer})


def main() -> None:
	st.set_page_config(page_title="Retail Sales and Inventory Copilot", layout="wide")
	_apply_styles()
	st.title("Retail Sales and Inventory Copilot")
	st.caption("Decision support for sales, inventory, and replenishment.")

	try:
		data = get_data()
	except Exception as error:
		st.error(f"The retail data could not be loaded: {error}")
		st.stop()

	_show_dashboard(data)
	_show_chat(data)


def _run_streamlit() -> int:
	"""Launch this file through Streamlit for hackathon-style execution."""

	parser = argparse.ArgumentParser(description="Run the Retail Sales and Inventory Copilot.")
	parser.add_argument("--port", type=int, default=8000, help="Port for the Streamlit server.")
	parser.add_argument("--host", default="0.0.0.0", help="Host interface for the Streamlit server.")
	args, unknown_args = parser.parse_known_args()
	if unknown_args:
		parser.error(f"unrecognized arguments: {' '.join(unknown_args)}")

	command = [
		sys.executable,
		"-m",
		"streamlit",
		"run",
		__file__,
		"--server.port",
		str(args.port),
		"--server.address",
		args.host,
	]
	return subprocess.call(command)


if __name__ == "__main__":
	if st.runtime.exists():
		main()
	else:
		sys.exit(_run_streamlit())
