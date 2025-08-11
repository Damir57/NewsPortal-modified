import django_filters
from django import forms
from .models import Post


class PostFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(
        lookup_expr='icontains',
        label='Название',
        field_name='title'
    )
    
    author = django_filters.CharFilter(
        lookup_expr='icontains',
        label='Автор',
        field_name='author__user__username'
    )
    
    date_after = django_filters.DateFilter(
        field_name='date_created',
        lookup_expr='gte',
        label='Дата после',
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    
    class Meta:
        model = Post
        fields = ['title', 'author', 'date_after']
