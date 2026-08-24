from rest_framework import serializers
from cinema.models import Movie, Genre, Purchase
from users.models import UserProfile

class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ['id', 'name', 'slug', 'theme']

class MovieListSerializer(serializers.ModelSerializer):
    genre = GenreSerializer(read_only=True)
    current_price = serializers.DecimalField(source='effective_price', max_digits=10, decimal_places=2)

    class Meta:
        model = Movie
        fields = ['id', 'title', 'slug', 'poster_url', 'genre', 'price', 'discount_price', 'is_discount_active', 'current_price', 'is_free']

class UserProfileSerializer(serializers.ModelSerializer):
    has_premium = serializers.BooleanField(source='has_active_premium', read_only=True)

    class Meta:
        model = UserProfile
        fields = ['telegram_id', 'username', 'first_name', 'has_premium', 'premium_expires_at']