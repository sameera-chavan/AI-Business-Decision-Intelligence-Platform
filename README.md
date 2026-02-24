# AI Business Decision Intelligence Platform

Phase 1 product implementation of an AI-assisted decision intelligence platform.

## What this app does

Upload three CSV files (sales, customer, marketing) and the system returns:

- Sales forecasting for future periods.
- Churn prediction summary.
- Revenue optimization scenarios showing recommended pricing/marketing adjustments.
- Interactive React dashboard with KPIs, forecast chart, and scenario table.

## Architecture

- **Backend:** FastAPI + scikit-learn (`backend/`)
- **Frontend:** React + Vite + Recharts (`frontend/`)
- **Deployment target:** AWS (can deploy with ECS/Fargate, App Runner, or EC2)

## Run locally

### 1) Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2) Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend defaults to `http://localhost:8000`. Override with:

```bash
VITE_API_URL=http://your-api-url npm run dev
```

## API endpoint

`POST /analyze` with multipart files:

- `sales_csv`
- `customer_csv`
- `marketing_csv`

Health check:

- `GET /health`

## Sample data

Use files in `data-samples/` to test quickly.
