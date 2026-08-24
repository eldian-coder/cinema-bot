import asyncio
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from cinema.models import Movie, Genre, Purchase
from users.models import UserProfile
from bot.services import deliver_purchased_movie
from .serializers import MovieListSerializer, GenreSerializer, UserProfileSerializer


class GenreViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer
    permission_classes = [permissions.AllowAny]


class MovieViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Movie.objects.select_related('genre').all()
    serializer_class = MovieListSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'slug'

    @action(detail=True, methods=['post'])
    def buy(self, request, slug=None):
        """Kinoni sotib olib, kutubxonaga qo'shish"""
        movie = self.get_object()
        telegram_id = request.data.get('telegram_id')
        
        if not telegram_id:
            return Response({'error': 'telegram_id majburiy!'}, status=status.HTTP_400_BAD_REQUEST)
            
        user, _ = UserProfile.objects.get_or_create(telegram_id=telegram_id)
        
        if Purchase.objects.filter(user=user, movie=movie).exists():
            return Response({'message': 'Bu kino kutubxonangizda mavjud!'}, status=status.HTTP_200_OK)
            
        Purchase.objects.create(
            user=user,
            movie=movie,
            paid_amount=movie.effective_price
        )
        return Response({'message': 'Kino kutubxonangizga muvaffaqiyatli qo\'shildi!'}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def download(self, request, slug=None):
        """Kutubxonadagi kinoni bot orqali yuklab olish"""
        movie = self.get_object()
        telegram_id = request.data.get('telegram_id')
        
        if not telegram_id:
            return Response({'error': 'telegram_id majburiy!'}, status=status.HTTP_400_BAD_REQUEST)
            
        user = UserProfile.objects.filter(telegram_id=telegram_id).first()
        
        if not user or not Purchase.objects.filter(user=user, movie=movie).exists():
            return Response({'error': 'Siz bu kinoni sotib olmagansiz!'}, status=status.HTTP_403_FORBIDDEN)

        try:
            asyncio.run(deliver_purchased_movie(
                chat_id=user.telegram_id,
                telegram_file_id=movie.telegram_file_id,
                movie_title=movie.title
            ))
            return Response({'message': 'Video botingizga yuborildi!'}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'error': 'Bot orqali yuborishda xatolik yuz berdi.',
                'details': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def my_library(self, request):
        """Foydalanuvchining sotib olgan kinolari ro'yxati"""
        telegram_id = request.query_params.get('telegram_id')
        if not telegram_id:
            return Response({'error': 'telegram_id majburiy!'}, status=status.HTTP_400_BAD_REQUEST)
            
        user = UserProfile.objects.filter(telegram_id=telegram_id).first()
        if not user:
            return Response([], status=status.HTTP_200_OK)
            
        purchases = Purchase.objects.filter(user=user).select_related('movie', 'movie__genre')
        movies = [p.movie for p in purchases]
        serializer = self.get_serializer(movies, many=True)
        return Response(serializer.data)


class UserProfileViewSet(viewsets.ModelViewSet):
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'telegram_id'