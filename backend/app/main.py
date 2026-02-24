from __future__ import annotations

from io import StringIO
from typing import Literal

import numpy as np
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel
from sklearn.linear_model import LinearRegression, LogisticRegression

app = FastAPI(title="AI Business Decision Intelligence Platform API")


class ForecastPoint(BaseModel):
    period: int
    predicted_sales: float


class ForecastResponse(BaseModel):
    baseline_mean_sales: float
    forecast: list[ForecastPoint]


class ChurnSummary(BaseModel):
    total_customers: int
    predicted_churners: int
    churn_rate: float


class OptimizationSuggestion(BaseModel):
    price_adjustment_pct: float
    marketing_adjustment_pct: float
    projected_revenue_delta_pct: float
    rationale: str


class DashboardResponse(BaseModel):
    forecast: ForecastResponse
    churn: ChurnSummary
    optimization: list[OptimizationSuggestion]


def _read_csv(file: UploadFile) -> pd.DataFrame:
    try:
        contents = file.file.read().decode("utf-8")
        frame = pd.read_csv(StringIO(contents))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Invalid CSV for {file.filename}") from exc
    if frame.empty:
        raise HTTPException(status_code=400, detail=f"{file.filename} is empty")
    return frame


def _sales_forecast(sales_df: pd.DataFrame, periods: int = 6) -> ForecastResponse:
    if "sales" not in sales_df.columns:
        raise HTTPException(status_code=400, detail="Sales CSV must contain a 'sales' column")

    y = sales_df["sales"].astype(float).values
    x = np.arange(len(y)).reshape(-1, 1)
    model = LinearRegression().fit(x, y)

    future_idx = np.arange(len(y), len(y) + periods).reshape(-1, 1)
    predictions = model.predict(future_idx)
    forecast_points = [
        ForecastPoint(period=int(len(y) + i + 1), predicted_sales=float(round(v, 2)))
        for i, v in enumerate(predictions)
    ]
    return ForecastResponse(
        baseline_mean_sales=float(round(float(np.mean(y)), 2)),
        forecast=forecast_points,
    )


def _churn_prediction(customer_df: pd.DataFrame) -> ChurnSummary:
    if "churned" not in customer_df.columns:
        raise HTTPException(status_code=400, detail="Customer CSV must contain a 'churned' column")

    feature_cols = [c for c in customer_df.columns if c != "churned"]
    if not feature_cols:
        raise HTTPException(status_code=400, detail="Customer CSV needs at least one feature besides 'churned'")

    x = customer_df[feature_cols].select_dtypes(include=[np.number]).fillna(0)
    if x.shape[1] == 0:
        raise HTTPException(status_code=400, detail="Customer features must be numeric")

    y = customer_df["churned"].astype(int)
    model = LogisticRegression(max_iter=200).fit(x, y)
    predicted = model.predict(x)

    churners = int(predicted.sum())
    total = int(len(predicted))
    return ChurnSummary(
        total_customers=total,
        predicted_churners=churners,
        churn_rate=float(round(churners / total, 3)),
    )


def _revenue_optimization(
    sales_df: pd.DataFrame,
    marketing_df: pd.DataFrame,
    objective: Literal["profit", "revenue"] = "profit",
) -> list[OptimizationSuggestion]:
    if "sales" not in sales_df.columns or "price" not in sales_df.columns:
        raise HTTPException(status_code=400, detail="Sales CSV must include 'sales' and 'price' columns")
    if "spend" not in marketing_df.columns:
        raise HTTPException(status_code=400, detail="Marketing CSV must include a 'spend' column")

    avg_price = float(sales_df["price"].mean())
    avg_sales = float(sales_df["sales"].mean())
    avg_marketing = float(marketing_df["spend"].mean())

    elasticity = -0.9
    marketing_lift = 0.35

    scenarios = [(-5, 10), (0, 15), (3, -10)]
    results: list[OptimizationSuggestion] = []
    for price_delta, mkt_delta in scenarios:
        demand_change = elasticity * (price_delta / 100)
        marketing_change = marketing_lift * (mkt_delta / 100)
        projected_volume = avg_sales * (1 + demand_change + marketing_change)
        projected_revenue = projected_volume * avg_price * (1 + price_delta / 100)
        baseline_revenue = avg_sales * avg_price
        delta = ((projected_revenue - baseline_revenue) / baseline_revenue) * 100

        rationale = (
            f"{objective.title()} optimization: adjust price {price_delta}% and marketing {mkt_delta}% "
            f"from an average spend of ${avg_marketing:,.0f}."
        )
        results.append(
            OptimizationSuggestion(
                price_adjustment_pct=float(price_delta),
                marketing_adjustment_pct=float(mkt_delta),
                projected_revenue_delta_pct=float(round(delta, 2)),
                rationale=rationale,
            )
        )

    return sorted(results, key=lambda r: r.projected_revenue_delta_pct, reverse=True)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze", response_model=DashboardResponse)
def analyze_data(
    sales_csv: UploadFile = File(...),
    customer_csv: UploadFile = File(...),
    marketing_csv: UploadFile = File(...),
) -> DashboardResponse:
    sales_df = _read_csv(sales_csv)
    customer_df = _read_csv(customer_csv)
    marketing_df = _read_csv(marketing_csv)

    forecast = _sales_forecast(sales_df)
    churn = _churn_prediction(customer_df)
    optimization = _revenue_optimization(sales_df, marketing_df)

    return DashboardResponse(forecast=forecast, churn=churn, optimization=optimization)
