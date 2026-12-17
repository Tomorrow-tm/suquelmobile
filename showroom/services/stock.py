from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from django.core.exceptions import ValidationError
from showroom.models import Article


def get_low_stock_articles(articles=None):
    articles = articles if articles is not None else Article.objects.all()
    return (articles.filter(is_active=True, stock__lt=F('reorder_threshold'))
            .select_related('manufacturer').order_by('manufacturer__name', 'name'))


def update_stock(article_id, quantity):
    article = get_object_or_404(Article, pk=article_id, is_active=True)
    article.set_stock(quantity)


@transaction.atomic
def receive_stock(article_id, quantity):
    if quantity < 1:
        raise ValidationError('Le unità ricevute devono essere almeno una.')
    article = get_object_or_404(
        Article.objects.select_for_update(), pk=article_id, is_active=True,
    )
    article.stock += quantity
    article.full_clean()
    article.save(update_fields=['stock'])
    return article
