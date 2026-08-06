from django.contrib import admin
from .models import Category, Location, Asset

# Register your models here.
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'organization')
    list_filter = ('organization',)
    search_fields = ('name',)
    
@admin.register(Location)
class Locationadmin(admin.ModelAdmin):
    list_display = ('name', 'building', 'floor', 'organization')
    list_filter = ('organization',)
    search_fields = ('name', 'building')
    
@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display =(
        'asset_tag',
        'name',
        'organization',
        'category',
        'location',
        'status',
        'purchase_cost'
    )
    list_filter = ('status' , 'organization' , 'category')
    search_fields = ('name', 'serial_number', 'asset_tag')
    ordering = ('-created_at',)