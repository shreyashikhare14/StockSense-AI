
import pandas as pd
import numpy as np


REQUIRED = [
    "product",
    "category",
    "current_stock",
    "unit_cost",
    "selling_price",
    "daily_sales",
    "expiry_date",
    "supplier_lead_days"
]


# --------------------------------------------------
# 1. VALIDATE CSV DATA
# --------------------------------------------------

def validate_frame(df):

    missing = [c for c in REQUIRED if c not in df.columns]

    if missing:
        return [f"Missing columns: {', '.join(missing)}"]

    if df.empty:
        return ["CSV contains no data rows."]

    numeric_columns = [
        "current_stock",
        "unit_cost",
        "selling_price",
        "daily_sales",
        "supplier_lead_days"
    ]

    for c in numeric_columns:

        values = pd.to_numeric(df[c], errors="coerce")

        if values.isna().any():
            return [f"{c} must contain numeric values."]

        if not np.isfinite(values).all():
            return [f"{c} must contain valid finite numbers."]

        if (values < 0).any():
            return [f"{c} cannot contain negative values."]

    if df["product"].isna().any():
        return ["Product names cannot be blank."]

    if df["product"].astype(str).str.strip().eq("").any():
        return ["Product names cannot be blank."]

    return []


# --------------------------------------------------
# 2. INVENTORY ANALYSIS
# --------------------------------------------------

