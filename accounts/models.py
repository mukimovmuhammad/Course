from django.contrib.auth.models import AbstractUser
from django.db import models

class UserProfile(AbstractUser):
    balance = models.PositiveIntegerField(default=100)
    bio = models.TextField(null=True,blank=True)

    def __str__(self):
        return self.email