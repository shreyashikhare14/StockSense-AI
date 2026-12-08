
import pandas as pd
import numpy as np
import joblib

from pathlib import Path

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

DATA_PATH = BASE_DIR / "data" / "historical_sales.csv"

MODEL_PATH = BASE_DIR / "data" / "demand_model.pkl"


# --------------------------------------------------
# 2. LOAD HISTORICAL SALES
# --------------------------------------------------

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Historical sales file not found: {DATA_PATH}"
    )

df = pd.read_csv(DATA_PATH)

required_columns = [
    "product",
    "date",
    "units_sold"
]

missing = [
    col for col in required_columns
    if col not in df.columns
]

if missing:
    raise ValueError(
        f"Missing CSV columns: {missing}"
    )

df["date"] = pd.to_datetime(
    df["date"],
    errors="coerce"
)

df["units_sold"] = pd.to_numeric(
    df["units_sold"],
    errors="coerce"
)

df = df.dropna(
    subset=required_columns
).copy()

if (df["units_sold"] < 0).any():
    raise ValueError("Sales cannot be negative.")

df = df.sort_values(
    ["product", "date"]
).copy()

print("Historical sales data loaded!")
print("Total records:", len(df))
print("Products:", df["product"].nunique())


# --------------------------------------------------
# 3. CREATE MACHINE LEARNING FEATURES
# --------------------------------------------------

df["day_of_week"] = (
    df["date"].dt.day_of_week
)

df["day_of_year"] = (
    df["date"].dt.day_of_year
)

df["month"] = (
    df["date"].dt.month
)

# Previous day sales
df["lag_1"] = (
    df.groupby("product")["units_sold"]
    .shift(1)
)

# Sales seven days ago
df["lag_7"] = (
    df.groupby("product")["units_sold"]
    .shift(7)
)

# Previous seven-day average
df["rolling_7"] = (
    df.groupby("product")["units_sold"]
    .transform(
        lambda x: x.shift(1).rolling(7).mean()
    )
)

df = df.dropna().copy()


# --------------------------------------------------
# 4. SELECT FEATURES AND TARGET
# --------------------------------------------------

features = [
    "product",
    "day_of_week",
    "day_of_year",
    "month",
    "lag_1",
    "lag_7",
    "rolling_7"
]

X = df[features]

y = df["units_sold"]


# --------------------------------------------------
# 5. CHRONOLOGICAL TRAIN-TEST SPLIT
# --------------------------------------------------

cutoff_date = (
    df["date"].max() -
    pd.Timedelta(days=30)
)

train_mask = df["date"] <= cutoff_date

test_mask = df["date"] > cutoff_date

X_train = X.loc[train_mask]
X_test = X.loc[test_mask]

y_train = y.loc[train_mask]
y_test = y.loc[test_mask]

if X_train.empty or X_test.empty:
    raise ValueError(
        "Not enough historical data for training and testing."
    )


# --------------------------------------------------
# 6. PREPROCESSING
# --------------------------------------------------

preprocessor = ColumnTransformer(
    transformers=[
        (
            "product_encoder",
            OneHotEncoder(
                handle_unknown="ignore"
            ),
            ["product"]
        )
    ],
    remainder="passthrough"
)


# --------------------------------------------------
# 7. RANDOM FOREST MODEL
# --------------------------------------------------

model = Pipeline(
    steps=[
        ("preprocessor", preprocessor),

        (
            "regressor",
            RandomForestRegressor(
                n_estimators=200,
                random_state=42,
                min_samples_leaf=2,
                n_jobs=-1
            )
        )
    ]
)


# --------------------------------------------------
# 8. TRAIN MODEL
# --------------------------------------------------

print("\nTraining Random Forest model...")

model.fit(
    X_train,
    y_train
)

print("Model training completed!")


# --------------------------------------------------
# 9. MODEL EVALUATION
# --------------------------------------------------

predictions = model.predict(X_test)

predictions = np.maximum(
    predictions,
    0
)

mae = mean_absolute_error(
    y_test,
    predictions
)

rmse = np.sqrt(
    mean_squared_error(
        y_test,
        predictions
    )
)

print("\n========== MODEL PERFORMANCE ==========")

print(f"MAE: {mae:.2f}")

print(f"RMSE: {rmse:.2f}")

print("Training records:", len(X_train))

print("Testing records:", len(X_test))

print("=======================================")


# --------------------------------------------------
# 10. SAVE TRAINED MODEL
# --------------------------------------------------

MODEL_PATH.parent.mkdir(
    parents=True,
    exist_ok=True
)

joblib.dump(
    model,
    MODEL_PATH
)

print("\nModel saved successfully!")

print("Location:", MODEL_PATH)
