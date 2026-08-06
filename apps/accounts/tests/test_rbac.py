from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from apps.accounts.models import Organization
from apps.assets.models import Asset
from apps.maintenance.models import WorkOrder

User = get_user_model()


class RBACPermissionsTestCase(APITestCase):

    def setUp(self):
        # 1. Create a tenant organization
        self.org = Organization.objects.create(
            name="Test Organization",
            slug="test-org"
        )

        # 2. Create users with different RBAC roles
        self.admin = User.objects.create_user(
            username="admin_user",
            email="admin@test.com",
            password="Password123!",
            organization=self.org,
            role=User.Role.ADMIN
        )

        self.manager = User.objects.create_user(
            username="manager_user",
            email="manager@test.com",
            password="Password123!",
            organization=self.org,
            role=User.Role.MANAGER
        )

        self.technician = User.objects.create_user(
            username="tech_user",
            email="tech@test.com",
            password="Password123!",
            organization=self.org,
            role=User.Role.TECHNICIAN
        )

        # 3. Create initial test asset & work order
        self.asset = Asset.objects.create(
            name="Generator Unit",
            organization=self.org
        )

        self.work_order = WorkOrder.objects.create(
            title="Inspect Generator",
            description="Routine quarterly inspection",
            asset=self.asset,
            organization=self.org,
            created_by=self.admin
        )

    # --- ASSETS APP PERMISSIONS ---

    def test_technician_cannot_delete_asset(self):
        """Technicians must be forbidden from deleting assets."""
        self.client.force_authenticate(user=self.technician)
        response = self.client.delete(f'/api/assets/{self.asset.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_technician_cannot_create_asset(self):
        """Technicians have read-only access to assets."""
        self.client.force_authenticate(user=self.technician)
        payload = {
            "name": "New Pump",
            "asset_tag": "PUMP-001",
            "serial_number": "SN-PUMP-001"
        }
        response = self.client.post('/api/assets/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_can_create_asset(self):
        """Managers are permitted to create assets."""
        self.client.force_authenticate(user=self.manager)
        payload = {
            "name": "New Pump",
            "asset_tag": "PUMP-002",
            "serial_number": "SN-PUMP-002"
        }
        response = self.client.post('/api/assets/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_admin_can_delete_asset(self):
        """Admins can delete assets."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(f'/api/assets/{self.asset.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    # --- MAINTENANCE APP PERMISSIONS ---

    def test_technician_can_update_work_order(self):
        """Technicians are permitted to update work orders."""
        self.client.force_authenticate(user=self.technician)
        payload = {"title": "Updated Inspection Title"}
        response = self.client.patch(f'/api/work-orders/{self.work_order.id}/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_technician_cannot_delete_work_order(self):
        """Technicians cannot delete work orders."""
        self.client.force_authenticate(user=self.technician)
        response = self.client.delete(f'/api/work-orders/{self.work_order.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_delete_work_order(self):
        """Admins can delete work orders."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(f'/api/work-orders/{self.work_order.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)