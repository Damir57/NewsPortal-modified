import logging
from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.validators import MinValueValidator
from django.db.models import Sum
from django.core.cache import cache
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

# Получаем логгер для приложения news
logger = logging.getLogger('news')


class Author(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    rating = models.IntegerField(default=0)
    
    def update_rating(self):
        # Суммарный рейтинг каждой статьи автора умножается на 3
        post_rating = self.post_set.aggregate(post_rating_sum=Sum('rating'))['post_rating_sum'] or 0
        post_rating *= 3
        
        # Суммарный рейтинг всех комментариев автора
        comment_rating = self.user.comment_set.aggregate(comment_rating_sum=Sum('rating'))['comment_rating_sum'] or 0
        
        # Суммарный рейтинг всех комментариев к статьям автора
        post_comment_rating = Comment.objects.filter(post__author=self).aggregate(
            post_comment_rating_sum=Sum('rating'))['post_comment_rating_sum'] or 0
        
        self.rating = post_rating + comment_rating + post_comment_rating
        self.save()
    
    def __str__(self):
        return f"{self.user.username}"


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    subscribers = models.ManyToManyField(User, through='CategorySubscription', related_name='subscribed_categories')
    
    def __str__(self):
        return self.name


class CategorySubscription(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'category')
    
    def __str__(self):
        return f"{self.user.username} подписан на {self.category.name}"


class Post(models.Model):
    POST_TYPES = [
        ('article', 'Статья'),
        ('news', 'Новость'),
    ]
    
    author = models.ForeignKey(Author, on_delete=models.CASCADE)
    post_type = models.CharField(max_length=10, choices=POST_TYPES, default='article')
    date_created = models.DateTimeField(auto_now_add=True)
    categories = models.ManyToManyField(Category, through='PostCategory')
    title = models.CharField(max_length=200)
    text = models.TextField()
    rating = models.IntegerField(default=0)
    
    def like(self):
        self.rating += 1
        self.save()
    
    def dislike(self):
        self.rating -= 1
        self.save()
    
    def get_user_rating(self, user):
        """Получает оценку поста от конкретного пользователя"""
        if not user.is_authenticated:
            return None
        try:
            post_rating = PostRating.objects.get(post=self, user=user)
            return post_rating.rating
        except PostRating.DoesNotExist:
            return None
    
    def update_rating(self):
        """Обновляет общий рейтинг поста на основе всех оценок"""
        total_rating = PostRating.objects.filter(post=self).aggregate(
            total=Sum('rating'))['total'] or 0
        self.rating = total_rating
        self.save()
    
    def preview(self):
        return f"{self.text[:20]}..." if len(self.text) > 20 else self.text
    
    def get_cache_key(self):
        """Генерирует ключ кэша для статьи"""
        return f"post_{self.id}_{self.date_created.timestamp()}"
    
    def get_cached_content(self):
        """Получает кэшированное содержимое статьи"""
        cache_key = self.get_cache_key()
        cached_content = cache.get(cache_key)
        
        if cached_content is None:
            # Если кэш пустой, создаем кэш
            cached_content = {
                'title': self.title,
                'text': self.text,
                'author': self.author.user.username,
                'categories': [cat.name for cat in self.categories.all()],
                'rating': self.rating,
                'date_created': self.date_created,
                'post_type': self.post_type,
            }
            cache.set(cache_key, cached_content, 300)  # 5 минут кэширования
        
        return cached_content
    
    def clear_cache(self):
        """Очищает кэш статьи"""
        cache_key = self.get_cache_key()
        cache.delete(cache_key)
    
    def __str__(self):
        return self.title


# Сигналы для автоматической очистки кэша
@receiver(post_save, sender=Post)
def clear_post_cache_on_save(sender, instance, created, **kwargs):
    """Очищает кэш статьи при сохранении"""
    try:
        instance.clear_cache()
        if created:
            logger.info(f'Создан новый пост "{instance.title}" (ID: {instance.pk}) автором {instance.author.user.username}')
        else:
            logger.info(f'Обновлен пост "{instance.title}" (ID: {instance.pk})')
    except Exception as e:
        logger.error(f'Ошибка при обработке сигнала сохранения поста ID: {instance.pk}', exc_info=True)


@receiver(post_delete, sender=Post)
def clear_post_cache_on_delete(sender, instance, **kwargs):
    """Очищает кэш статьи при удалении"""
    try:
        instance.clear_cache()
        logger.info(f'Удален пост "{instance.title}" (ID: {instance.pk})')
    except Exception as e:
        logger.error(f'Ошибка при обработке сигнала удаления поста ID: {instance.pk}', exc_info=True)


class PostCategory(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    
    def __str__(self):
        return f"{self.post.title} - {self.category.name}"


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    date_created = models.DateTimeField(auto_now_add=True)
    rating = models.IntegerField(default=0)
    
    def like(self):
        self.rating += 1
        self.save()
    
    def dislike(self):
        self.rating -= 1
        self.save()
    
    def get_user_rating(self, user):
        """Получает оценку комментария от конкретного пользователя"""
        if not user.is_authenticated:
            return None
        try:
            comment_rating = CommentRating.objects.get(comment=self, user=user)
            return comment_rating.rating
        except CommentRating.DoesNotExist:
            return None
    
    def update_rating(self):
        """Обновляет общий рейтинг комментария на основе всех оценок"""
        total_rating = CommentRating.objects.filter(comment=self).aggregate(
            total=Sum('rating'))['total'] or 0
        self.rating = total_rating
        self.save()
    
    def __str__(self):
        return f"Комментарий от {self.user.username} к {self.post.title}"


class CommentRating(models.Model):
    RATING_CHOICES = [
        (1, 'Нравится'),
        (-1, 'Не нравится'),
    ]
    
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name='ratings')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.IntegerField(choices=RATING_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('comment', 'user')
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Обновляем общий рейтинг комментария
        self.comment.update_rating()
    
    def delete(self, *args, **kwargs):
        comment = self.comment
        super().delete(*args, **kwargs)
        # Обновляем общий рейтинг комментария после удаления
        comment.update_rating()
    
    def __str__(self):
        rating_text = "👍" if self.rating == 1 else "👎"
        return f"{self.user.username} {rating_text} комментарий {self.comment.id}"


class PostRating(models.Model):
    RATING_CHOICES = [
        (1, 'Нравится'),
        (-1, 'Не нравится'),
    ]
    
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='ratings')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.IntegerField(choices=RATING_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('post', 'user')
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Обновляем общий рейтинг поста
        self.post.update_rating()
    
    def delete(self, *args, **kwargs):
        post = self.post
        super().delete(*args, **kwargs)
        # Обновляем общий рейтинг поста после удаления
        post.update_rating()
    
    def __str__(self):
        rating_text = "👍" if self.rating == 1 else "👎"
        return f"{self.user.username} {rating_text} пост {self.post.title}"
