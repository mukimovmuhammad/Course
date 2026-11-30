from django.db import models

class Courses(models.Model):
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=100, blank=True, default='')
    ptice = models.PositiveIntegerField()
    is_active = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    author = models.ForeignKey(
        'accounts.UserProfile', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='created_courses',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
