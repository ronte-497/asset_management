import os
import uuid

from django.conf import settings
from django.db import models

from apps.assets.models import Asset


class WorkOrder(models.Model):
    """
    Tracks servicing, repairs, and inspections for individual assets.
    """
    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        CRITICAL = 'CRITICAL', 'Emergency / Critical'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Explicit tenant isolation
    organization = models.ForeignKey(
        'accounts.Organization', 
        on_delete=models.CASCADE, 
        related_name='work_orders'
    )
    
    asset = models.ForeignKey(
        Asset, 
        on_delete=models.CASCADE, 
        related_name='work_orders'
    )
    
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='assigned_work_orders',
        help_text="Technician assigned to complete this work order"
    )
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_work_orders',
        help_text="User who reported/created this work order"
    )

    title = models.CharField(max_length=255)
    description = models.TextField()
    priority = models.CharField(
        max_length=20, 
        choices=Priority.choices, 
        default=Priority.MEDIUM
    )
    status = models.CharField(
        max_length=20, 
        choices=Status.choices, 
        default=Status.OPEN
    )
    
    cost = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0.00,
        help_text="Cost of parts/labor for this repair"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"WO-{self.id.hex[:6].upper()}: {self.title} ({self.get_status_display()})"


def work_order_attachment_path(instance, filename):
    """
    Generates dynamic upload path for tenant media segregation safely.
    """
    org_id = "default"
    wo_id = getattr(instance, 'work_order_id', None) or 'general'

    # Safely retrieve organization_id without unnecessary DB queries if cached
    if hasattr(instance, 'work_order') and instance.work_order:
        org_id = getattr(instance.work_order, 'organization_id', 'default')
    elif getattr(instance, 'organization_id', None):
        org_id = instance.organization_id

    # Strictly ensure relative path output (no leading slash)
    path = f"uploads/tenant_{org_id}/work_orders/{wo_id}/{filename}"
    return path.lstrip('/')


class WorkOrderAttachment(models.Model):
    work_order = models.ForeignKey(
        'maintenance.WorkOrder', 
        on_delete=models.CASCADE, 
        related_name='attachments'
    )
    file = models.FileField(upload_to=work_order_attachment_path,max_length=255,)
    description = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True
    )
    
    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"Attachment for WO #{self.work_order_id} - {self.file.name}"