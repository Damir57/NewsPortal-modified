from django.core.management.base import BaseCommand
from news.models import Category


class Command(BaseCommand):
    help = 'Создает тестовые категории для новостного портала'

    def handle(self, *args, **options):
        categories = [
            'Технологии',
            'Спорт',
            'Политика',
            'Экономика',
            'Культура',
            'Наука',
            'Здоровье',
            'Образование'
        ]
        
        created_count = 0
        for category_name in categories:
            category, created = Category.objects.get_or_create(name=category_name)
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Создана категория: {category_name}')
                )
            else:
                self.stdout.write(f'Категория уже существует: {category_name}')
        
        self.stdout.write(
            self.style.SUCCESS(f'Создано новых категорий: {created_count}')
        )



