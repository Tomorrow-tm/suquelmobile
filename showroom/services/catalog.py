from django.shortcuts import get_object_or_404
from django.db.models import Q
from showroom.models import Article, ArticleType, Compatibility, Manufacturer, Option, Room
from .common import save_validated


def add_manufacturer(name, phone_number, email):
    manufacturer = Manufacturer(name=name, phone_number=phone_number, email=email)
    return save_validated(manufacturer)


def get_manufacturers():
    return Manufacturer.objects.order_by('name')


def add_option(characteristic, value):
    return save_validated(Option(characteristic=characteristic, value=value))


def add_article(manufacturer_id, name, room, article_type, dimensions, material,
                color, finish, base_price, stock, reorder_threshold):
    manufacturer = get_object_or_404(Manufacturer, pk=manufacturer_id)
    article = Article(
        manufacturer=manufacturer, name=name, room=room, type=article_type,
        dimensions=dimensions, material=material, color=color, finish=finish,
        base_price=base_price, stock=stock, reorder_threshold=reorder_threshold,
    )
    return save_validated(article)


def update_article(article_id, name, room, article_type, dimensions, material,
                   color, finish, base_price, reorder_threshold):
    article = get_object_or_404(Article, pk=article_id, is_active=True)
    article.name = name
    article.room = room
    article.type = article_type
    article.dimensions = dimensions
    article.material = material
    article.color = color
    article.finish = finish
    article.base_price = base_price
    article.reorder_threshold = reorder_threshold
    save_validated(article)


def withdraw_article(article_id):
    article = get_object_or_404(Article, pk=article_id)
    article.withdraw()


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


def search_articles(text, articles=None):
    """Cerca ogni parola nei dati descrittivi e nelle etichette del catalogo."""
    articles = articles if articles is not None else get_catalog()
    for word in (text or '').split():
        query = (
            Q(name__icontains=word)
            | Q(manufacturer__name__icontains=word)
            | Q(dimensions__icontains=word)
            | Q(material__icontains=word)
            | Q(color__icontains=word)
            | Q(finish__icontains=word)
            | Q(room__icontains=word)
            | Q(type__icontains=word)
        )
        for value, label in Room.choices:
            if word.casefold() in label.casefold():
                query |= Q(room=value)
        for value, label in ArticleType.choices:
            if word.casefold() in label.casefold():
                query |= Q(type=value)
        articles = articles.filter(query)
    return articles.order_by('name')


def get_article(article_id):
    return get_object_or_404(Article.objects.select_related('manufacturer'), pk=article_id)


def get_associable_options(article_id):
    article = get_object_or_404(Article, pk=article_id, is_active=True)
    return article.get_associable_options().order_by('characteristic', 'value')


def associate_option(article_id, option_id, surcharge, is_available):
    article = get_object_or_404(Article, pk=article_id, is_active=True)
    option = get_object_or_404(Option, pk=option_id)
    compatibility = Compatibility(
        article=article, option=option, surcharge=surcharge, is_available=is_available
    )
    return save_validated(compatibility)


def update_compatibility(article_id, option_id, surcharge, is_available):
    compatibility = get_object_or_404(
        Compatibility, article_id=article_id, option_id=option_id, article__is_active=True
    )
    compatibility.surcharge = surcharge
    compatibility.is_available = is_available
    save_validated(compatibility)
