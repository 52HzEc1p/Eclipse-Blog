from datetime import timedelta
from email.utils import format_datetime
import logging
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.cache import cache
from django.db import DatabaseError, connection
from django.db.models import Prefetch, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    DEFAULT_SECTION_PAGES,
    AboutPage,
    Category,
    Comment,
    MediaImage,
    Post,
    SectionPage,
    Tag,
)
from .serializers import (
    AboutPageSerializer,
    CategorySerializer,
    MediaImageSerializer,
    PostDetailSerializer,
    PostListSerializer,
    SectionPageSerializer,
    TagSerializer,
    get_default_about_payload,
    get_default_section_page_payload,
)
from .signals import (
    CACHE_KEY_ABOUT,
    CACHE_KEY_RSS,
    CACHE_KEY_SITEMAP,
    section_cache_key,
)
from .validators import ImageValidationError, validate_uploaded_image

logger = logging.getLogger(__name__)


def _resolve_site_base_url(request) -> str:
    configured = getattr(settings, 'SITE_URL', '').rstrip('/')
    host = request.get_host().split(':')[0].lower()
    if host in {'localhost', '127.0.0.1', 'testserver'}:
        return configured or 'https://example.com'
    if configured:
        return configured
    scheme = 'https' if request.is_secure() else request.scheme
    return f'{scheme}://{request.get_host()}'


class AboutPageView(APIView):
    """
    About 页面 API
    - GET /api/about/  -> 前台 About 页面内容（含服务端短缓存，后台保存时自动失效）
    """
    def get(self, request):
        payload = cache.get(CACHE_KEY_ABOUT)
        if payload is None:
            about_page = (
                AboutPage.objects
                .prefetch_related('facets', 'contacts')
                .order_by('-updated_at', '-id')
                .first()
            )
            payload = (
                AboutPageSerializer(about_page).data
                if about_page
                else get_default_about_payload()
            )
            cache.set(CACHE_KEY_ABOUT, payload, 300)
        return Response(payload, headers={'Cache-Control': 'public, max-age=60'})


class SectionPageView(APIView):
    """
    三大分区页面配置 API
    - GET /api/section-pages/{section}/ -> Flag Lab / Framecraft / Playfield 页面文案
    """
    def get(self, request, section):
        if section not in DEFAULT_SECTION_PAGES:
            return Response({'detail': '未知板块'}, status=status.HTTP_404_NOT_FOUND)

        cache_key = section_cache_key(section)
        payload = cache.get(cache_key)
        if payload is None:
            section_page = (
                SectionPage.objects
                .prefetch_related('tags', 'filters')
                .filter(section=section)
                .first()
            )
            payload = (
                SectionPageSerializer(section_page).data
                if section_page
                else get_default_section_page_payload(section)
            )
            cache.set(cache_key, payload, 300)
        return Response(payload, headers={'Cache-Control': 'public, max-age=60'})


