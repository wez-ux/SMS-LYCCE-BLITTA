# professeur/templatetags/custom_filters.py
from django import template

register = template.Library()

@register.filter
def ordinal(value):
    """
    Convertit un nombre en format ordinal (1er, 2ème, 3ème, etc.)
    """
    try:
        value = int(value)
        if 11 <= value % 100 <= 13:
            suffix = 'ème'
        else:
            suffix = {1: 'er', 2: 'ème', 3: 'ème'}.get(value % 10, 'ème')
        return f"{value}{suffix}"
    except (ValueError, TypeError):
        return str(value)