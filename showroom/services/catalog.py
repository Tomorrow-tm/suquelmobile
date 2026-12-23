from django.shortcuts import get_object_or_404
from showroom.models import Article, Manufacturer


def get_manufacturers():
    return Manufacturer.objects.order_by('name')


def get_catalog():
    return Article.objects.filter(is_active=True).select_related('manufacturer').order_by('name')


def filter_articles(manufacturer_id=None, room=None, article_type=None):
    """I tre filtri sono facoltativi: si applicano solo quelli indicati."""
    articles = get_catalog()
    if manufacturer_id:
        articles = articles.filter(manufacturer_id=manufacturer_id)
    if room:
        articles = articles.filter(room=room)
    if article_type:
        articles = articles.filter(type=article_type)
    return articles


def get_article(article_id):
    return get_object_or_404(Article.objects.select_related('manufacturer'), pk=article_id)
