from rest_framework import serializers
from .models import Category, Location, Asset

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'description']


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ['id', 'name', 'building', 'floor']


class AssetSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source='category.name')
    location_name = serializers.ReadOnlyField(source='location.name')

    class Meta:
        model = Asset
        fields = [
            'id', 'organization', 'name', 'serial_number', 'asset_tag',
            'category', 'category_name', 'location', 'location_name',
            'status', 'purchase_date', 'purchase_cost', 'created_at'
        ]
        read_only_fields = ['organization', 'created_at']