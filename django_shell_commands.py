# Команды для выполнения в Django shell (python manage.py shell)

# 1. Импорт необходимых модулей
from django.contrib.auth.models import User
from news.models import Author, Category, Post, PostCategory, Comment

# 2. Создание пользователей
user1 = User.objects.create_user('user1')
user2 = User.objects.create_user('user2')

# 3. Создание авторов
author1 = Author.objects.create(user=user1)
author2 = Author.objects.create(user=user2)

# 4. Создание категорий
category1 = Category.objects.create(name='Спорт')
category2 = Category.objects.create(name='Наука')
category3 = Category.objects.create(name='Образование')
category4 = Category.objects.create(name='Технологии')

# 5. Создание статей и новостей
post1 = Post.objects.create(
    author=author1,
    post_type='article',
    title='Первая статья',
    text='Это первая статья автора. Она содержит много интересного контента о различных темах, которые могут быть интересны читателям. Статья охватывает широкий спектр вопросов и предоставляет глубокий анализ рассматриваемых проблем.'
)
post1.categories.add(category1, category2)

post2 = Post.objects.create(
    author=author2,
    post_type='article',
    title='Вторая статья',
    text='Это вторая статья другого автора. В ней рассматриваются важные вопросы современности и предлагаются различные точки зрения на актуальные проблемы.'
)
post2.categories.add(category3)

post3 = Post.objects.create(
    author=author1,
    post_type='news',
    title='Важная новость',
    text='Это важная новость, которая содержит актуальную информацию о последних событиях. Новость написана профессионально и содержит все необходимые детали.'
)
post3.categories.add(category4, category1)

# 6. Создание комментариев
comment1 = Comment.objects.create(
    post=post1,
    user=user2,
    text='Отличная статья! Очень информативно.'
)

comment2 = Comment.objects.create(
    post=post1,
    user=user1,
    text='Спасибо за интересный материал!'
)

comment3 = Comment.objects.create(
    post=post2,
    user=user1,
    text='Интересная точка зрения.'
)

comment4 = Comment.objects.create(
    post=post3,
    user=user2,
    text='Важная новость, спасибо за информацию!'
)

# 7. Применение like() и dislike() к статьям/новостям и комментариям
post1.like()
post1.like()
post1.dislike()

post2.like()
post2.like()
post2.like()

post3.like()
post3.like()
post3.like()
post3.like()

comment1.like()
comment1.like()

comment2.like()

comment3.dislike()

comment4.like()
comment4.like()
comment4.like()

# 8. Обновление рейтингов пользователей
author1.update_rating()
author2.update_rating()

# 9. Вывод username и рейтинга лучшего пользователя
best_author = Author.objects.order_by('-rating').first()
print(f"Лучший пользователь: {best_author.user.username}, рейтинг: {best_author.rating}")

# 10. Вывод информации о лучшей статье
best_post = Post.objects.order_by('-rating').first()
print(f"Лучшая статья:")
print(f"Дата добавления: {best_post.date_created}")
print(f"Автор: {best_post.author.user.username}")
print(f"Рейтинг: {best_post.rating}")
print(f"Заголовок: {best_post.title}")
print(f"Превью: {best_post.preview()}")

# 11. Вывод всех комментариев к лучшей статье
print(f"\nКомментарии к статье '{best_post.title}':")
comments = Comment.objects.filter(post=best_post).order_by('date_created')
for comment in comments:
    print(f"Дата: {comment.date_created}, Пользователь: {comment.user.username}, Рейтинг: {comment.rating}, Текст: {comment.text}")

