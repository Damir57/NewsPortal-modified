from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from .models import Post, Category, CategorySubscription


@shared_task
def send_new_post_notification_task(post_id):
    """Отправляет уведомления о новой статье подписчикам категории"""
    try:
        post = Post.objects.get(id=post_id)
        
        # Получаем всех подписчиков категорий этой статьи
        subscribers = set()
        for category in post.categories.all():
            category_subscribers = category.subscribers.all()
            subscribers.update(category_subscribers)
        
        # Исключаем автора статьи из списка получателей
        subscribers.discard(post.author.user)
        
        if not subscribers:
            return f"Нет подписчиков для уведомления о статье {post.title}"
        
        # Отправляем уведомления каждому подписчику
        sent_count = 0
        for subscriber in subscribers:
            try:
                # Рендерим HTML шаблон
                html_message = render_to_string('emails/new_post_notification.html', {
                    'username': subscriber.username,
                    'post': post,
                    'site_url': settings.SITE_URL,
                })
                
                # Отправляем email
                send_mail(
                    subject=post.title,
                    message=strip_tags(html_message),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[subscriber.email],
                    html_message=html_message,
                    fail_silently=False,
                )
                sent_count += 1
                
            except Exception as e:
                print(f"Ошибка отправки уведомления пользователю {subscriber.username}: {e}")
        
        return f"Отправлено {sent_count} уведомлений о статье '{post.title}'"
        
    except Post.DoesNotExist:
        return f"Статья с ID {post_id} не найдена"
    except Exception as e:
        return f"Ошибка при отправке уведомлений: {e}"


@shared_task
def send_weekly_digest_task():
    """Отправляет еженедельную рассылку с новыми статьями"""
    try:
        # Получаем дату неделю назад
        week_ago = timezone.now() - timedelta(days=7)
        
        # Получаем всех пользователей с подписками
        users_with_subscriptions = set()
        for subscription in CategorySubscription.objects.all():
            users_with_subscriptions.add(subscription.user)
        
        sent_count = 0
        for user in users_with_subscriptions:
            try:
                # Получаем категории, на которые подписан пользователь
                user_categories = user.subscribed_categories.all()
                
                # Получаем новые статьи за неделю в этих категориях
                new_posts = Post.objects.filter(
                    categories__in=user_categories,
                    date_created__gte=week_ago
                ).distinct().order_by('-date_created')
                
                if not new_posts.exists():
                    continue
                
                # Рендерим HTML шаблон
                html_message = render_to_string('emails/weekly_digest.html', {
                    'username': user.username,
                    'posts': new_posts,
                    'site_url': settings.SITE_URL,
                    'week_ago': week_ago,
                })
                
                # Отправляем email
                send_mail(
                    subject=f'Еженедельная рассылка новостей - {new_posts.count()} новых статей',
                    message=strip_tags(html_message),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    html_message=html_message,
                    fail_silently=False,
                )
                sent_count += 1
                
            except Exception as e:
                print(f"Ошибка отправки еженедельной рассылки пользователю {user.username}: {e}")
        
        return f"Отправлено {sent_count} еженедельных рассылок"
        
    except Exception as e:
        return f"Ошибка при отправке еженедельной рассылки: {e}"


@shared_task
def send_welcome_email_task(user_id):
    """Отправляет приветственное письмо новому пользователю"""
    try:
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = User.objects.get(id=user_id)
        
        # Рендерим HTML шаблон
        html_message = render_to_string('emails/welcome_email.html', {
            'username': user.username,
            'site_url': settings.SITE_URL,
        })
        
        # Отправляем email
        send_mail(
            subject='Добро пожаловать в Новостной портал!',
            message=strip_tags(html_message),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        return f"Приветственное письмо отправлено пользователю {user.username}"
        
    except User.DoesNotExist:
        return f"Пользователь с ID {user_id} не найден"
    except Exception as e:
        return f"Ошибка при отправке приветственного письма: {e}"


