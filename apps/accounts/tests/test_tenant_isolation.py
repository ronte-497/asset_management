from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from apps.accounts.models import Organization
from apps.assets.models import Asset
from apps.maintenance.models import WorkOrder

User = get_user_model()


class MultiTenantIsolationTestCase(APITestCase):

    def setUp(self):
        # 1. Setup Tenant A
        self.org_a = Organization.objects.create(
            name="Alpha Corp",
            slug="alpha-corp"
        )
        self.user_a_admin = User.objects.create_user(
            username="alpha_admin",
            email="admin@alpha.com",
            password="Password123!",
            organization=self.org_a,
            role=User.Role.ADMIN
        )
        self.asset_a = Asset.objects.create(
            name="Alpha Generator",
            asset_tag="ALPHA-GEN-01",
            serial_number="SN-ALPHA-01",
            organization=self.org_a
        )
        self.work_order_a = WorkOrder.objects.create(
            title="Alpha Maintenance Task",
            description="Inspect Alpha Generator",
            asset=self.asset_a,
            organization=self.org_a,
            created_by=self.user_a_admin
        )

        # 2. Setup Tenant B
        self.org_b = Organization.objects.create(
            name="Beta Corp",
            slug="beta-corp"
        )
        self.user_b_admin = User.objects.create_user(
            username="beta_admin",
            email="admin@beta.com",
            password="Password123!",
            organization=self.org_b,
            role=User.Role.ADMIN
        )
        self.asset_b = Asset.objects.create(
            name="Beta Pump",
            asset_tag="BETA-PUMP-01",
            serial_number="SN-BETA-01",
            organization=self.org_b
        )

    # --- ASSETS TENANT ISOLATION ---

    def test_tenant_a_cannot_list_tenant_b_assets(self):
        """User in Org A should not see Org B assets in list endpoint."""
        self.client.force_authenticate(user=self.user_a_admin)
        response = self.client.get('/api/assets/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Extract asset IDs as strings from response payload
        results = response.data.get('results', response.data)
        asset_ids = [str(item['id']) for item in results]
        
        # Compare against string representations of Python UUID objects
        self.assertIn(str(self.asset_a.id), asset_ids)
        self.assertNotIn(str(self.asset_b.id), asset_ids)

    def test_tenant_a_cannot_get_tenant_b_asset_detail(self):
        """User in Org A attempting to access Org B asset directly should get 404 Not Found."""
        self.client.force_authenticate(user=self.user_a_admin)
        response = self.client.get(f'/api/assets/{self.asset_b.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_tenant_a_cannot_update_tenant_b_asset(self):
        """User in Org A attempting to modify Org B asset should fail with 404."""
        self.client.force_authenticate(user=self.user_a_admin)
        payload = {"name": "Hacked Asset Name"}
        response = self.client.patch(f'/api/assets/{self.asset_b.id}/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_tenant_a_cannot_delete_tenant_b_asset(self):
        """User in Org A attempting to delete Org B asset should fail with 404."""
        self.client.force_authenticate(user=self.user_a_admin)
        response = self.client.delete(f'/api/assets/{self.asset_b.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # --- MAINTENANCE TENANT ISOLATION ---

    def test_tenant_b_cannot_access_tenant_a_work_orders(self):
        """User in Org B attempting to fetch Org A work order detail gets 404."""
        self.client.force_authenticate(user=self.user_b_admin)
        response = self.client.get(f'/api/work-orders/{self.work_order_a.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)