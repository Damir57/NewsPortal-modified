from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Post, Author, Category, Comment


class AuthorSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = Author
        fields = ['id', 'username', 'rating']


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name']


class CommentSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = Comment
        fields = ['id', 'user', 'text', 'date_created', 'rating']
        read_only_fields = ['id', 'user', 'date_created', 'rating']


class PostSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    categories = CategorySerializer(many=True, read_only=True)
    category_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False
    )
    comments = CommentSerializer(source='comment_set', many=True, read_only=True)
    
    class Meta:
        model = Post
        fields = [
            'id', 'title', 'text', 'post_type', 'date_created', 
            'rating', 'author', 'categories', 'category_ids', 'comments'
        ]
        read_only_fields = ['id', 'date_created', 'rating', 'author']
    
    def create(self, validated_data):
        category_ids = validated_data.pop('category_ids', [])
        post = Post.objects.create(**validated_data)
        
        if category_ids:
            categories = Category.objects.filter(id__in=category_ids)
            post.categories.set(categories)
        
        return post
    
    def update(self, instance, validated_data):
        category_ids = validated_data.pop('category_ids', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if category_ids is not None:
            categories = Category.objects.filter(id__in=category_ids)
            instance.categories.set(categories)
        
        return instance


class NewsSerializer(PostSerializer):
    """Сериализатор для новостей"""
    
    def create(self, validated_data):
        validated_data['post_type'] = 'news'
        return super().create(validated_data)


class ArticleSerializer(PostSerializer):
    """Сериализатор для статей"""
    
    def create(self, validated_data):
        validated_data['post_type'] = 'article'
        return super().create(validated_data)