from rest_framework import serializers
from django.utils import timezone

from .models import WorkOrder, WorkOrderAttachment
from apps.assets.models import Asset


class WorkOrderAttachmentSerializer(serializers.ModelSerializer):
    uploaded_by = serializers.ReadOnlyField(source='uploaded_by.email')

    class Meta:
        model = WorkOrderAttachment
        fields = ['id', 'work_order', 'file', 'description', 'uploaded_at', 'uploaded_by']
        read_only_fields = ['id', 'uploaded_at', 'uploaded_by']

    def validate_work_order(self, value):
        """Ensure users cannot attach files to work orders outside their organization."""
        request = self.context.get('request')
        if request and hasattr(request, 'user') and not request.user.is_superuser:
            user_org_id = getattr(request.user, 'organization_id', None)
            if not user_org_id or value.organization_id != user_org_id:
                raise serializers.ValidationError("Cannot attach files to a work order outside your organization.")
        return value


class WorkOrderSerializer(serializers.ModelSerializer):
    asset_name = serializers.ReadOnlyField(source='asset.name')
    assigned_to_username = serializers.ReadOnlyField(source='assigned_to.username')
    created_by_username = serializers.ReadOnlyField(source='created_by.username')
    
    # Nested read-only list of attachments
    attachments = WorkOrderAttachmentSerializer(many=True, read_only=True)

    class Meta:
        model = WorkOrder
        fields = [
            'id', 'organization', 'asset', 'asset_name', 
            'assigned_to', 'assigned_to_username', 'created_by', 'created_by_username',
            'title', 'description', 'priority', 'status', 'cost',
            'created_at', 'updated_at', 'completed_at', 'attachments'
        ]
        read_only_fields = [
            'id', 'organization', 'created_by', 
            'created_at', 'updated_at', 'completed_at'
        ]

    def validate_asset(self, value):
        request = self.context.get('request')
        if request and hasattr(request, 'user') and not request.user.is_superuser:
            if value.organization != request.user.organization:
                raise serializers.ValidationError("Selected asset does not belong to your organization.")
        return value

    def validate_assigned_to(self, value):
        if value is None:
            return value

        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            user_org = getattr(request.user, 'organization', None)
            if value.organization != user_org:
                raise serializers.ValidationError(
                    "You cannot assign work orders to users outside your organization."
                )
        return value

    def update(self, instance, validated_data):
        new_status = validated_data.get('status', instance.status)

        if new_status == WorkOrder.Status.COMPLETED and instance.status != WorkOrder.Status.COMPLETED:
            validated_data['completed_at'] = timezone.now()
            
            asset = validated_data.get('asset', instance.asset)
            if asset:
                asset.status = Asset.Status.OPERATIONAL
                asset.save(update_fields=['status'])

        elif new_status != WorkOrder.Status.COMPLETED and instance.status == WorkOrder.Status.COMPLETED:
            validated_data['completed_at'] = None

        return super().update(instance, validated_data)