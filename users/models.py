from django.db import models
from django.utils import timezone

class UserProfile(models.Model):
    telegram_id = models.BigIntegerField(unique=True, db_index=True)
    username = models.CharField(max_length=32, blank=True, null=True)
    first_name = models.CharField(max_length=64, blank=True, null=True)
    is_premium = models.BooleanField(default=False, db_index=True)
    premium_expires_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_profiles'
        ordering = ['-created_at']

    @property
    def has_active_premium(self) -> bool:
        if self.is_premium and self.premium_expires_at:
            return self.premium_expires_at > timezone.now()
        return self.is_premium

    def __str__(self) -> str:
        return f"<User {self.telegram_id} | Premium: {self.has_active_premium}>"