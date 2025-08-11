from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from news.services import send_weekly_digest


class Command(BaseCommand):
    help = 'Отправляет еженедельную рассылку новостей всем подписчикам'

    def handle(self, *args, **options):
        # Получаем всех пользователей с подписками
        users_with_subscriptions = User.objects.filter(
            subscribed_categories__isnull=False
        ).distinct()
        
        sent_count = 0
        error_count = 0
        
        for user in users_with_subscriptions:
            try:
                send_weekly_digest(user)
                sent_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Рассылка отправлена пользователю {user.username}')
                )
            except Exception as e:
                error_count += 1
                self.stdout.write(
                    self.style.ERROR(f'Ошибка отправки пользователю {user.username}: {e}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Рассылка завершена. Отправлено: {sent_count}, Ошибок: {error_count}'
            )
        )



