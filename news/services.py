from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from .models import Category, Post


def send_welcome_email(user):
    """Отправка приветственного письма при регистрации"""
    subject = f'Добро пожаловать на Новостной портал, {user.username}!'
    
    # Создаем HTML версию письма
    html_message = render_to_string('emails/welcome_email.html', {
        'user': user,
        'activation_url': f"{settings.SITE_URL}/accounts/confirm-email/"
    })
    
    # Создаем текстовую версию письма
    plain_message = strip_tags(html_message)
    
    send_mail(
        subject=subject,
        message=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=html_message,
        fail_silently=False,
    )


def send_new_post_notification(post):
    """Отправка уведомлений о новой статье подписчикам категории"""
    # Получаем все категории статьи
    categories = post.categories.all()
    
    for category in categories:
        # Получаем всех подписчиков категории
        subscribers = category.subscribers.all()
        
        for subscriber in subscribers:
            # Пропускаем автора статьи
            if subscriber == post.author.user:
                continue
                
            subject = f'Новая статья: {post.title}'
            
            # Создаем HTML версию письма
            html_message = render_to_string('emails/new_post_notification.html', {
                'user': subscriber,
                'post': post,
                'category': category,
                'post_preview': post.text[:50] + '...' if len(post.text) > 50 else post.text
            })
            
            # Создаем текстовую версию письма
            plain_message = strip_tags(html_message)
            
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[subscriber.email],
                html_message=html_message,
                fail_silently=False,
            )


def send_weekly_digest(user):
    """Отправка еженедельной рассылки с новыми статьями"""
    from datetime import datetime, timedelta
    
    # Получаем подписки пользователя
    subscribed_categories = user.subscribed_categories.all()
    
    if not subscribed_categories.exists():
        return
    
    # Получаем статьи за последнюю неделю
    week_ago = datetime.now() - timedelta(days=7)
    new_posts = Post.objects.filter(
        categories__in=subscribed_categories,
        date_created__gte=week_ago
    ).distinct().order_by('-date_created')
    
    if not new_posts.exists():
        return
    
    subject = f'Еженедельная рассылка новостей для {user.username}'
    
    # Создаем HTML версию письма
    html_message = render_to_string('emails/weekly_digest.html', {
        'user': user,
        'new_posts': new_posts,
        'subscribed_categories': subscribed_categories
    })
    
    # Создаем текстовую версию письма
    plain_message = strip_tags(html_message)
    
    send_mail(
        subject=subject,
        message=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=html_message,
        fail_silently=False,
    )



