from rest_framework import viewsets, permissions, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from django.utils import timezone
from django.db.models import Count, Sum
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema

from apps.accounts.permissions import IsTenantAdmin, IsTechnicianOrHigher
from apps.assets.models import Asset
from .models import WorkOrder, WorkOrderAttachment
from .serializers import WorkOrderSerializer, WorkOrderAttachmentSerializer


class WorkOrderViewSet(viewsets.ModelViewSet):
    serializer_class = WorkOrderSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'priority', 'asset']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'priority', 'updated_at']
    ordering = ['-created_at']

    def get_permissions(self):
        # Only Tenant Admins can delete work orders
        if self.action == 'destroy':
            return [permissions.IsAuthenticated(), IsTenantAdmin()]
        
        # Technicians, Managers, and Admins can create or modify work orders
        if self.action in ['create', 'update', 'partial_update']:
            return [permissions.IsAuthenticated(), IsTechnicianOrHigher()]
            
        # Any authenticated tenant user can view work orders
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return WorkOrder.objects.all().select_related(
                'asset', 'created_by', 'assigned_to', 'organization'
            ).prefetch_related('attachments')

        user_org = getattr(user, 'organization', None)
        if not user_org:
            return WorkOrder.objects.none()

        return (
            WorkOrder.objects
            .filter(organization=user_org)
            .select_related('asset', 'created_by', 'assigned_to', 'organization')
            .prefetch_related('attachments')
        )

    def perform_create(self, serializer):
        work_order = serializer.save(
            organization=self.request.user.organization,
            created_by=self.request.user
        )
        self._sync_asset_status(work_order)

    def perform_update(self, serializer):
        work_order = serializer.save()
        
        # Automatically mark completed timestamp when status changes to COMPLETED
        if work_order.status == WorkOrder.Status.COMPLETED and not work_order.completed_at:
            work_order.completed_at = timezone.now()
            work_order.save(update_fields=['completed_at'])

        self._sync_asset_status(work_order)

    def _sync_asset_status(self, work_order):
        """Helper to keep Asset status aligned with Work Order lifecycle."""
        asset = work_order.asset
        if not asset:
            return

        if work_order.status == WorkOrder.Status.IN_PROGRESS:
            asset.status = Asset.Status.UNDER_REPAIR
            asset.save(update_fields=['status'])
        elif work_order.status == WorkOrder.Status.COMPLETED:
            asset.status = Asset.Status.OPERATIONAL
            asset.save(update_fields=['status'])
        elif (
            work_order.priority in [WorkOrder.Priority.HIGH, WorkOrder.Priority.CRITICAL] 
            and work_order.status == WorkOrder.Status.OPEN
        ):
            asset.status = Asset.Status.NEEDS_MAINTENANCE
            asset.save(update_fields=['status'])


class MaintenanceDashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Maintenance Dashboard Metrics",
        description="Returns maintenance work order summaries and asset status metrics for the tenant.",
        responses={200: dict}
    )
    def get(self, request):
        user_org = getattr(request.user, 'organization', None)
        if not user_org:
            return Response(
                {
                    "work_order_summary": {"by_status": {}, "by_priority": {}, "total_count": 0, "total_cost": 0.0},
                    "asset_summary": {"by_status": {}, "total_assets": 0}
                },
                status=200
            )

        # Work orders scoped to tenant
        tenant_work_orders = WorkOrder.objects.filter(organization=user_org)
        
        # Assets scoped to tenant
        tenant_assets = Asset.objects.filter(organization=user_org)
        
        # 1. Status Breakdown
        status_counts = tenant_work_orders.values('status').annotate(total=Count('id'))
        status_summary = {item['status']: item['total'] for item in status_counts}

        # 2. Priority Breakdown
        priority_counts = tenant_work_orders.values('priority').annotate(total=Count('id'))
        priority_summary = {item['priority']: item['total'] for item in priority_counts}

        # 3. Total Maintenance Expenditure
        total_cost = tenant_work_orders.aggregate(total=Sum('cost'))['total'] or 0.00

        # 4. Asset Operational Health
        asset_counts = tenant_assets.values('status').annotate(total=Count('id'))
        asset_summary = {item['status']: item['total'] for item in asset_counts}

        data = {
            "work_order_summary": {
                "by_status": status_summary,
                "by_priority": priority_summary,
                "total_count": tenant_work_orders.count(),
                "total_cost": float(total_cost)
            },
            "asset_summary": {
                "by_status": asset_summary,
                "total_assets": tenant_assets.count()
            }
        }

        return Response(data, status=200)


class WorkOrderAttachmentViewSet(viewsets.ModelViewSet):
    serializer_class = WorkOrderAttachmentSerializer
    parser_classes = (MultiPartParser, FormParser)

    def get_permissions(self):
        if self.action == 'destroy':
            return [permissions.IsAuthenticated(), IsTenantAdmin()]
        return [permissions.IsAuthenticated(), IsTechnicianOrHigher()]

    def get_queryset(self):
        user_org = getattr(self.request.user, 'organization', None)
        if not user_org:
            return WorkOrderAttachment.objects.none()

        return (
            WorkOrderAttachment.objects
            .filter(work_order__organization=user_org)
            .select_related('work_order', 'uploaded_by')
        )

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)