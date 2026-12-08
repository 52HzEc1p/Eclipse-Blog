from django import template
from django.conf import settings
from django.db.models import Count, Q, Sum

from blog.models import AboutPage, Comment, MediaImage, Post, PostStatus, Section, SectionPage

register = template.Library()


@register.simple_tag
def get_admin_dashboard_data():
    post_stats = Post.objects.aggregate(
        total=Count('id'),
        published=Count('id', filter=Q(status=PostStatus.PUBLISHED)),
        draft=Count('id', filter=Q(status=PostStatus.DRAFT)),
        featured=Count('id', filter=Q(is_featured=True, status=PostStatus.PUBLISHED)),
        ctf=Count('id', filter=Q(section=Section.CTF)),
        editing=Count('id', filter=Q(section=Section.EDITING)),
        games=Count('id', filter=Q(section=Section.GAMES)),
        total_views=Sum('views_count'),
    )
    comment_stats = Comment.objects.aggregate(
        approved=Count('id', filter=Q(is_approved=True)),
        pending=Count('id', filter=Q(is_approved=False)),
    )

    recent_posts = list(
        Post.objects
        .only('id', 'title', 'slug', 'section', 'status', 'views_count', 'updated_at')
        .order_by('-updated_at', '-id')[:6]
    )
    top_posts = list(
        Post.objects
        .filter(status=PostStatus.PUBLISHED)
        .only('id', 'title', 'slug', 'section', 'views_count')
        .order_by('-views_count', '-updated_at', '-id')[:6]
    )

    about_page = AboutPage.objects.only('id').order_by('-updated_at', '-id').first()
    section_pages = dict(SectionPage.objects.values_list('section', 'pk'))

    return {
        'post_stats': {
            **post_stats,
            'total_views': post_stats['total_views'] or 0,
        },
        'comment_stats': comment_stats,
        'media_count': MediaImage.objects.count(),
        'recent_posts': recent_posts,
        'top_posts': top_posts,
        'about_page_id': about_page.pk if about_page else None,
        'section_page_ids': {
            'ctf': section_pages.get(Section.CTF),
            'editing': section_pages.get(Section.EDITING),
            'games': section_pages.get(Section.GAMES),
        },
        'site_url': getattr(settings, 'SITE_URL', '').rstrip('/'),
    }
