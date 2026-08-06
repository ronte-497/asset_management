from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.maintenance.views import (
    WorkOrderViewSet,
    MaintenanceDashboardView,
    WorkOrderAttachmentViewSet,
)

router = DefaultRouter()
router.register(r'work-orders', WorkOrderViewSet, basename='workorder')
router.register(r'work-order-attachments', WorkOrderAttachmentViewSet, basename='workorder-attachment')

urlpatterns = [
    # Dedicated dashboard endpoint MUST come before router.urls
    path('work-orders/dashboard/', MaintenanceDashboardView.as_view(), name='maintenance-dashboard'),
    
    # Router paths for work-orders and attachments CRUD
    path('', include(router.urls)),
]