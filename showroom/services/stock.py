from django.db.models import F
from django.shortcuts import get_object_or_404
from showroom.models import Article


def get_low_stock_articles():
    return (Article.objects.filter(is_active=True, stock__lt=F('reorder_threshold'))
            .select_related('manufacturer').order_by('manufacturer__name', 'name'))


def update_stock(article_id, quantity, *, expected_stock=None):
    article = get_object_or_404(Article, pk=article_id, is_active=True)
    article.set_stock(quantity, expected_stock=expected_stock)
    return article
