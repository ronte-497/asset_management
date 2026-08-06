import uuid
from django.db import models
from apps.accounts.models import Organization

class Category(models.Model):
    """
    Categorizes assets (e.g., HVAC, Electrical, Biomedical, IT).
    Scoped per organization so clients can define their own structure.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization, 
        on_delete=models.CASCADE, 
        related_name='asset_categories'
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Categories"
        unique_together = ('organization', 'name')

    def __str__(self):
        return f"{self.name} ({self.organization.name})"


class Location(models.Model):
    """
    Physical placement of equipment (e.g., Building A - Floor 2 - Room 204).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization, 
        on_delete=models.CASCADE, 
        related_name='locations'
    )
    name = models.CharField(max_length=150)
    building = models.CharField(max_length=100, blank=True)
    floor = models.CharField(max_length=50, blank=True)

    class Meta:
        unique_together = ('organization', 'name')

    def __str__(self):
        return f"{self.name} - {self.organization.name}"


class Asset(models.Model):
    """
    Core equipment record tracking lifecycle, status, and maintenance parameters.
    """
    class Status(models.TextChoices):
        OPERATIONAL = 'OPERATIONAL', 'Operational'
        NEEDS_MAINTENANCE = 'NEEDS_MAINTENANCE', 'Needs Maintenance'
        UNDER_REPAIR = 'UNDER_REPAIR', 'Under Repair'
        DECOMMISSIONED = 'DECOMMISSIONED', 'Decommissioned'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization, 
        on_delete=models.CASCADE, 
        related_name='assets'
    )
    category = models.ForeignKey(
        Category, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='assets'
    )
    location = models.ForeignKey(
        Location, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='assets'
    )

    name = models.CharField(max_length=255)
    serial_number = models.CharField(max_length=100, unique=True)
    asset_tag = models.CharField(
        max_length=50, 
        unique=True, 
        help_text="Custom internal barcoding/tagging ID"
    )
    
    status = models.CharField(
        max_length=20, 
        choices=Status.choices, 
        default=Status.OPERATIONAL
    )
    purchase_date = models.DateField(null=True, blank=True)
    purchase_cost = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        null=True, 
        blank=True
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"[{self.asset_tag}] {self.name}"
    
    class Meta:
        ordering = ['-created_at']