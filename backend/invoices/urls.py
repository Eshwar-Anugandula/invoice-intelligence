from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UploadInvoice, InvoiceViewSet

router = DefaultRouter()
router.register(r'invoices', InvoiceViewSet, basename='invoice')

urlpatterns = [
    path('upload/', UploadInvoice.as_view(), name='upload_invoice'),
    path('', include(router.urls)),
]
