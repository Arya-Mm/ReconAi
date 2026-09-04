# ReconAI

AI Finance Reconciliation Controller.

## Setup

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Mac/Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

## Generate Demo Data

```bash
python generate_data.py
```

## Configuration

Copy `.env.example` to `.env` and fill in your LLM details.

```bash
cp .env.example .env
```

## Run Application

```bash
streamlit run app.py
```
