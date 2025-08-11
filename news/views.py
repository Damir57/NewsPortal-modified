import logging
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import Group
from django.http import HttpResponseForbidden, JsonResponse
from django.utils import timezone
from django.views.decorators.cache import cache_page
from django.utils.decorators import method_decorator
from django.core.cache import cache
from django.views.decorators.http import require_POST
from datetime import datetime, timedelta
from .models import Post, Author, Category, CategorySubscription, Comment, CommentRating, PostRating
from .forms import PostForm, CommentForm
from .filters import PostFilter

# Получаем логгер для приложения news
logger = logging.getLogger('news')


class NewsListView(ListView):
    model = Post
    template_name = 'news/news_list.html'
    context_object_name = 'posts'
    ordering = ['-date_created']
    paginate_by = 10


class NewsDetailView(DetailView):
    model = Post
    template_name = 'news/news_detail.html'
    context_object_name = 'post'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['comments'] = self.object.comment_set.all().order_by('-date_created')
        context['comment_form'] = CommentForm()
        return context
    
    def post(self, request, *args, **kwargs):
        """Обработка POST запроса для добавления комментария"""
        if not request.user.is_authenticated:
            messages.error(request, 'Для добавления комментария необходимо войти в систему.')
            return redirect('news:news_detail', pk=kwargs['pk'])
        
        self.object = self.get_object()
        comment_form = CommentForm(request.POST)
        
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.post = self.object
            comment.user = request.user
            comment.save()
            logger.info(f'Пользователь {request.user.username} добавил комментарий к новости ID:{self.object.pk}')
            messages.success(request, 'Комментарий успешно добавлен!')
            return redirect('news:news_detail', pk=self.object.pk)
        
        # Если форма невалидна, показываем ошибки
        context = self.get_context_data()
        context['comment_form'] = comment_form
        return self.render_to_response(context)


def news_list(request):
    """Представление для отображения списка всех новостей"""
    from django.core.paginator import Paginator
    
    posts = Post.objects.all().order_by('-date_created')
    paginator = Paginator(posts, 10)  # 10 новостей на страницу
    
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'news/news_list.html', {
        'posts': page_obj,
        'is_paginated': paginator.num_pages > 1,
        'page_obj': page_obj,
    })


def news_detail(request, pk):
    """Представление для отображения отдельной новости"""
    try:
        post = get_object_or_404(Post, pk=pk)
        comments = post.comment_set.all().order_by('-date_created')
        
        # Обработка формы комментариев
        if request.method == 'POST' and request.user.is_authenticated:
            comment_form = CommentForm(request.POST)
            if comment_form.is_valid():
                comment = comment_form.save(commit=False)
                comment.post = post
                comment.user = request.user
                comment.save()
                logger.info(f'Пользователь {request.user.username} добавил комментарий к новости ID:{pk}')
                messages.success(request, 'Комментарий успешно добавлен!')
                return redirect('news:news_detail', pk=pk)
        else:
            comment_form = CommentForm()
        
        logger.info(f'Пользователь {request.user} просматривает новость ID:{pk} "{post.title}"')
        return render(request, 'news/news_detail.html', {
            'post': post,
            'comments': comments,
            'comment_form': comment_form
        })
    except Exception as e:
        logger.error(f'Ошибка при отображении новости ID:{pk}', exc_info=True)
        raise


def news_search(request):
    """Представление для поиска новостей"""
    # Проверяем, есть ли параметры поиска
    has_search_params = any(request.GET.get(param) for param in ['title', 'author', 'date_after'])
    
    if has_search_params:
        # Если есть параметры поиска, применяем фильтр
        posts = Post.objects.all().order_by('-date_created')
        post_filter = PostFilter(request.GET, queryset=posts)
        posts = post_filter.qs
    else:
        # Если параметров поиска нет, показываем пустой список
        posts = Post.objects.none()
        post_filter = PostFilter(request.GET, queryset=Post.objects.all())
    
    context = {
        'filter': post_filter,
        'posts': posts,
        'has_search_params': has_search_params,
    }
    return render(request, 'news/news_search.html', context)


