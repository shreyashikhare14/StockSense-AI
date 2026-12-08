# StockSense AI — Django + MySQL Inventory Decision Support

**Vertical:** Industries  
**Purpose:** Help small retailers reduce stock-outs, expiry waste and over-purchasing using CSV-driven inventory analysis.

## Included functionality
- Django web application with Bootstrap responsive interface.
- CSV inventory upload and validation.
- Database persistence using SQLite by default; MySQL configurable through environment variables.
- Product-level demand estimates, days-of-cover risk, reorder quantities and purchase cost.
- Near-expiry watchlist and estimated expiry exposure.
- Estimated overstock value and potential lost sales.
- Product dashboard and rule-based recommendations.
- Sample CSV download and Django admin.

## Requirements
- Python 3.10+
- For MySQL mode: MySQL Server 8.x and a database created by you.

## Quick start on Windows
1. Extract the ZIP.
2. Open the folder containing `manage.py` in VS Code.
3. Double-click `START_StockSense.bat`, or run:
```powershell
py -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
4. Visit `http://127.0.0.1:8000/`.
5. Upload inventory CSV from the Upload CSV page. Download the sample CSV from the same page.

## MySQL configuration
SQLite is the default so the app can be tested immediately. To switch to MySQL:

1. Create a database in MySQL:
```sql
CREATE DATABASE stocksense_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
2. Copy `.env.example` to `.env` and set:
```ini
DB_ENGINE=mysql
DB_NAME=stocksense_db
DB_USER=root
DB_PASSWORD=your_actual_mysql_password
DB_HOST=127.0.0.1
DB_PORT=3306
```
3. Install packages and run migrations:
```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
The project reads database settings from environment variables if your shell loads them. For local Windows use, set variables in PowerShell before running:
```powershell
$env:DB_ENGINE="mysql"
$env:DB_NAME="stocksense_db"
$env:DB_USER="root"
$env:DB_PASSWORD="your_actual_mysql_password"
$env:DB_HOST="127.0.0.1"
$env:DB_PORT="3306"
python manage.py migrate
python manage.py runserver
```
Never commit your real `.env` or database password to GitHub.

## CSV schema
Required headers:
`product,category,current_stock,unit_cost,selling_price,daily_sales,expiry_date,supplier_lead_days`

- Numeric fields must be non-negative.
- Dates use `YYYY-MM-DD`; expiry may be blank.
- Each row represents one product or batch.
- Uploading a new CSV replaces the current inventory rows.

A sample dataset is included at `data/sample_inventory.csv` and can also be downloaded in the application.

## Transparent calculation approach
- Forecast demand = recent average daily sales × selected 30-day baseline horizon.
- Days of cover = current stock ÷ daily sales.
- High stock-out risk = days of cover less than or equal to supplier lead time.
- Target stock = daily sales × (supplier lead time + planning horizon + safety days).
- Reorder quantity = max(target stock − current stock, 0).
- Expiry and excess inventory amounts are estimates from stock, demand and unit cost.

**Important limitation:** The starter version uses a transparent baseline estimate, not a trained machine-learning forecasting model. A proper ML forecast requires dated historical sales per product. The rules and estimates are decision support, not guaranteed predictions or audited financial results.

## Run tests / checks
```powershell
python manage.py check
python manage.py test
```

## Hackathon publication and deployment
- Push the project to a public GitHub repository.
- Deploy to a supported Django host with a managed MySQL database, environment variables, static-file configuration and HTTPS.
- Set `DJANGO_DEBUG=False`, a secure `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, and database environment variables for production.
- Test CSV upload, calculations and the public deployment before submitting.
This ZIP does not create a GitHub repository or deploy the app automatically; those steps require your accounts.
