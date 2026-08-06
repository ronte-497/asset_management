from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum, Count, Q
from .models import Asset
from apps.maintenance.models import WorkOrder
from drf_spectacular.utils import extend_schema

class OrganizationDashboardView(APIView):
    
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        summary= "Organization Dashboard Metrics",
        description="Returns organization-level asset metrics and status breakdowns.",
        responses={200: dict}
    )

    def get(self, request, format=None):
        user = request.user
        
        # Superuser sees global data; regular tenant users are isolated
        if user.is_superuser:
            asset_qs = Asset.objects.all()
            work_order_qs = WorkOrder.objects.all()
        else:
            asset_qs = Asset.objects.filter(organization=user.organization)
            work_order_qs = WorkOrder.objects.filter(asset__organization=user.organization)

        # Asset breakdown by status
        total_assets = asset_qs.count()
        operational_count = asset_qs.filter(status=Asset.Status.OPERATIONAL).count()
        needs_maintenance_count = asset_qs.filter(status=Asset.Status.NEEDS_MAINTENANCE).count()
        under_repair_count = asset_qs.filter(status=Asset.Status.UNDER_REPAIR).count()
        decommissioned_count = asset_qs.filter(status=Asset.Status.DECOMMISSIONED).count()

        # Financial aggregations
        total_valuation = asset_qs.aggregate(total=Sum('purchase_cost'))['total'] or 0.00
        total_maintenance_spend = work_order_qs.aggregate(total=Sum('cost'))['total'] or 0.00

        # Work order lifecycle counts
        active_work_orders = work_order_qs.filter(
            Q(status=WorkOrder.Status.OPEN) | Q(status=WorkOrder.Status.IN_PROGRESS)
        ).count()
        completed_work_orders = work_order_qs.filter(status=WorkOrder.Status.COMPLETED).count()

        data = {
            "organization": user.organization.name if user.organization else "Global System View",
            "assets_summary": {
                "total_assets": total_assets,
                "operational": operational_count,
                "needs_maintenance": needs_maintenance_count,
                "under_repair": under_repair_count,
                "decommissioned": decommissioned_count,
            },
            "financial_summary": {
                "total_asset_valuation": float(total_valuation),
                "total_maintenance_expenditure": float(total_maintenance_spend),
            },
            "maintenance_summary": {
                "active_work_orders": active_work_orders,
                "completed_work_orders": completed_work_orders,
            }
        }

        return Response(data)