class PostViewSet(viewsets.ReadOnlyModelViewSet):
    """
    文章 API
    - GET /api/posts/          → 文章列表 (支持 ?section= ?category= ?tag= ?search= 过滤)
    - GET /api/posts/{slug}/   → 文章详情 (slug 查找)
    - GET /api/posts/featured/ → 精选文章
    """
    lookup_field = 'slug'
    queryset = (
        Post.objects
        .filter(status='published')
        .select_related('category')
        .prefetch_related('tags')
    )

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PostDetailSerializer
        return PostListSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action in {'list', 'featured'}:
            qs = qs.defer('content')
        elif self.action == 'retrieve':
            approved_replies = Comment.objects.filter(is_approved=True).order_by('created_at', 'id')
            approved_top_comments = (
                Comment.objects
                .filter(is_approved=True, parent__isnull=True)
                .order_by('created_at', 'id')
                .prefetch_related(
                    Prefetch(
                        'replies',
                        queryset=approved_replies,
                        to_attr='prefetched_approved_replies',
                    )
                )
            )
            qs = qs.prefetch_related(
                Prefetch(
                    'comments',
                    queryset=approved_top_comments,
                    to_attr='prefetched_top_comments',
                )
            )

        needs_distinct = False

        # ?section=ctf 按板块过滤
        section = self.request.query_params.get('section')
        if section:
            qs = qs.filter(section=section)

        # ?category=web-sec 按分类过滤
        category = self.request.query_params.get('category')
        if category:
            qs = qs.filter(category__slug=category)

        # ?tag=sqli 按标签过滤
        tag = self.request.query_params.get('tag')
        if tag:
            qs = qs.filter(tags__slug=tag)
            needs_distinct = True

        # ?search=关键词 模糊检索标题/摘要/标签/分类
        search = (self.request.query_params.get('search') or '').strip()
        if search:
            qs = qs.filter(
                Q(title__icontains=search)
                | Q(excerpt__icontains=search)
                | Q(tags__name__icontains=search)
                | Q(category__name__icontains=search)
            )
            needs_distinct = True

        if needs_distinct:
            qs = qs.distinct()
        return qs

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        viewed_posts = request.session.get('viewed_posts', {})
        key = str(instance.pk)
        now = timezone.now()
        last_viewed = viewed_posts.get(key)
        should_count_view = True

        if last_viewed:
            try:
                should_count_view = now - timezone.datetime.fromisoformat(last_viewed) > timedelta(hours=12)
            except (ValueError, TypeError):
                should_count_view = True

        if should_count_view:
            instance.increment_views()
            viewed_posts[key] = now.isoformat()
            request.session['viewed_posts'] = viewed_posts
            request.session.modified = True

        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def featured(self, request):
        """精选文章: GET /api/posts/featured/"""
        featured = self.get_queryset().filter(is_featured=True)[:6]
        serializer = PostListSerializer(featured, many=True, context={'request': request})
        return Response(serializer.data, headers={'Cache-Control': 'public, max-age=60'})


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    分类 API
    - GET /api/categories/          → 全部分类
    - GET /api/categories/?section=ctf → 按板块筛选分类
    """
    serializer_class = CategorySerializer
    queryset = Category.objects.all()

    def get_queryset(self):
        qs = super().get_queryset()
        section = self.request.query_params.get('section')
        if section:
            qs = qs.filter(section=section)
        return qs


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    """
    标签 API
    - GET /api/tags/ → 全部标签
    """
    serializer_class = TagSerializer
    queryset = Tag.objects.all()


class MediaImageViewSet(viewsets.ModelViewSet):
    """
    内容图片上传 API
    - POST /api/images/ → 上传图片，返回 URL
    """
    serializer_class = MediaImageSerializer
    queryset = MediaImage.objects.all()
    http_method_names = ['post', 'get', 'head', 'options']
    # 个人站：图片库只允许管理员读写，避免匿名上传刷爆存储
    permission_classes = [IsAdminUser]


@staff_member_required
@require_POST
def admin_markdown_image_upload(request):
    uploaded = request.FILES.get('image')
    if not uploaded:
        return JsonResponse({'error': '请选择要上传的图片'}, status=400)
    try:
        validate_uploaded_image(uploaded)
    except ImageValidationError as exc:
        return JsonResponse({'error': str(exc)}, status=400)

    media_image = MediaImage.objects.create(image=uploaded)
    url = media_image.url
    alt_text = Path(uploaded.name).stem or '图片'
    return JsonResponse({
        'url': url,
        'markdown': f'![{alt_text}]({url})',
    })


@staff_member_required
@require_POST
def admin_clear_cache(request):
    cache.clear()
    messages.success(request, '已清空全站服务端缓存（About、分区文案、Sitemap 与 RSS 已刷新）。')
    return redirect(reverse('admin:index'))


@require_GET
def health_check(request):
    """运维健康检查端点：验证应用与数据库连接状态"""
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
    except DatabaseError:
        logger.exception('Health check database query failed')
        response = JsonResponse({'status': 'error', 'db': 'unavailable'}, status=503)
    else:
        response = JsonResponse({'status': 'ok', 'db': 'ok'}, status=200)
    response['Cache-Control'] = 'no-store'
    return response


@require_GET
def sitemap_xml(request):
    """动态生成全站 sitemap.xml（含静态主路由与所有已发布文章）"""
    base_url = _resolve_site_base_url(request)
    cached = cache.get(CACHE_KEY_SITEMAP)
    if cached and cached[0] == base_url:
        xml_body = cached[1]
    else:
        static_paths = ['/', '/ctf', '/editing', '/games', '/about']
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        ]

        for path_item in static_paths:
            loc = escape(f'{base_url}{path_item}')
            lines.append(f'  <url><loc>{loc}</loc></url>')

        posts = (
            Post.objects
            .filter(status='published')
            .order_by('-updated_at', '-id')
            .only('section', 'slug', 'updated_at', 'published_at')
        )
        for post in posts:
            encoded_slug = quote(post.slug, safe='-_.~')
            loc = escape(f'{base_url}/{post.section}/{encoded_slug}')
            dt = post.updated_at or post.published_at
            if dt:
                lastmod = timezone.localtime(dt).strftime('%Y-%m-%d')
                lines.append(f'  <url><loc>{loc}</loc><lastmod>{lastmod}</lastmod></url>')
            else:
                lines.append(f'  <url><loc>{loc}</loc></url>')

        lines.append('</urlset>')
        xml_body = '\n'.join(lines) + '\n'
        cache.set(CACHE_KEY_SITEMAP, (base_url, xml_body), 600)

    response = HttpResponse(xml_body, content_type='application/xml; charset=utf-8')
    response['Cache-Control'] = 'public, max-age=300'
    return response


@require_GET
def rss_feed_xml(request):
    """动态生成全站 RSS 2.0 订阅源（最近 20 篇已发布内容）"""
    base_url = _resolve_site_base_url(request)
    cached = cache.get(CACHE_KEY_RSS)
    if cached and cached[0] == base_url:
        xml_body = cached[1]
    else:
        posts = list(
            Post.objects
            .filter(status='published')
            .select_related('category')
            .only(
                'title', 'slug', 'section', 'excerpt',
                'published_at', 'created_at', 'updated_at',
                'category__name',
            )
            .order_by('-published_at', '-created_at', '-id')[:20]
        )
        latest_dt = (
            (posts[0].published_at or posts[0].created_at)
            if posts
            else timezone.now()
        )
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
            '  <channel>',
            '    <title>Eclipse</title>',
            f'    <link>{escape(base_url)}/</link>',
            f'    <atom:link href="{escape(base_url)}/rss.xml" rel="self" type="application/rss+xml" />',
            '    <description>Eclipse — Articles, Projects &amp; Gallery</description>',
            '    <language>zh-cn</language>',
            f'    <lastBuildDate>{escape(format_datetime(timezone.localtime(latest_dt)))}</lastBuildDate>',
        ]

        for post in posts:
            encoded_slug = quote(post.slug, safe='-_.~')
            item_url = f'{base_url}/{post.section}/{encoded_slug}'
            pub_dt = post.published_at or post.created_at
            category_name = post.category.name if post.category_id else post.get_section_display()
            description = post.excerpt or post.title
            lines.extend([
                '    <item>',
                f'      <title>{escape(post.title)}</title>',
                f'      <link>{escape(item_url)}</link>',
                f'      <guid isPermaLink="true">{escape(item_url)}</guid>',
                f'      <pubDate>{escape(format_datetime(timezone.localtime(pub_dt)))}</pubDate>',
                f'      <category>{escape(category_name)}</category>',
                f'      <description>{escape(description)}</description>',
                '    </item>',
            ])

        lines.extend([
            '  </channel>',
            '</rss>',
        ])
        xml_body = '\n'.join(lines) + '\n'
        cache.set(CACHE_KEY_RSS, (base_url, xml_body), 600)

    response = HttpResponse(xml_body, content_type='application/rss+xml; charset=utf-8')
    response['Cache-Control'] = 'public, max-age=300'
    return response