def analyse(df, horizon=30, safety_days=5, default_lead=7):

    d = df.copy()

    # Convert numeric columns
    numeric_columns = [
        "current_stock",
        "unit_cost",
        "selling_price",
        "daily_sales",
        "supplier_lead_days"
    ]

    for c in numeric_columns:

        d[c] = pd.to_numeric(
            d[c],
            errors="coerce"
        ).fillna(0)

    # Ensure stock and lead values are non-negative
    d["current_stock"] = d["current_stock"].clip(lower=0)
    d["daily_sales"] = d["daily_sales"].clip(lower=0)
    d["unit_cost"] = d["unit_cost"].clip(lower=0)
    d["selling_price"] = d["selling_price"].clip(lower=0)
    d["supplier_lead_days"] = d["supplier_lead_days"].clip(lower=0)

    # Convert expiry date
    d["expiry_date"] = pd.to_datetime(
        d["expiry_date"],
        errors="coerce"
    )

    today = pd.Timestamp.today().normalize()

    # --------------------------------------------------
    # 3. DEMAND ESTIMATION
    # --------------------------------------------------

    # Current baseline:
    # daily_sales is treated as average daily demand.
    # This is a baseline estimate, not a trained ML model.

    d["avg_daily_sales"] = d["daily_sales"]

    d["forecast_daily_demand"] = d["avg_daily_sales"]

    d["forecast_demand"] = np.ceil(
        d["forecast_daily_demand"] * horizon
    ).astype(int)

    # --------------------------------------------------
    # 4. SUPPLIER LEAD TIME
    # --------------------------------------------------

    lead = np.where(
        d["supplier_lead_days"] > 0,
        d["supplier_lead_days"],
        default_lead
    )

    # --------------------------------------------------
    # 5. STOCK-OUT RISK DETECTION
    # --------------------------------------------------

    d["days_of_cover"] = np.where(
        d["forecast_daily_demand"] > 0,
        d["current_stock"] / d["forecast_daily_demand"],
        np.inf
    )

    d["risk"] = np.where(
        d["days_of_cover"] <= lead,
        "High",
        np.where(
            d["days_of_cover"] <= lead + safety_days,
            "Medium",
            "Low"
        )
    )

    # --------------------------------------------------
    # 6. PURCHASE RECOMMENDATION
    # --------------------------------------------------

    # Target stock covers supplier lead time
    # and additional safety stock.

    d["target_stock"] = np.ceil(
        d["forecast_daily_demand"] *
        (lead + safety_days)
    ).astype(int)

    d["reorder_qty"] = np.maximum(
        d["target_stock"] - d["current_stock"],
        0
    ).astype(int)

    d["reorder_cost"] = (
        d["reorder_qty"] * d["unit_cost"]
    ).round(2)

    # --------------------------------------------------
    # 7. OVERSTOCK DETECTION
    # --------------------------------------------------

    cover_window = (
        d["forecast_daily_demand"] *
        (horizon + lead + safety_days) * 1.5
    )

    d["excess_units"] = np.maximum(
        d["current_stock"] - cover_window,
        0
    )

    d["excess_value"] = (
        d["excess_units"] * d["unit_cost"]
    ).round(2)

    # --------------------------------------------------
    # 8. EXPIRY MONITORING
    # --------------------------------------------------

    d["expiry_days"] = (
        d["expiry_date"] - today
    ).dt.days

    # Expected quantity sold before expiry
    d["expected_sales_before_expiry"] = (
        d["forecast_daily_demand"] *
        d["expiry_days"].clip(lower=0).fillna(0)
    )

    # Quantity expected to remain unsold at expiry
    d["expiry_risk_units"] = np.where(
        d["expiry_date"].notna(),

        np.minimum(
            d["current_stock"],
            np.maximum(
                d["current_stock"] -
                d["expected_sales_before_expiry"],
                0
            )
        ),

        0
    )

    d["expiry_risk_units"] = (
        d["expiry_risk_units"].clip(
            lower=0,
            upper=d["current_stock"]
        )
    )

    # Estimated cost of inventory at risk of expiry
    d["expiry_risk_cost"] = (
        d["expiry_risk_units"] * d["unit_cost"]
    ).round(2)

    # Products expiring within the next 30 days
    expiry = d[
        d["expiry_date"].notna() &
        (d["expiry_days"] >= 0) &
        (d["expiry_days"] <= 30)
    ].copy()

    expiry = expiry[
        [
            "product",
            "current_stock",
            "expiry_date",
            "expiry_days",
            "expiry_risk_units",
            "expiry_risk_cost"
        ]
    ].sort_values("expiry_days")

    # --------------------------------------------------
    # 9. POTENTIAL LOST SALES ESTIMATION
    # --------------------------------------------------

    # Estimates demand that cannot be fulfilled
    # during supplier lead time.

    d["lost_sales_units"] = np.maximum(
        d["forecast_daily_demand"] * lead -
        d["current_stock"],
        0
    )

    d["lost_sales_value"] = (
        d["lost_sales_units"] * d["selling_price"]
    ).round(2)

    # --------------------------------------------------
    # 10. BUSINESS RECOMMENDATIONS
    # --------------------------------------------------

    recommendations = []

    for _, r in d.iterrows():

        product_name = r["product"]

        # Stock-out recommendation
        if r["risk"] == "High":

            recommendations.append(
                f"URGENT: {product_name} has only "
                f"{r['days_of_cover']:.1f} days of stock cover. "
                f"Consider ordering {int(r['reorder_qty'])} units."
            )

        # Expiry recommendation
        if (
            pd.notna(r["expiry_date"]) and
            0 <= r["expiry_days"] <= 30
        ):

            recommendations.append(
                f"EXPIRY: Prioritise selling {product_name}; "
                f"its listed batch expires in "
                f"{int(r['expiry_days'])} days. "
                f"Estimated at-risk stock: "
                f"{int(r['expiry_risk_units'])} units "
                f"(₹{r['expiry_risk_cost']:.2f})."
            )

        # Overstock recommendation
        if r["excess_units"] >= 1:

            recommendations.append(
                f"OVERSTOCK: Consider pausing or reducing "
                f"the next order for {product_name}; "
                f"estimated excess is "
                f"{int(r['excess_units'])} units."
            )

    if not recommendations:

        recommendations = [
            "No critical risks found. Continue monitoring stock and sales."
        ]

    # --------------------------------------------------
    # 11. DASHBOARD SUMMARY
    # --------------------------------------------------

    summary = {

        "products": int(
            d["product"].nunique()
        ),

        "stockout": int(
            (d["risk"] == "High").sum()
        ),

        "near_expiry": int(
            len(expiry)
        ),

        "excess_value": float(
            d["excess_value"].sum()
        ),

        "expiry_value": float(
            expiry["expiry_risk_cost"].sum()
        ) if not expiry.empty else 0.0,

        "lost_sales": float(
            d["lost_sales_value"].sum()
        ),

        "total_reorder_cost": float(
            d["reorder_cost"].sum()
        )
    }

    # --------------------------------------------------
    # 12. RETURN RESULTS
    # --------------------------------------------------

    return d, expiry, recommendations, summary
