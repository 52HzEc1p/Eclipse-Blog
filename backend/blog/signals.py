from django.core.cache import cache
from django.db.backends.signals import connection_created
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import (
    AboutContactLink,
    AboutFacet,
    AboutPage,
    Category,
    Post,
    SectionPage,
    SectionPageFilter,
    SectionPageTag,
    Tag,
)

CACHE_KEY_ABOUT = 'blog:about_page:v1'
CACHE_KEY_SECTION_PREFIX = 'blog:section_page:v1:'
CACHE_KEY_SITEMAP = 'blog:sitemap_xml:v1'
CACHE_KEY_RSS = 'blog:rss_xml:v1'


def section_cache_key(section: str) -> str:
    return f'{CACHE_KEY_SECTION_PREFIX}{section}'


@receiver(connection_created)
def configure_sqlite_pragmas(sender, connection, **kwargs):
    """Enable WAL mode & sane timeouts on file-backed SQLite for multi-worker Gunicorn."""
    if connection.vendor != 'sqlite':
        return
    db_name = str(connection.settings_dict.get('NAME', ''))
    is_memory = db_name == ':memory:' or 'mode=memory' in db_name
    with connection.cursor() as cursor:
        cursor.execute('PRAGMA foreign_keys=ON;')
        cursor.execute('PRAGMA busy_timeout=10000;')
        if not is_memory:
            cursor.execute('PRAGMA journal_mode=WAL;')
            cursor.execute('PRAGMA synchronous=NORMAL;')


@receiver([post_save, post_delete], sender=AboutPage)
@receiver([post_save, post_delete], sender=AboutFacet)
@receiver([post_save, post_delete], sender=AboutContactLink)
def invalidate_about_cache(**kwargs):
    cache.delete(CACHE_KEY_ABOUT)


@receiver([post_save, post_delete], sender=SectionPage)
def invalidate_section_page_cache(instance, **kwargs):
    cache.delete(section_cache_key(instance.section))


@receiver([post_save, post_delete], sender=SectionPageTag)
@receiver([post_save, post_delete], sender=SectionPageFilter)
def invalidate_section_child_cache(instance, **kwargs):
    if instance.section_page_id:
        section = getattr(instance.section_page, 'section', None)
        if section:
            cache.delete(section_cache_key(section))


@receiver([post_save, post_delete], sender=Post)
@receiver([post_save, post_delete], sender=Category)
@receiver([post_save, post_delete], sender=Tag)
def invalidate_feed_caches(**kwargs):
    cache.delete_many([CACHE_KEY_SITEMAP, CACHE_KEY_RSS])
