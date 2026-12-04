PS03 – Retail: Sales and Inventory Copilot

# Retail Sales and Inventory Copilot

## Description

An AI-powered decision-support tool that helps retail store managers analyze sales and inventory through natural-language questions. Python performs the deterministic analytics, while Gemini provides concise, evidence-based explanations and recommendations for sales trends, inventory levels, replenishment, stockout risks, and slow-moving products.

## Problem Statement

Retail store managers need to make decisions using sales and inventory data,
but important signals are often spread across multiple files and are difficult
to interpret quickly. The manager needs answers to questions such as:

- Which products sell the most?
- Which products need replenishment?
- Which products may run out of stock?
- How are sales trending?
- Which products are slow-moving?
- Which stores need attention?

The goal is to provide a decision-support copilot for sales, inventory, and
replenishment decisions. This is more than a generic chatbot: every answer is
grounded in deterministic calculations from the retail data.


## Solution

The application combines Python analytics with Gemini explanations. Python
loads and validates the source tables, recognizes the manager's question,
calculates the relevant business evidence, and then optionally asks Gemini to
explain that evidence in concise manager-friendly language.

When Gemini is unavailable, the application still displays the deterministic
Python result. This keeps the core decision support usable without an API call.


## Features

- Streamlit dashboard for key sales and inventory indicators
- Total units sold, revenue, and replenishment-risk metrics
- Product and store performance rankings
- Daily and monthly sales trends
- Current inventory and days-of-cover analysis
- Stockout-risk identification
- Replenishment recommendations based on reorder levels
- Bottom-25% slow-moving product analysis
- Natural-language question routing without requiring Gemini for calculation
- Gemini explanations grounded in analytics evidence
- Conversation history during the current Streamlit session
- Friendly handling for empty, unknown, or failed requests


## Architecture

```text
┌─────────────────────┐
│    STORE MANAGER    │
│ Natural-language Q. │
└──────────┬──────────┘
           ▼
┌─────────────────────┐
│       app.py        │
│ Streamlit UI +      │
│ Application Flow    │
└──────────┬──────────┘
           ▼
┌─────────────────────┐
│  query_engine.py    │
│ Intent Recognition  │
│ & Query Routing     │
└──────────┬──────────┘
           ▼
┌─────────────────────┐
│    analytics.py     │
│ Deterministic       │
│ Sales & Inventory   │
│ Analytics           │
└──────────┬──────────┘
           │
        Evidence
           ▼
┌─────────────────────┐
│ gemini_service.py   │
│ Evidence-Grounded   │
│ AI Explanation      │
└──────────┬──────────┘
           ▼
┌─────────────────────┐
│       GEMINI        │
│ Natural-Language    │
│ Response            │
└──────────┬──────────┘
           ▼
┌─────────────────────┐
│    STORE MANAGER    │
│ Insights + Actions  │
└─────────────────────┘

DATA
┌─────────────────────┐
│  data_loader.py     │
│ CSV → RetailData    │
└──────────┬──────────┘
           ▼
┌─────────────────────┐
│       data/         │
│ Products • Stores   │
│ Sales • Inventory   │
└─────────────────────┘
```

### Module Responsibilities

- `data_loader.py`: loads and validates the five source CSV files and returns
	one typed `RetailData` object.
- `analytics.py`: calculates sales, trend, product, store, inventory,
	stockout, replenishment, days-of-cover, and slow-moving insights.
- `query_engine.py`: maps manager wording to the appropriate analytics
	function. It does not call Gemini.
- `gemini_service.py`: sends the original question and deterministic evidence
	to Gemini for explanation. It does not calculate business results.
- `app.py`: orchestrates loading, dashboard rendering, chat, session history,
	and error handling.


## How Python Analytics and Gemini Work

For a question such as:

```text
Which products need reordering?
```

the flow is:

1. `query_engine.py` recognizes phrases such as `reorder`, `replenish`, or
	 `restock`.
2. A specific intent phrase routes directly to its analytics function. Broad
	 keywords such as `sales` return related intent suggestions and ask the
	 manager to clarify; questions matching multiple intents do the same.
3. It selects `analytics.replenishment_needs()`.
4. Python returns products whose current stock is at or below their reorder
	 level.
5. `gemini_service.py` sends the question and those results to Gemini.
6. Gemini explains the supplied evidence without inventing new numbers or
	 recommendations.

Important calculations remain deterministic:

```text
Opening Stock + Units Received - Units Sold = Closing Stock
Days of Cover = Current Stock / Average Daily Sales
Replenishment Need when Current Stock <= Reorder Level
Slow-Moving Products = Products in the bottom 25% of units sold
```

## Dataset Description

The source data is stored in the `data/` directory as five purpose-specific
CSV files:

| File | Contents |
| --- | --- |
| `products.csv` | Product names, categories, costs, and prices |
| `stores.csv` | Store names, cities, locations, and opening dates |
| `sales.csv` | 60,000 sales transactions with units, revenue, and profit |
| `inventory_history.csv` | 60,000 dated inventory movement records |
| `inventory_current.csv` | Current stock for each store/product pair |

The dataset contains 12 products, 4 stores, 48 store/product inventory pairs,
and sales dated throughout 2025. The loader validates required columns, data
types, IDs, foreign-key references, sales calculations, inventory arithmetic,
stockout flags, and current-versus-latest historical stock.


## Supported Questions

### Sales and Trends

```text
How much did we sell?
What is our total revenue?
How much profit did we make?
What are our daily sales?
Show monthly sales trends.
How are sales trending?
```

### Products and Stores

```text
Which product is our best seller?
Which products sell the most?
Which products generate the most revenue?
Which store sells the most?
Which stores perform best?
Compare stores.
```

### Inventory and Replenishment

```text
What is our current inventory?
Which products need reordering?
What should we restock?
Which products are at risk?
Which products may run out?
How many days of cover do we have?
Which products are slow-moving?
Which products are not selling?
```

Question recognition is currently deterministic and phrase-based. Unsupported
questions receive a clear message instead of an invented answer.


## Setup

From the project directory on Windows PowerShell:

```powershell
cd C:\Projects\retail-sales-inventory-copilot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run the application on the required port:

```powershell
python app.py --port 8000
```

Open the application at:

```text
http://localhost:8000
```

The direct `python app.py` launcher starts Streamlit internally, so the
hackathon command does not need to be changed to `streamlit run app.py`.


## Gemini API Key Setup

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set your key:

```text
GEMINI_API_KEY=your-gemini-api-key
```

Restart the application after changing the key. `.env` is excluded by
`.gitignore`; never commit a real API key. If the key is missing or Gemini
fails, the application shows the deterministic analytics result instead.


## Example Questions and Responses

### Question: How much did we sell?

Example deterministic result:

```text
Total units sold: 191,403
Revenue: $5,983,010.97
Gross profit: $3,360,846.97
Profit margin: 56.2%
```

Gemini can turn this evidence into a concise explanation for the manager, but
it must not change the numbers.

### Question: Which products need reordering?

Example evidence:

```text
Remote Control Car
Store: Central Toy Hub
Stock: 7
Reorder Level: 8
Days of Cover: 0.3
Lead Time: 4 days
Action: Place replenishment order
```

### Question: What are our daily sales?

This question is routed to daily aggregation and returns dated results such as
`2025-01-01`, rather than only monthly totals.


## Testing

Run the test suite with:

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

The tests cover data-driven analytics, question routing, and Gemini service
success and failure behavior.


## Limitations

- Question recognition is deterministic phrase matching, not unrestricted
	natural-language understanding.
- The current Gemini integration explains evidence; it does not make
	independent forecasts or override Python calculations.
- Replenishment recommendations are rule-based and use reorder levels and
	days of cover. They are not purchase-order quantities.
- The dataset does not include supplier capacity, order costs, promotions,
	holidays, returns, customer segments, or regional demand factors.
- The app keeps conversation history only for the current Streamlit session.
- Gemini responses require a valid API key and network access.


## Screenshots

### Dashboard
![Dashboard](screenshots/dashboard.png)

### Sales Analysis
![Sales Analysis](screenshots/sales_query.png)

### Replenishment Insights
![Replenishment](screenshots/replenishment_query.png)

### Stockout Risk
![Stockout Risk](screenshots/stockout_risk.png)

## Synthetic-Data Disclosure

The retail data included in this repository is synthetic and deterministic. It
was created for the PS03 hackathon prototype and is not real company data.
Inventory movement, sales transactions, product attributes, store attributes,
and replenishment signals should not be treated as operational records or
production forecasts. The dataset is intended to demonstrate the architecture,
analytics workflow, and manager-facing copilot experience.


## Author 

Harini T
