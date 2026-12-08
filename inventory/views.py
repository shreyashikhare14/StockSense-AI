
import io
import pandas as pd

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.db import transaction

from .models import InventoryItem
from .engine import REQUIRED, validate_frame, analyse
from .ml_engine import predict_product_demand


def _frame():
    qs = InventoryItem.objects.all().values(*REQUIRED)
    return pd.DataFrame(list(qs), columns=REQUIRED)


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

def dashboard(request):
    df = _frame()

    if df.empty:
        return render(
            request,
            "inventory/dashboard.html",
            {"empty": True, "count": 0}
        )

    data, expiry, recs, summary = analyse(df)

    return render(
        request,
        "inventory/dashboard.html",
        {
            "empty": False,
            "summary": summary,
            "data": data.to_dict("records"),
            "recommendations": recs[:12]
        }
    )


# --------------------------------------------------
# CSV UPLOAD
# --------------------------------------------------

def upload_csv(request):

    if request.method == "POST":

        f = request.FILES.get("csv_file")

        if not f or not f.name.lower().endswith(".csv"):
            messages.error(request, "Please choose a CSV file.")
            return redirect("upload_csv")

        try:
            df = pd.read_csv(f)

            errors = validate_frame(df)

            if errors:
                for e in errors:
                    messages.error(request, e)
                return redirect("upload_csv")

            df["expiry_date"] = pd.to_datetime(
                df["expiry_date"],
                errors="coerce"
            ).dt.date

            with transaction.atomic():

                InventoryItem.objects.all().delete()

                objs = []

                for _, r in df.iterrows():

                    exp = r["expiry_date"]

                    objs.append(
                        InventoryItem(
                            product=str(r["product"]),
                            category=str(r["category"]),
                            current_stock=int(float(r["current_stock"])),
                            unit_cost=float(r["unit_cost"]),
                            selling_price=float(r["selling_price"]),
                            daily_sales=float(r["daily_sales"]),
                            expiry_date=exp if pd.notna(exp) else None,
                            supplier_lead_days=int(
                                float(r["supplier_lead_days"])
                            )
                        )
                    )

                InventoryItem.objects.bulk_create(objs)

            messages.success(
                request,
                f"Successfully imported {len(objs)} inventory rows."
            )

            return redirect("dashboard")

        except Exception as e:
            messages.error(request, f"CSV import failed: {e}")
            return redirect("upload_csv")

    return render(request, "inventory/upload.html")


# --------------------------------------------------
# PRODUCTS
# --------------------------------------------------

def products(request):

    df = _frame()

    if df.empty:
        return render(
            request,
            "inventory/products.html",
            {"empty": True}
        )

    data, expiry, recs, summary = analyse(df)

    return render(
        request,
        "inventory/products.html",
        {
            "empty": False,
            "rows": data.to_dict("records")
        }
    )


# --------------------------------------------------
# RECOMMENDATIONS
# --------------------------------------------------

def recommendations(request):

    df = _frame()

    if df.empty:
        return render(
            request,
            "inventory/recommendations.html",
            {"empty": True}
        )

    data, expiry, recs, summary = analyse(df)

    return render(
        request,
        "inventory/recommendations.html",
        {
            "empty": False,
            "recommendations": recs,
            "expiry": expiry.to_dict("records")
        }
    )


# --------------------------------------------------
# ML DEMAND FORECAST
# --------------------------------------------------

def demand_forecast(request):

    df = _frame()

    if df.empty:
        return render(
            request,
            "inventory/forecast.html",
            {"empty": True}
        )

    products_list = df["product"].dropna().tolist()

    selected_product = request.GET.get(
        "product",
        products_list[0]
    )

    if selected_product not in products_list:
        selected_product = products_list[0]

    try:

        forecast_7 = predict_product_demand(
            selected_product,
            days=7
        )

        forecast_30 = predict_product_demand(
            selected_product,
            days=30
        )

        daily_predictions = (
            forecast_30["daily_predictions"]
        )

        chart_labels = [
            date.strftime("%d %b")
            for date in daily_predictions["date"]
        ]

        chart_values = (
            daily_predictions["predicted_sales"].tolist()
        )

        context = {
            "empty": False,
            "products": products_list,
            "selected_product": selected_product,
            "forecast_7": forecast_7,
            "forecast_30": forecast_30,
            "chart_labels": chart_labels,
            "chart_values": chart_values
        }

    except Exception as e:

        context = {
            "empty": False,
            "products": products_list,
            "selected_product": selected_product,
            "error": str(e)
        }

    return render(
        request,
        "inventory/forecast.html",
        context
    )


# --------------------------------------------------
# DOWNLOAD SAMPLE CSV
# --------------------------------------------------

def download_sample(request):

    rows = [
        ["Fresh Milk", "Dairy", 35, 28, 40, 14, "2026-12-11", 2],
        ["Yogurt Cup", "Dairy", 18, 18, 30, 9, "2026-12-13", 3],
        ["Brown Bread", "Bakery", 12, 22, 35, 8, "2026-12-10", 1],
        ["Basmati Rice 5kg", "Staples", 160, 260, 340, 3, "2027-08-05", 6],
        ["Cooking Oil 1L", "Staples", 24, 105, 135, 7, "2027-06-06", 5],
        ["Potato Chips", "Snacks", 90, 10, 20, 4, "2027-03-18", 4],
        ["Orange Juice", "Beverages", 8, 45, 65, 6, "2027-01-01", 4],
        ["Shampoo 200ml", "Personal Care", 75, 68, 99, 2, "", 7],
        ["Dish Soap", "Home Care", 14, 35, 55, 5, "", 5],
        ["Chocolate Bar", "Snacks", 110, 12, 25, 5, "2027-02-27", 4],
        ["Toothpaste", "Personal Care", 9, 42, 65, 4, "", 6],
        ["Instant Noodles", "Staples", 200, 9, 15, 6, "2027-05-12", 3],
    ]

    df = pd.DataFrame(rows, columns=REQUIRED)

    response = HttpResponse(
        df.to_csv(index=False),
        content_type="text/csv"
    )

    response["Content-Disposition"] = (
        'attachment; filename="stocksense_sample_inventory.csv"'
    )

    return response
