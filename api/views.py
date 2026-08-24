from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from cinema.models import Movie, Genre, Purchase
from users.models import UserProfile
from .serializers import MovieListSerializer, GenreSerializer, UserProfileSerializer

class GenreViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer

class MovieViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Movie.objects.select_related('genre').all()
    serializer_class = MovieListSerializer
    lookup_field = 'slug'

    @action(detail=True, methods=['post'])
    def buy(self, request, slug=None):
        movie = self.get_object()
        telegram_id = request.data.get('telegram_id')
        
        if not telegram_id:
            return Response({'error': 'telegram_id majburiy!'}, status=status.HTTP_400_BAD_REQUEST)
            
        user, _ = UserProfile.objects.get_or_create(telegram_id=telegram_id)
        
        if Purchase.objects.filter(user=user, movie=movie).exists():
            return Response({'message': 'Siz bu kinoni allaqachon sotib olgansiz!'}, status=status.HTTP_200_OK)
            
        Purchase.objects.create(
            user=user,
            movie=movie,
            paid_amount=movie.effective_price
        )
        return Response({'message': 'Kino muvaffaqiyatli sotib olindi!'}, status=status.HTTP_201_CREATED)

class UserProfileViewSet(viewsets.ModelViewSet):
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    lookup_field = 'telegram_id'