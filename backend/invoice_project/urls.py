"""Project URL routing.

Exposes:
- /admin/ — Django admin
- /api/invoices/ — our app endpoints (upload + read-only viewset)
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/invoices/", include("invoices.urls")),
]
