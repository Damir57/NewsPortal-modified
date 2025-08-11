from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from django.shortcuts import get_object_or_404
from django.utils import timezone
from .models import Post, Author, Category
from .serializers import NewsSerializer, ArticleSerializer, PostSerializer
import logging

logger = logging.getLogger('news')


class IsAuthorOrReadOnly(permissions.BasePermission):
    """
    Разрешение, которое позволяет только авторам создавать, редактировать и удалять контент.
    Неавторизованные пользователи могут только читать.
    """
    
    def has_permission(self, request, view):
        # Разрешения на чтение для всех
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Разрешения на запись только для авторизованных пользователей
        if not request.user.is_authenticated:
            return False
        
        # Проверяем, является ли пользователь автором
        return request.user.groups.filter(name='authors').exists()
    
    def has_object_permission(self, request, view, obj):
        # Разрешения на чтение для всех
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Разрешения на запись только для владельца объекта
        return obj.author.user == request.user


class DailyPostsLimitPermission(permissions.BasePermission):
    """
    Разрешение для проверки лимита постов в день (3 поста)
    """
    
    def has_permission(self, request, view):
        if request.method != 'POST':
            return True
        
        if not request.user.is_authenticated:
            return True  # Другие разрешения обработают это
        
        today = timezone.now().date()
        today_posts = Post.objects.filter(
            author__user=request.user,
            date_created__date=today
        ).count()
        
        return today_posts < 3


# API для новостей
class NewsListCreateAPIView(generics.ListCreateAPIView):
    """
    GET: Получить список всех новостей
    POST: Создать новую новость (только для авторизованных авторов)
    """
    serializer_class = NewsSerializer
    permission_classes = [IsAuthorOrReadOnly, DailyPostsLimitPermission]
    
    def get_queryset(self):
        return Post.objects.filter(post_type='news').order_by('-date_created')
    
    def perform_create(self, serializer):
        try:
            author, created = Author.objects.get_or_create(user=self.request.user)
            serializer.save(author=author)
            logger.info(f'Пользователь {self.request.user.username} создал новость через API: "{serializer.instance.title}"')
        except Exception as e:
            logger.error(f'Ошибка при создании новости через API пользователем {self.request.user.username}', exc_info=True)
            raise


class NewsDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Получить конкретную новость
    PUT/PATCH: Обновить новость (только автор)
    DELETE: Удалить новость (только автор)
    """
    serializer_class = NewsSerializer
    permission_classes = [IsAuthorOrReadOnly]
    
    def get_queryset(self):
        return Post.objects.filter(post_type='news')
    
    def perform_update(self, serializer):
        try:
            serializer.save()
            logger.info(f'Пользователь {self.request.user.username} обновил новость через API: "{serializer.instance.title}"')
        except Exception as e:
            logger.error(f'Ошибка при обновлении новости через API пользователем {self.request.user.username}', exc_info=True)
            raise
    
    def perform_destroy(self, instance):
        try:
            title = instance.title
            instance.delete()
            logger.info(f'Пользователь {self.request.user.username} удалил новость через API: "{title}"')
        except Exception as e:
            logger.error(f'Ошибка при удалении новости через API пользователем {self.request.user.username}', exc_info=True)
            raise


# API для статей
class ArticleListCreateAPIView(generics.ListCreateAPIView):
    """
    GET: Получить список всех статей
    POST: Создать новую статью (только для авторизованных авторов)
    """
    serializer_class = ArticleSerializer
    permission_classes = [IsAuthorOrReadOnly, DailyPostsLimitPermission]
    
    def get_queryset(self):
        return Post.objects.filter(post_type='article').order_by('-date_created')
    
    def perform_create(self, serializer):
        try:
            author, created = Author.objects.get_or_create(user=self.request.user)
            serializer.save(author=author)
            logger.info(f'Пользователь {self.request.user.username} создал статью через API: "{serializer.instance.title}"')
        except Exception as e:
            logger.error(f'Ошибка при создании статьи через API пользователем {self.request.user.username}', exc_info=True)
            raise


class ArticleDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Получить конкретную статью
    PUT/PATCH: Обновить статью (только автор)
    DELETE: Удалить статью (только автор)
    """
    serializer_class = ArticleSerializer
    permission_classes = [IsAuthorOrReadOnly]
    
    def get_queryset(self):
        return Post.objects.filter(post_type='article')
    
    def perform_update(self, serializer):
        try:
            serializer.save()
            logger.info(f'Пользователь {self.request.user.username} обновил статью через API: "{serializer.instance.title}"')
        except Exception as e:
            logger.error(f'Ошибка при обновлении статьи через API пользователем {self.request.user.username}', exc_info=True)
            raise
    
    def perform_destroy(self, instance):
        try:
            title = instance.title
            instance.delete()
            logger.info(f'Пользователь {self.request.user.username} удалил статью через API: "{title}"')
        except Exception as e:
            logger.error(f'Ошибка при удалении статьи через API пользователем {self.request.user.username}', exc_info=True)
            raise


# Дополнительные API endpoints
@api_view(['GET'])
def api_root(request):
    """
    Корневой endpoint API с информацией о доступных маршрутах
    """
    return Response({
        'message': 'NewsPortal REST API',
        'endpoints': {
            'news': '/api/news/',
            'articles': '/api/articles/',
            'categories': '/api/categories/',
        },
        'authentication': {
            'required_for': ['POST', 'PUT', 'PATCH', 'DELETE'],
            'not_required_for': ['GET', 'HEAD', 'OPTIONS'],
        }
    })


@api_view(['GET'])
def categories_list(request):
    """
    Получить список всех категорий
    """
    categories = Category.objects.all()
    data = [{'id': cat.id, 'name': cat.name} for cat in categories]
    return Response(data)