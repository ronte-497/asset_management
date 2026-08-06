from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from apps.accounts.models import Organization
from apps.assets.models import Asset
from apps.maintenance.models import WorkOrder, WorkOrderAttachment

User = get_user_model()


class WorkOrderAttachmentPermissionsTestCase(APITestCase):

    def setUp(self):
        # 1. Organization A Setup
        self.org_a = Organization.objects.create(name="Alpha Corp", slug="alpha-corp")
        
        self.admin_a = User.objects.create_user(
            username="admin_a",
            email="admin_a@alpha.com",
            password="Password123!",
            organization=self.org_a,
            role=User.Role.ADMIN
        )
        self.tech_a = User.objects.create_user(
            username="tech_a",
            email="tech_a@alpha.com",
            password="Password123!",
            organization=self.org_a,
            role=User.Role.TECHNICIAN
        )

        self.asset_a = Asset.objects.create(
            name="Alpha Generator",
            asset_tag="ALPHA-GEN-01",
            organization=self.org_a
        )
        self.work_order_a = WorkOrder.objects.create(
            title="Alpha Maintenance",
            asset=self.asset_a,
            organization=self.org_a,
            created_by=self.tech_a
        )

        # 2. Organization B Setup
        self.org_b = Organization.objects.create(name="Beta Corp", slug="beta-corp")
        self.tech_b = User.objects.create_user(
            username="tech_b",
            email="tech_b@beta.com",
            password="Password123!",
            organization=self.org_b,
            role=User.Role.TECHNICIAN
        )

        # File payload for testing
        self.dummy_file = SimpleUploadedFile(
            name="inspection_report.pdf",
            content=b"pdf content sample",
            content_type="application/pdf"
        )

    def test_technician_can_upload_attachment(self):
        """Technicians can upload attachments to work orders in their tenant."""
        self.client.force_authenticate(user=self.tech_a)
        payload = {
            "work_order": self.work_order_a.id,
            "file": self.dummy_file
        }
        response = self.client.post('/api/work-order-attachments/', payload, format='multipart')
        self.assertIn(response.status_code, [status.HTTP_201_CREATED, status.HTTP_200_OK])

    def test_technician_cannot_delete_attachment(self):
        """Technician attempting to delete an attachment should be denied (403 Forbidden)."""
        attachment = WorkOrderAttachment.objects.create(
            work_order=self.work_order_a,
            file=self.dummy_file,
            uploaded_by=self.tech_a
        )
        self.client.force_authenticate(user=self.tech_a)
        response = self.client.delete(f'/api/work-order-attachments/{attachment.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_tenant_admin_can_delete_attachment(self):
        """Tenant Admin can successfully delete attachments within their organization."""
        attachment = WorkOrderAttachment.objects.create(
            work_order=self.work_order_a,
            file=self.dummy_file,
            uploaded_by=self.tech_a
        )
        self.client.force_authenticate(user=self.admin_a)
        response = self.client.delete(f'/api/work-order-attachments/{attachment.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_tenant_isolation_on_attachments(self):
        """User from Org B cannot retrieve attachments belonging to Org A (404 Not Found)."""
        attachment = WorkOrderAttachment.objects.create(
            work_order=self.work_order_a,
            file=self.dummy_file,
            uploaded_by=self.tech_a
        )
        self.client.force_authenticate(user=self.tech_b)
        response = self.client.get(f'/api/work-order-attachments/{attachment.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)