from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from apps.accounts.models import Organization
from apps.assets.models import Asset

User = get_user_model()

class AssetMultiTenancyTestCase(TestCase):
    def setUp(self):
        # Create two distinct organizations
        self.org_a = Organization.objects.create(name="Company A", slug="company-a")
        self.org_b = Organization.objects.create(name="Company B", slug="company-b")

        # Create users for each organization
        self.user_a = User.objects.create_user(
            username="user_a",
            password="password123",
            organization=self.org_a
        )
        self.user_b = User.objects.create_user(
            username="user_b",
            password="password123",
            organization=self.org_b
        )

        # Create assets for each organization
        self.asset_a = Asset.objects.create(
            organization=self.org_a,
            name="Generator A",
            serial_number="GEN-001",
            asset_tag="TAG-A1"
        )
        self.asset_b = Asset.objects.create(
            organization=self.org_b,
            name="Turbine B",
            serial_number="TURB-002",
            asset_tag="TAG-B1"
        )

        self.client = APIClient()

    def test_tenant_a_cannot_see_tenant_b_assets(self):
        # Authenticate as User A
        self.client.force_authenticate(user=self.user_a)
        
        response = self.client.get('/api/assets/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify response contains Asset A but NOT Asset B
        results = response.data['results'] if 'results' in response.data else response.data
        asset_ids = [item['id'] for item in results]
        
        self.assertIn(str(self.asset_a.id), asset_ids)
        self.assertNotIn(str(self.asset_b.id), asset_ids)

    def test_tenant_b_cannot_see_tenant_a_assets(self):
        # Authenticate as User B
        self.client.force_authenticate(user=self.user_b)
        
        response = self.client.get('/api/assets/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        results = response.data['results'] if 'results' in response.data else response.data
        asset_ids = [item['id'] for item in results]
        
        self.assertIn(str(self.asset_b.id), asset_ids)
        self.assertNotIn(str(self.asset_a.id), asset_ids)