from django import template

register = template.Library()

@register.filter
def likes_count(comment):
    """Возвращает количество лайков для комментария"""
    return comment.ratings.filter(rating=1).count()

@register.filter
def dislikes_count(comment):
    """Возвращает количество дизлайков для комментария"""
    return comment.ratings.filter(rating=-1).count()

@register.filter
def user_rating(comment, user):
    """Возвращает оценку комментария от конкретного пользователя"""
    if not user.is_authenticated:
        return None
    try:
        rating = comment.ratings.get(user=user)
        return rating.rating
    except:
        return None

# Теги для постов
@register.filter
def post_likes_count(post):
    """Возвращает количество лайков для поста"""
    return post.ratings.filter(rating=1).count()

@register.filter
def post_dislikes_count(post):
    """Возвращает количество дизлайков для поста"""
    return post.ratings.filter(rating=-1).count()

@register.filter
def post_user_rating(post, user):
    """Возвращает оценку поста от конкретного пользователя"""
    if not user.is_authenticated:
        return None
    try:
        rating = post.ratings.get(user=user)
        return rating.rating
    except:
        return None