@login_required
def become_author(request):
    """Представление для добавления пользователя в группу authors"""
    if request.method == 'POST':
        try:
            authors_group, created = Group.objects.get_or_create(name='authors')
            request.user.groups.add(authors_group)
            
            # Создаем объект Author, если его нет
            author, author_created = Author.objects.get_or_create(user=request.user)
            
            if author_created:
                logger.info(f'Пользователь {request.user.username} стал автором')
            else:
                logger.info(f'Пользователь {request.user.username} уже был автором')
            
            messages.success(request, 'Вы успешно стали автором!')
            return redirect('news:news_list')
        except Exception as e:
            logger.error(f'Ошибка при добавлении пользователя {request.user.username} в авторы', exc_info=True)
            messages.error(request, 'Произошла ошибка при регистрации в качестве автора')
            return redirect('news:news_list')
    
    return render(request, 'news/become_author.html')


@login_required
def subscribe_to_category(request, category_id):
    """Подписка на категорию"""
    try:
        category = get_object_or_404(Category, id=category_id)
        subscription, created = CategorySubscription.objects.get_or_create(
            user=request.user,
            category=category
        )
        
        if created:
            logger.info(f'Пользователь {request.user.username} подписался на категорию "{category.name}"')
            messages.success(request, f'Вы подписались на категорию "{category.name}"')
        else:
            logger.info(f'Пользователь {request.user.username} уже подписан на категорию "{category.name}"')
            messages.info(request, f'Вы уже подписаны на категорию "{category.name}"')
        
        return redirect('news:news_list')
    except Exception as e:
        logger.error(f'Ошибка при подписке пользователя {request.user.username} на категорию ID:{category_id}', exc_info=True)
        messages.error(request, 'Произошла ошибка при подписке на категорию')
        return redirect('news:news_list')


@login_required
def unsubscribe_from_category(request, category_id):
    """Отписка от категории"""
    try:
        category = get_object_or_404(Category, id=category_id)
        
        try:
            subscription = CategorySubscription.objects.get(
                user=request.user,
                category=category
            )
            subscription.delete()
            logger.info(f'Пользователь {request.user.username} отписался от категории "{category.name}"')
            messages.success(request, f'Вы отписались от категории "{category.name}"')
        except CategorySubscription.DoesNotExist:
            logger.warning(f'Пользователь {request.user.username} пытался отписаться от категории "{category.name}", но не был подписан')
            messages.info(request, f'Вы не были подписаны на категорию "{category.name}"')
        
        return redirect('news:news_list')
    except Exception as e:
        logger.error(f'Ошибка при отписке пользователя {request.user.username} от категории ID:{category_id}', exc_info=True)
        messages.error(request, 'Произошла ошибка при отписке от категории')
        return redirect('news:news_list')


def check_daily_posts_limit(user):
    """Проверяет, не превышен ли лимит постов в день (3 поста)"""
    today = timezone.now().date()
    today_posts = Post.objects.filter(
        author__user=user,
        date_created__date=today
    ).count()
    
    return today_posts < 3


class AuthorsOnlyMixin(UserPassesTestMixin):
    """Миксин для проверки принадлежности к группе authors"""
    
    def test_func(self):
        return self.request.user.groups.filter(name='authors').exists()
    
    def handle_no_permission(self):
        messages.error(self.request, 'Доступ запрещен. Только авторы могут выполнять это действие.')
        return redirect('news:news_list')


class AuthorOwnershipMixin(UserPassesTestMixin):
    """Миксин для проверки владения материалом"""
    
    def test_func(self):
        post = self.get_object()
        return post.author.user == self.request.user
    
    def handle_no_permission(self):
        messages.error(self.request, 'Вы можете редактировать и удалять только свои материалы.')
        return redirect('news:news_list')


class DailyPostsLimitMixin:
    """Миксин для проверки лимита постов в день"""
    
    def form_valid(self, form):
        if not check_daily_posts_limit(self.request.user):
            messages.error(self.request, 'Вы не можете публиковать более 3 новостей в день!')
            return self.form_invalid(form)
        return super().form_valid(form)


