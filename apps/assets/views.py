from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsTenantAdmin, ReadOnlyOrManager
from .models import Category, Location, Asset
from .serializers import CategorySerializer, LocationSerializer, AssetSerializer

class AssetViewSet(viewsets.ModelViewSet):
    serializer_class = AssetSerializer

    def get_permissions(self):
        # Only Tenant Admins or Superusers can delete assets
        if self.action == 'destroy':
            return [IsAuthenticated(), IsTenantAdmin()]
            
        # Managers & Admins can create/edit assets; Technicians have read-only access
        return [IsAuthenticated(), ReadOnlyOrManager()]

    def get_queryset(self):
        # Multi-Tenant Isolation: Users only see assets belonging to their organization
        user = self.request.user
        if user.is_superuser:
            return Asset.objects.all()
        return Asset.objects.filter(organization=user.organization)

    def perform_create(self, serializer):
        # Automatically tie new assets to the logged-in user's organization
        serializer.save(organization=self.request.user.organization)