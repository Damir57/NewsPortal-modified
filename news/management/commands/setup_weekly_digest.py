from django.core.management.base import BaseCommand
from django_celery_beat.models import PeriodicTask, IntervalSchedule, CrontabSchedule
from news.tasks import send_weekly_digest_task


class Command(BaseCommand):
    help = 'Настраивает еженедельную рассылку новостей (каждый понедельник в 8:00)'

    def handle(self, *args, **options):
        # Создаем расписание для понедельника в 8:00
        schedule, created = CrontabSchedule.objects.get_or_create(
            minute='0',
            hour='8',
            day_of_week='1',  # 1 = понедельник
            day_of_month='*',
            month_of_year='*',
        )
        
        if created:
            self.stdout.write(
                self.style.SUCCESS('Создано расписание: каждый понедельник в 8:00')
            )
        else:
            self.stdout.write('Расписание уже существует')
        
        # Создаем периодическую задачу
        task, created = PeriodicTask.objects.get_or_create(
            name='Еженедельная рассылка новостей',
            defaults={
                'task': 'news.tasks.send_weekly_digest_task',
                'crontab': schedule,
                'enabled': True,
            }
        )
        
        if created:
            self.stdout.write(
                self.style.SUCCESS('Создана периодическая задача: Еженедельная рассылка новостей')
            )
        else:
            # Обновляем существующую задачу
            task.crontab = schedule
            task.enabled = True
            task.save()
            self.stdout.write('Периодическая задача обновлена')
        
        self.stdout.write(
            self.style.SUCCESS('Еженедельная рассылка настроена на каждый понедельник в 8:00')
        )


