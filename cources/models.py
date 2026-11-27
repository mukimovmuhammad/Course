from django.db import models

class Courses(models.Model):
    name = models.CharField(max_length=150)
    ptice = models.PositiveIntegerField()
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name