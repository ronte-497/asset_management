import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser

# Create your models here.
class Organization(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4,editable=False)
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, help_text="Unique URL identifier for the organization")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
    
class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Organization Admin'
        MANAGER = 'MANAGER', 'Asset Manager'
        TECHNICIAN = 'TECHNICIAN', 'Maintainance Technician'
        
    organization = models.ForeignKey(
        Organization,
        on_delete= models.CASCADE,
        related_name='users',
        null=True,
        blank=True,
        help_text="The tenant organization this user belongs to."    
        
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.TECHNICIAN
    )
    phone_number = models.CharField(max_length=20,blank=True)
    
    def __str__(self):
        return f"{self.username}({self.get_role_display()})"