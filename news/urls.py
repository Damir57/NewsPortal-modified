from django.urls import path
from . import views

app_name = 'news'

urlpatterns = [
    path('', views.news_list, name='news_list'),
    path('<int:pk>/', views.news_detail, name='news_detail'),
    path('search/', views.news_search, name='news_search'),
    path('become-author/', views.become_author, name='become_author'),
    path('subscribe/<int:category_id>/', views.subscribe_to_category, name='subscribe_to_category'),
    path('unsubscribe/<int:category_id>/', views.unsubscribe_from_category, name='unsubscribe_from_category'),
    
    # Новости
    path('create/', views.NewsCreateView.as_view(), name='news_create'),
    path('<int:pk>/edit/', views.NewsUpdateView.as_view(), name='news_edit'),
    path('<int:pk>/delete/', views.NewsDeleteView.as_view(), name='news_delete'),
    
    # Статьи
    path('articles/create/', views.ArticleCreateView.as_view(), name='article_create'),
    path('articles/<int:pk>/edit/', views.ArticleUpdateView.as_view(), name='article_edit'),
    path('articles/<int:pk>/delete/', views.ArticleDeleteView.as_view(), name='article_delete'),
    
    # Комментарии
    path('comment/<int:comment_id>/rate/', views.rate_comment, name='rate_comment'),
    
    # Оценка постов
    path('post/<int:post_id>/rate/', views.rate_post, name='rate_post'),
]

