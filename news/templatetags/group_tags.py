from django import template

register = template.Library()

@register.filter(name='has_group')
def has_group(user, group_name):
    """Проверяет, принадлежит ли пользователь к указанной группе"""
    return user.groups.filter(name=group_name).exists()

@register.filter(name='is_common_only')
def is_common_only(user):
    """Проверяет, является ли пользователь только в группе common (не в authors)"""
    has_common = user.groups.filter(name='common').exists()
    has_authors = user.groups.filter(name='authors').exists()
    return has_common and not has_authors



