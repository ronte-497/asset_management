from django.contrib import admin
from .models import WorkOrder

# Register your models here.
@admin.register(WorkOrder)
class WorkOrderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'title',
        'asset',
        'assigned_to',
        'priority',
        'status',
        'cost',
        'created_at'
    )
    list_filter = ('status', 'priority', 'created_at')
    search_fields = ('title', 'description', 'asset__name', 'asset__asset_tag')
    ordering = ('-created_at',)