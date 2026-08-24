from django.db import models
from decimal import Decimal
from users.models import UserProfile

class ThemeType(models.TextChoices):
    HORROR = 'horror', 'Dark Blood'
    COMEDY = 'comedy', 'Bright Yellow'
    ACTION = 'action', 'Cyberpunk Blue'
    DRAMA = 'drama', 'Pastel Retro'

class Genre(models.Model):
    name = models.CharField(max_length=64)
    slug = models.SlugField(unique=True, db_index=True)
    theme = models.CharField(max_length=16, choices=ThemeType.choices, default=ThemeType.ACTION)

    class Meta:
        db_table = 'genres'

    def __str__(self) -> str:
        return self.name

class Movie(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, db_index=True)
    description = models.TextField()
    poster_url = models.URLField()
    telegram_file_id = models.CharField(max_length=255)
    genre = models.ForeignKey(Genre, on_delete=models.PROTECT, related_name='movies')
    
    price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    is_discount_active = models.BooleanField(default=False)
    
    is_free = models.BooleanField(default=False)
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'movies'
        ordering = ['-created_at']

    @property
    def effective_price(self) -> Decimal:
        if self.is_discount_active and self.discount_price is not None:
            return self.discount_price
        return self.price

class Purchase(models.Model):
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='purchases')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='purchases')
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'purchases'
        constraints = [
            models.UniqueConstraint(fields=['user', 'movie'], name='unique_user_movie_purchase')
        ]