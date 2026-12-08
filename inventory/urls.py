
from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("upload/", views.upload_csv, name="upload_csv"),
    path("products/", views.products, name="products"),
    path("recommendations/", views.recommendations, name="recommendations"),
    path("forecast/", views.demand_forecast, name="forecast"),
    path("download-sample/", views.download_sample, name="download_sample"),
]
