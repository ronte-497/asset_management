"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from apps.assets.views import AssetViewSet
from apps.assets.dashboard_views import OrganizationDashboardView

# Root router for non-maintenance apps
router = DefaultRouter()
router.register(r'assets', AssetViewSet, basename='asset')

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # OpenAPI Schema & Documentation Endpoints
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/docs/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # JWT Authentication Endpoints
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Dashboard Endpoints
    path('api/dashboard/', OrganizationDashboardView.as_view(), name='organization-dashboard'),
    
    # Maintenance App Endpoints
    path('api/', include('apps.maintenance.urls')),

    # Core Assets Router
    path('api/', include(router.urls)),
    
    # DRF Browsable API Login
    path('api-auth/', include('rest_framework.urls')),
]