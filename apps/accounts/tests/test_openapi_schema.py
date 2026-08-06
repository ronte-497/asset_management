from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from apps.accounts.models import Organization

User = get_user_model()


class OpenAPISchemaTestCase(APITestCase):

    def setUp(self):
        self.org = Organization.objects.create(
            name="Schema Test Org",
            slug="schema-test-org"
        )
        self.admin = User.objects.create_user(
            username="schema_admin",
            email="schema_admin@test.com",
            password="Password123!",
            organization=self.org,
            role=User.Role.ADMIN
        )

    def test_schema_generation(self):
        """Verify the raw OpenAPI schema (JSON/YAML) generates without errors."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.get('/api/schema/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_swagger_ui_endpoint(self):
        """Verify the Swagger UI endpoint renders properly."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.get('/api/docs/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_redoc_endpoint(self):
        """Verify the ReDoc UI endpoint renders properly."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.get('/api/docs/redoc/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)