import os
import shutil
import tempfile
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.maintenance.models import WorkOrder, WorkOrderAttachment
from apps.assets.models import Asset, Organization

User = get_user_model()

# Set up isolated temporary storage directory for file tests
TEMP_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(
    MEDIA_ROOT=TEMP_MEDIA_ROOT,
    ALLOWED_HOSTS=['*'],
    DEBUG=True  # Forces Django to render full tracebacks if a 400/500 error occurs
)
class WorkOrderBusinessLogicTestCase(TestCase):

    @classmethod
    def tearDownClass(cls):
        # Clean up temporary media directory after tests finish
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.client = APIClient()

        # Setup Tenant A
        self.org_a = Organization.objects.create(
            name="Tenant A", 
            slug="tenant-a"
        )
        self.user_a = User.objects.create_user(
            username="user_a",
            email="usera@tenant-a.com",
            password="Password123!",
            organization=self.org_a
        )
        self.asset_a = Asset.objects.create(
            name="Asset A",
            asset_tag="TAG-A-001",            # <-- Unique tag for Asset A
            serial_number="SN-TENANT-A-001",
            organization=self.org_a
        )

        # Setup Tenant B
        self.org_b = Organization.objects.create(
            name="Tenant B", 
            slug="tenant-b"
        )
        self.user_b = User.objects.create_user(
            username="user_b",
            email="userb@tenant-b.com",
            password="Password123!",
            organization=self.org_b
        )
        self.asset_b = Asset.objects.create(
            name="Asset B",
            asset_tag="TAG-B-002",            # <-- Unique tag for Asset B
            serial_number="SN-TENANT-B-002",
            organization=self.org_b
        )

    def test_work_order_attachment_tenant_isolation(self):
        """Verify file attachment upload works and respects cross-tenant isolation."""
        # 1. Create Work Order in Tenant A
        wo = WorkOrder.objects.create(
            organization=self.org_a,
            asset=self.asset_a,
            title="Attachment WO",
            description="WO for attachment test",
            created_by=self.user_a
        )

        # 2. Authenticate as Tenant A User
        self.client.force_authenticate(user=self.user_a)

        # 3. Prepare Dummy File
        test_file = SimpleUploadedFile(
            "invoice.pdf",
            b"dummy PDF content",
            content_type="application/pdf"
        )

        # Resolve URL dynamically or fallback to standard endpoint
        try:
            url = reverse('workorderattachment-list')
        except Exception:
            url = '/api/work-order-attachments/'

        # Payload formatted explicitly for DRF multipart POST
        payload = {
            'work_order': str(wo.id),
            'file': test_file,
            'description': 'Repair Invoice'
        }

        # Issue POST request using standard multipart format
        response = self.client.post(
            url,
            data=payload,
            format='multipart'
        )

        # Print debug output directly to terminal if the request fails
        if response.status_code != status.HTTP_201_CREATED:
            print("\n" + "=" * 60)
            print(f"FAILED WITH STATUS CODE: {response.status_code}")
            print("SERVER RESPONSE CONTENT:")
            try:
                print(response.data)
            except AttributeError:
                print(response.content.decode('utf-8'))
            print("=" * 60 + "\n")

        # Assertions for Tenant A creation
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(WorkOrderAttachment.objects.count(), 1)

        # 4. Authenticate as Tenant B User and verify isolation
        self.client.force_authenticate(user=self.user_b)

        try:
            list_url = reverse('workorderattachment-list')
        except Exception:
            list_url = '/api/work-order-attachments/'

        response_b = self.client.get(list_url)
        self.assertEqual(response_b.status_code, status.HTTP_200_OK)

        # Parse response results list regardless of pagination status
        results = response_b.data.get('results', response_b.data) if isinstance(response_b.data, dict) else response_b.data
        self.assertEqual(len(results), 0)