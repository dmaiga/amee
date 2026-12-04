from django import template

from amee.thumbnails import thumbnail_url

register = template.Library()


@register.filter
def thumb(field_file, width=640):
    return thumbnail_url(field_file, width)
