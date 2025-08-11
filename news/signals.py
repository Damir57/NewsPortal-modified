from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User, Group
from django.contrib.auth import get_user_model
from .models import Post
from .tasks import send_welcome_email_task, send_new_post_notification_task


@receiver(post_save, sender=User)
def add_user_to_common_group(sender, instance, created, **kwargs):
    """Добавляет нового пользователя в группу common при регистрации"""
    if created:
        common_group, created = Group.objects.get_or_create(name='common')
        instance.groups.add(common_group)
        
        # Отправляем приветственное письмо
        try:
            # Отправляем приветственное письмо асинхронно через Celery
            send_welcome_email_task.delay(instance.id)
        except Exception as e:
            print(f"Ошибка отправки приветственного письма: {e}")


@receiver(post_save, sender=Post)
def send_post_notifications(sender, instance, created, **kwargs):
    """Отправляет уведомления о новой статье подписчикам категории"""
    if created:
        try:
            # Отправляем уведомления асинхронно через Celery
            send_new_post_notification_task.delay(instance.id)
        except Exception as e:
            print(f"Ошибка отправки уведомлений о новой статье: {e}")

