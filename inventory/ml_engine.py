
import joblib
import pandas as pd
import numpy as np

from pathlib import Path


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "data" / "demand_model.pkl"
HISTORY_PATH = BASE_DIR / "data" / "historical_sales.csv"

_model = None


# Load trained model
def load_model():

    global _model

    if _model is None:

        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Model not found: {MODEL_PATH}"
            )

        _model = joblib.load(MODEL_PATH)

    return _model


# Load historical sales
def load_history():

    if not HISTORY_PATH.exists():
        raise FileNotFoundError(
            f"Sales history not found: {HISTORY_PATH}"
        )

    df = pd.read_csv(HISTORY_PATH)

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce"
    )

    df["units_sold"] = pd.to_numeric(
        df["units_sold"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["product", "date", "units_sold"]
    )

    return df.sort_values("date")


# Predict future demand
def predict_product_demand(product, days=30):

    if not isinstance(days, int) or not 1 <= days <= 90:
        raise ValueError(
            "Days must be between 1 and 90."
        )

    model = load_model()

    history = load_history()

    product_history = history[
        history["product"].astype(str) == str(product)
    ].sort_values("date")

    if len(product_history) < 8:
        raise ValueError(
            f"Not enough sales history for {product}."
        )

    sales_history = (
        product_history["units_sold"]
        .astype(float)
        .tolist()
    )

    last_date = product_history["date"].max()

    results = []

    for i in range(1, days + 1):

        future_date = (
            last_date + pd.Timedelta(days=i)
        )

        input_data = pd.DataFrame([{

            "product": str(product),

            "day_of_week": future_date.day_of_week,

            "day_of_year": future_date.day_of_year,

            "month": future_date.month,

            "lag_1": sales_history[-1],

            "lag_7": sales_history[-7],

            "rolling_7": np.mean(sales_history[-7:])

        }])

        prediction = float(
            model.predict(input_data)[0]
        )

        prediction = max(0, prediction)

        results.append({

            "date": future_date,

            "predicted_sales": round(prediction, 2)

        })

        sales_history.append(prediction)

    result_df = pd.DataFrame(results)

    total_demand = float(
        result_df["predicted_sales"].sum()
    )

    return {

        "product": product,

        "forecast_days": days,

        "daily_predictions": result_df,

        "total_predicted_demand": round(
            total_demand, 2
        ),

        "average_daily_demand": round(
            total_demand / days, 2
        )
    }
