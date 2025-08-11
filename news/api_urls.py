from django.urls import path
from . import api_views

app_name = 'news_api'

urlpatterns = [
    # Корневой API endpoint
    path('', api_views.api_root, name='api_root'),
    
    # API для новостей
    path('news/', api_views.NewsListCreateAPIView.as_view(), name='news_list_create'),
    path('news/<int:pk>/', api_views.NewsDetailAPIView.as_view(), name='news_detail'),
    
    # API для статей
    path('articles/', api_views.ArticleListCreateAPIView.as_view(), name='articles_list_create'),
    path('articles/<int:pk>/', api_views.ArticleDetailAPIView.as_view(), name='articles_detail'),
    
    # Дополнительные endpoints
    path('categories/', api_views.categories_list, name='categories_list'),
]