# Представления для новостей
class NewsCreateView(LoginRequiredMixin, AuthorsOnlyMixin, DailyPostsLimitMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'news/news_form.html'
    success_url = reverse_lazy('news:news_list')
    
    def form_valid(self, form):
        try:
            form.instance.author = self.request.user.author
            form.instance.post_type = 'news'
            
            response = super().form_valid(form)
            
            logger.info(f'Пользователь {self.request.user.username} создал новость "{form.instance.title}" (ID: {form.instance.pk})')
            messages.success(self.request, 'Новость успешно создана!')
            return response
        except Exception as e:
            logger.error(f'Ошибка при создании новости пользователем {self.request.user.username}', exc_info=True)
            raise


class NewsUpdateView(LoginRequiredMixin, AuthorsOnlyMixin, AuthorOwnershipMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = 'news/news_form.html'
    success_url = reverse_lazy('news:news_list')
    
    def form_valid(self, form):
        try:
            response = super().form_valid(form)
            
            logger.info(f'Пользователь {self.request.user.username} обновил новость "{form.instance.title}" (ID: {form.instance.pk})')
            messages.success(self.request, 'Новость успешно обновлена!')
            return response
        except Exception as e:
            logger.error(f'Ошибка при обновлении новости пользователем {self.request.user.username}', exc_info=True)
            raise


class NewsDeleteView(LoginRequiredMixin, AuthorsOnlyMixin, AuthorOwnershipMixin, DeleteView):
    model = Post
    template_name = 'news/news_confirm_delete.html'
    success_url = reverse_lazy('news:news_list')
    
    def delete(self, request, *args, **kwargs):
        try:
            post = self.get_object()
            post_title = post.title
            post_id = post.pk
            
            response = super().delete(request, *args, **kwargs)
            
            logger.info(f'Пользователь {request.user.username} удалил новость "{post_title}" (ID: {post_id})')
            messages.success(request, 'Новость успешно удалена!')
            return response
        except Exception as e:
            logger.error(f'Ошибка при удалении новости пользователем {request.user.username}', exc_info=True)
            raise


# Представления для статей
class ArticleCreateView(LoginRequiredMixin, AuthorsOnlyMixin, DailyPostsLimitMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'news/article_form.html'
    success_url = reverse_lazy('news:news_list')
    
    def form_valid(self, form):
        try:
            form.instance.author = self.request.user.author
            form.instance.post_type = 'article'
            
            response = super().form_valid(form)
            
            logger.info(f'Пользователь {self.request.user.username} создал статью "{form.instance.title}" (ID: {form.instance.pk})')
            messages.success(self.request, 'Статья успешно создана!')
            return response
        except Exception as e:
            logger.error(f'Ошибка при создании статьи пользователем {self.request.user.username}', exc_info=True)
            raise


class ArticleUpdateView(LoginRequiredMixin, AuthorsOnlyMixin, AuthorOwnershipMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = 'news/article_form.html'
    success_url = reverse_lazy('news:news_list')
    
    def form_valid(self, form):
        try:
            response = super().form_valid(form)
            
            logger.info(f'Пользователь {self.request.user.username} обновил статью "{form.instance.title}" (ID: {form.instance.pk})')
            messages.success(self.request, 'Статья успешно обновлена!')
            return response
        except Exception as e:
            logger.error(f'Ошибка при обновлении статьи пользователем {self.request.user.username}', exc_info=True)
            raise


class ArticleDeleteView(LoginRequiredMixin, AuthorsOnlyMixin, AuthorOwnershipMixin, DeleteView):
    model = Post
    template_name = 'news/article_confirm_delete.html'
    success_url = reverse_lazy('news:news_list')
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Статья успешно удалена!')
        return super().delete(request, *args, **kwargs)


@login_required
@require_POST
def rate_comment(request, comment_id):
    """Представление для оценки комментариев"""
    try:
        comment = get_object_or_404(Comment, id=comment_id)
        rating_value = request.POST.get('rating')
        
        if rating_value not in ['like', 'dislike']:
            return JsonResponse({'error': 'Неверное значение оценки'}, status=400)
        
        # Проверяем, не оценивает ли пользователь свой собственный комментарий
        if comment.user == request.user:
            return JsonResponse({'error': 'Нельзя оценивать собственные комментарии'}, status=400)
        
        # Преобразуем строковое значение в числовое
        rating_int = 1 if rating_value == 'like' else -1
        
        # Получаем или создаем оценку
        rating, created = CommentRating.objects.get_or_create(
            comment=comment,
            user=request.user,
            defaults={'rating': rating_int}
        )
        
        if not created:
            # Если оценка уже существует, обновляем её
            if rating.rating == rating_int:
                # Если пользователь нажал на ту же кнопку, удаляем оценку
                rating.delete()
                logger.info(f'Пользователь {request.user.username} удалил оценку комментария ID:{comment_id}')
            else:
                # Если пользователь изменил оценку
                rating.rating = rating_int
                rating.save()
                logger.info(f'Пользователь {request.user.username} изменил оценку комментария ID:{comment_id} на {rating_value}')
        else:
            logger.info(f'Пользователь {request.user.username} поставил оценку {rating_value} комментарию ID:{comment_id}')
        
        # Подсчитываем новые значения лайков и дизлайков
        likes_count = CommentRating.objects.filter(comment=comment, rating=1).count()
        dislikes_count = CommentRating.objects.filter(comment=comment, rating=-1).count()
        
        return JsonResponse({
            'success': True,
            'likes_count': likes_count,
            'dislikes_count': dislikes_count,
            'user_rating': rating.rating if not created and CommentRating.objects.filter(comment=comment, user=request.user).exists() else None
        })
        
    except Exception as e:
        logger.error(f'Ошибка при оценке комментария ID:{comment_id} пользователем {request.user.username}', exc_info=True)
        return JsonResponse({'error': 'Произошла ошибка при обработке оценки'}, status=500)


@login_required
@require_POST
def rate_post(request, post_id):
    """Представление для оценки постов"""
    try:
        post = get_object_or_404(Post, id=post_id)
        rating_value = request.POST.get('rating')
        
        if rating_value not in ['like', 'dislike']:
            return JsonResponse({'error': 'Неверное значение оценки'}, status=400)
        
        # Проверяем, не оценивает ли пользователь свой собственный пост
        if post.author.user == request.user:
            return JsonResponse({'error': 'Нельзя оценивать собственные посты'}, status=400)
        
        # Преобразуем строковое значение в числовое
        rating_int = 1 if rating_value == 'like' else -1
        
        # Получаем или создаем оценку
        rating, created = PostRating.objects.get_or_create(
            post=post,
            user=request.user,
            defaults={'rating': rating_int}
        )
        
        if not created:
            # Если оценка уже существует, обновляем её
            if rating.rating == rating_int:
                # Если пользователь нажал на ту же кнопку, удаляем оценку
                rating.delete()
                logger.info(f'Пользователь {request.user.username} удалил оценку поста ID:{post_id}')
            else:
                # Если пользователь изменил оценку
                rating.rating = rating_int
                rating.save()
                logger.info(f'Пользователь {request.user.username} изменил оценку поста ID:{post_id} на {rating_value}')
        else:
            logger.info(f'Пользователь {request.user.username} поставил оценку {rating_value} посту ID:{post_id}')
        
        # Подсчитываем новые значения лайков и дизлайков
        likes_count = PostRating.objects.filter(post=post, rating=1).count()
        dislikes_count = PostRating.objects.filter(post=post, rating=-1).count()
        
        return JsonResponse({
            'success': True,
            'likes_count': likes_count,
            'dislikes_count': dislikes_count,
            'user_rating': rating.rating if not created and PostRating.objects.filter(post=post, user=request.user).exists() else None
        })
        
    except Exception as e:
        logger.error(f'Ошибка при оценке поста ID:{post_id} пользователем {request.user.username}', exc_info=True)
        return JsonResponse({'error': 'Произошла ошибка при обработке оценки'}, status=500)
