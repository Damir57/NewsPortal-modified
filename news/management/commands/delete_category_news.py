from django.core.management.base import BaseCommand, CommandError
from news.models import Post, Category


class Command(BaseCommand):
    help = 'Удаляет все новости из указанной категории с подтверждением'

    def add_arguments(self, parser):
        parser.add_argument('category', type=str, nargs='?', help='Название категории для удаления новостей')
        parser.add_argument(
            '--force',
            action='store_true',
            help='Пропустить подтверждение и удалить сразу'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Показать, что будет удалено, но не удалять'
        )
        parser.add_argument(
            '--list-categories',
            action='store_true',
            help='Показать все доступные категории'
        )

    def handle(self, *args, **options):
        # Если запрошен список категорий
        if options['list_categories']:
            self.show_categories()
            return
            
        category_name = options['category']
        if not category_name:
            self.stdout.write(
                self.style.ERROR('Необходимо указать название категории или использовать --list-categories')
            )
            return
        
        try:
            # Проверяем, существует ли категория
            category = Category.objects.get(name=category_name)
        except Category.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'Категория "{category_name}" не найдена')
            )
            self.stdout.write('Доступные категории:')
            self.show_categories()
            return

        # Получаем новости в категории
        posts = Post.objects.filter(categories=category)
        news_count = posts.count()
        
        if news_count == 0:
            self.stdout.write(
                self.style.WARNING(f'В категории "{category_name}" нет новостей для удаления')
            )
            return

        # Показываем информацию о новостях
        self.stdout.write(
            self.style.WARNING(f'В категории "{category_name}" найдено {news_count} новостей')
        )
        
        # Если это dry-run, показываем что будет удалено
        if options['dry_run']:
            self.stdout.write(self.style.HTTP_INFO('Режим dry-run: показываем новости, которые будут удалены:'))
            for i, post in enumerate(posts[:10], 1):  # Показываем первые 10
                self.stdout.write(f'{i}. {post.title} (ID: {post.id})')
            if news_count > 10:
                self.stdout.write(f'... и еще {news_count - 10} новостей')
            return

        # Запрашиваем подтверждение, если не используется --force
        if not options['force']:
            answer = input(f'Вы действительно хотите удалить все новости из категории "{category_name}"? yes/no: ')
            if answer.lower() != 'yes':
                self.stdout.write(
                    self.style.ERROR('Операция отменена')
                )
                return

        try:
            # Удаляем все новости из категории
            deleted_count = posts.count()
            posts.delete()
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Успешно удалено {deleted_count} новостей из категории "{category_name}"'
                )
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Ошибка при удалении новостей: {str(e)}')
            )
    
    def show_categories(self):
        """Показывает все доступные категории с количеством новостей"""
        categories = Category.objects.all()
        if not categories:
            self.stdout.write(self.style.WARNING('Категории не найдены'))
            return
            
        for category in categories:
            news_count = Post.objects.filter(categories=category).count()
            self.stdout.write(f'- {category.name}: {news_count} новостей')