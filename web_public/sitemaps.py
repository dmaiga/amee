from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.utils import timezone

from cms.models import Article, Gallery


class PublicSitemap(Sitemap):
    """Stable pages intended for public discovery."""
    priority = 0.7
    changefreq = "monthly"

    def items(self):
        return (
            "acceuil", "about_association", "board_list", "publications",
            "public_gallery_list", "adhesion_info", "contact",
            "politique_confidentialite", "conditions_utilisation",
        )

    def location(self, item):
        return reverse(item)


class ArticleSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return Article.objects.filter(publie=True).filter(
            date_publication__isnull=True
        ) | Article.objects.filter(publie=True, date_publication__lte=timezone.now())

    def lastmod(self, item):
        return item.date_publication

    def location(self, item):
        return reverse("pub_article_detail", kwargs={"slug": item.slug_fr})


class GallerySitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.5

    def items(self):
        return Gallery.objects.filter(publie=True)

    def location(self, item):
        return reverse("public_gallery_detail", kwargs={"slug": item.slug_fr})
