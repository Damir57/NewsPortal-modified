from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from news.models import Post


class Command(BaseCommand):
    help = 'Создает группы пользователей и назначает им права'

    def handle(self, *args, **options):
        # Создаем группу common
        common_group, created = Group.objects.get_or_create(name='common')
        if created:
            self.stdout.write(
                self.style.SUCCESS('Группа "common" успешно создана')
            )
        else:
            self.stdout.write('Группа "common" уже существует')

        # Создаем группу authors
        authors_group, created = Group.objects.get_or_create(name='authors')
        if created:
            self.stdout.write(
                self.style.SUCCESS('Группа "authors" успешно создана')
            )
        else:
            self.stdout.write('Группа "authors" уже существует')

        # Получаем content type для модели Post
        post_content_type = ContentType.objects.get_for_model(Post)

        # Получаем права для модели Post
        add_post_permission = Permission.objects.get(
            content_type=post_content_type,
            codename='add_post'
        )
        change_post_permission = Permission.objects.get(
            content_type=post_content_type,
            codename='change_post'
        )
        delete_post_permission = Permission.objects.get(
            content_type=post_content_type,
            codename='delete_post'
        )

        # Назначаем права группе authors
        authors_group.permissions.add(
            add_post_permission,
            change_post_permission,
            delete_post_permission
        )

        self.stdout.write(
            self.style.SUCCESS('Права успешно назначены группе "authors"')
        )




