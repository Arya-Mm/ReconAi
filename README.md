# ReconAI

Matches a company's ledger against payment-processor settlements and bank records, the month-end reconciliation finance teams usually do by hand in spreadsheets.

Clear cases are decided by deterministic rules. Only the ambiguous ones go to an LLM, and a policy layer decides whether its answer can be accepted. Anything uncertain lands in a human review queue, and every decision is logged with its reason.

## How a run works

Each run goes through four passes, from strictest to loosest:

| Pass | Method | Example |
|---|---|---|
| 1. Exact | Same amount and same payment reference | `INV-1042`, $1,250.00 on both sides |
| 2. Rules | Same reference, explained difference | Processor took a fee of up to 3%, or settled up to 5 days later |
| 3. Fuzzy | Weighted score: amount 30%, reference 35%, name 20%, date 15% (RapidFuzz) | `Acme Corp.` vs `ACME CORPORATION`, one digit off in the reference |
| 4. Splits | One ledger entry paid in several settlements | A $3,000 invoice paid as $2,000 + $1,000 |

Fuzzy scores of 85 or more are accepted. Scores from 65 to 84, and split-payment candidates, go to the AI reviewer.

### The AI reviewer, and its limits

- Runs at temperature 0 and must answer in strict JSON: decision, confidence, relationship (one-to-one, split, refund, fee) and evidence.
- Told that transaction fields are untrusted data, so text inside a memo can't change its instructions.
- Its answer is checked by a policy engine before anything is accepted:
  - confidence below 80 → human review
  - amounts more than 10% apart → human review, whatever the AI said
- With no API key configured, every candidate goes to human review. Nothing is guessed.

### Anomaly checks

Flags transactions over 50,000, payments with no reference, and references used more than once (possible duplicate submissions).

## Screens

A Streamlit app in two steps: load data, then run reconciliation. Results show:

- control health: match rate, reconciled volume, open exceptions, value recovered by the AI pass, and how many matches each method produced
- AI decisions, with confidence and reasons
- reconciled transactions
- the exceptions and human-review queue
- detected anomalies
- the audit log, downloadable as CSV, with a run ID and the pass, confidence and reason behind every decision

`fastapi_app.py` also serves static HTML versions of the overview, dashboard and exceptions views.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python generate_data.py          # synthetic ledger, settlement and bank files with planted edge cases
cp .env.example .env             # optional: any OpenAI-compatible endpoint for the AI pass
streamlit run app.py
```

`.env` settings: `LLM_API_KEY`, `LLM_BASE_URL` (any OpenAI-compatible API) and `LLM_MODEL`.

## Code map

| File | Role |
|---|---|
| `ingestion.py` | Loads the three sources |
| `normalization.py` | Cleans names, references, dates and amounts into one shape |
| `rules.py` | Pass 1 and pass 2 rules |
| `matcher.py` | Runs the four passes and scores fuzzy candidates |
| `ai_adjudicator.py` | LLM review of ambiguous candidates |
| `decision_engine.py` | Policy checks on AI decisions |
| `anomaly.py` | Anomaly detection |
| `audit.py` | Per-run decision log |
| `generate_data.py` | Synthetic data with fees, lags, splits, typos and duplicates |
| `app.py` | Streamlit interface |

## Stack

Python, pandas, RapidFuzz, Streamlit, FastAPI, any OpenAI-compatible LLM.
