import json
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

from django import forms
from django.contrib import admin, messages
from django.db import models
from django.db.models import Count, Q
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.text import Truncator

from .models import (
    AboutContactLink,
    AboutFacet,
    AboutPage,
    Category,
    Comment,
    MediaImage,
    Post,
    PostStatus,
    PostType,
    SectionPage,
    SectionPageFilter,
    SectionPageTag,
    Tag,
)
from .signals import invalidate_feed_caches
from .validators import ImageValidationError, validate_uploaded_image


admin.site.site_header = 'Eclipse Content Studio'
admin.site.site_title = 'Eclipse Admin'
admin.site.index_title = '内容工作台'


class PrettyJSONWidget(forms.Textarea):
    """格式化显示 JSON，保留中文字符不转义为 \\uXXXX"""

    def format_value(self, value):
        if value is None or value == '':
            return ''
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except (ValueError, TypeError):
                return value
        try:
            return json.dumps(value, ensure_ascii=False, indent=2)
        except (TypeError, ValueError):
            return super().format_value(value)


def _render_section_badge(section_code, section_label):
    return format_html(
        '<span class="ec-badge ec-badge--{}">{}</span>',
        section_code,
        section_label,
    )


class AboutFacetInline(admin.TabularInline):
    model = AboutFacet
    extra = 0
    fields = ['label', 'title', 'text', 'sort_order', 'is_visible']


class AboutContactLinkInline(admin.TabularInline):
    model = AboutContactLink
    extra = 0
    fields = ['name', 'value', 'url', 'sort_order', 'is_visible']


@admin.register(AboutPage)
class AboutPageAdmin(admin.ModelAdmin):
    list_display = [
        'brand_name',
        'kicker',
        'visible_facets_count',
        'visible_contacts_count',
        'frontend_link',
        'updated_at',
    ]
    readonly_fields = ['updated_at']
    inlines = [AboutFacetInline, AboutContactLinkInline]
    save_on_top = True
    fieldsets = (
        ('首屏内容', {
            'fields': ('brand_name', 'kicker', 'hero_title', 'hero_body'),
        }),
        ('身份卡片', {
            'fields': ('identity_mark', 'identity_name', 'identity_meta'),
        }),
        ('Current Direction', {
            'fields': ('current_direction_label', 'current_direction'),
        }),
        ('Contact', {
            'fields': ('contact_label',),
        }),
        ('系统信息', {
            'classes': ('collapse',),
            'fields': ('updated_at',),
        }),
    )
    formfield_overrides = {
        models.TextField: {
            'widget': forms.Textarea(attrs={
                'rows': 5,
                'style': 'font-size: 14px; line-height: 1.7;',
            })
        }
    }

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(
                _visible_facets=Count('facets', filter=Q(facets__is_visible=True), distinct=True),
                _visible_contacts=Count('contacts', filter=Q(contacts__is_visible=True), distinct=True),
            )
        )

    @admin.display(description='展示卡片')
    def visible_facets_count(self, obj):
        return f'{getattr(obj, "_visible_facets", 0)} 项'

    @admin.display(description='联系方式')
    def visible_contacts_count(self, obj):
        return f'{getattr(obj, "_visible_contacts", 0)} 项'

    @admin.display(description='前台')
    def frontend_link(self, obj):
        return mark_safe(
            '<a class="ec-front-link" href="/about" target="_blank" rel="noopener">查看 About ↗</a>'
        )


class SectionPageTagInline(admin.TabularInline):
    model = SectionPageTag
    extra = 0
    fields = ['name', 'sort_order', 'is_visible']


class SectionPageFilterInline(admin.TabularInline):
    model = SectionPageFilter
    extra = 0
    fields = ['name', 'slug', 'sort_order', 'is_visible']


@admin.register(SectionPage)
class SectionPageAdmin(admin.ModelAdmin):
    list_display = [
        'section_badge',
        'title',
        'eyebrow',
        'visible_tags_count',
        'visible_filters_count',
        'frontend_link',
        'updated_at',
    ]
    list_display_links = ['section_badge', 'title']
    list_filter = ['section']
    search_fields = ['title', 'description', 'manifesto']
    readonly_fields = ['updated_at']
    inlines = [SectionPageTagInline, SectionPageFilterInline]
    save_on_top = True
    fieldsets = (
        ('基础展示', {
            'fields': ('section', 'eyebrow', 'title', 'description', 'manifesto', 'index_label', 'empty_text', 'filter_aria_label'),
        }),
        ('统计文案', {
            'fields': ('stat_one_value', 'stat_one_label', 'stat_two_value', 'stat_two_label'),
        }),
        ('页面专属文案 JSON', {
            'fields': ('extra',),
            'description': '用于 Projects 卡片、Gallery 时间线与侧栏等页面专属文案（已自动格式化中文展示）。',
        }),
        ('系统信息', {
            'classes': ('collapse',),
            'fields': ('updated_at',),
        }),
    )
    formfield_overrides = {
        models.TextField: {
            'widget': forms.Textarea(attrs={
                'rows': 5,
                'style': 'font-size: 14px; line-height: 1.7;',
            })
        },
        models.JSONField: {
            'widget': PrettyJSONWidget(attrs={
                'rows': 18,
                'style': 'font-family: Cascadia Code, JetBrains Mono, Consolas, monospace; font-size: 13px; line-height: 1.6;',
            })
        },
    }

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(
                _visible_tags=Count('tags', filter=Q(tags__is_visible=True), distinct=True),
                _visible_filters=Count('filters', filter=Q(filters__is_visible=True), distinct=True),
            )
        )

    @admin.display(description='板块', ordering='section')
    def section_badge(self, obj):
        return _render_section_badge(obj.section, obj.get_section_display())

    @admin.display(description='展示标签')
    def visible_tags_count(self, obj):
        return f'{getattr(obj, "_visible_tags", 0)} 个'

    @admin.display(description='筛选胶囊')
    def visible_filters_count(self, obj):
        return f'{getattr(obj, "_visible_filters", 0)} 个'

    @admin.display(description='前台')
    def frontend_link(self, obj):
        return format_html(
            '<a class="ec-front-link" href="/{}" target="_blank" rel="noopener">打开板块 ↗</a>',
            obj.section,
        )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'section_badge', 'post_count', 'description']
    list_filter = ['section']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_post_count=Count('posts', distinct=True))

    @admin.display(description='所属板块', ordering='section')
    def section_badge(self, obj):
        return _render_section_badge(obj.section, obj.get_section_display())

    @admin.display(description='文章数', ordering='_post_count')
    def post_count(self, obj):
        return f'{getattr(obj, "_post_count", 0)} 篇'


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'color', 'color_preview', 'post_count']
    search_fields = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_post_count=Count('posts', distinct=True))

    @admin.display(description='预览')
    def color_preview(self, obj):
        return format_html(
            '<span style="display:inline-flex;align-items:center;gap:6px;">'
            '<span style="display:inline-block;width:16px;height:16px;border-radius:4px;background:{};border:1px solid rgba(0,0,0,.22);"></span>'
            '<span style="display:inline-block;padding:2px 9px;border-radius:999px;font-size:11.5px;font-weight:600;border:1px solid {};color:{};">#{}</span>'
            '</span>',
            obj.color,
            obj.color,
            obj.color,
            obj.name,
        )

    @admin.display(description='关联文章', ordering='_post_count')
    def post_count(self, obj):
        return f'{getattr(obj, "_post_count", 0)} 篇'


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    change_form_template = 'admin/blog/post/change_form.html'

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == 'content':
            # Markdown whitespace can be meaningful; Django CharField strips it by default.
            field.strip = False
        return field

    list_select_related = ['category']
    list_display = [
        'cover_thumb',
        'title',
        'section_badge',
        'type_badge',
        'category',
        'status',
        'is_featured',
        'views_count',
        'published_at',
        'frontend_link',
    ]
    list_display_links = ['cover_thumb', 'title']
    list_filter = ['section', 'post_type', 'status', 'is_featured', 'category', 'tags']
    list_editable = ['status', 'is_featured']
    list_per_page = 25
    show_full_result_count = False
    search_fields = ['title', 'slug', 'excerpt', 'content']
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ['tags']
    date_hierarchy = 'created_at'
    readonly_fields = [
        'cover_preview',
        'video_preview',
        'views_count',
        'created_at',
        'updated_at',
    ]
    save_on_top = True
    actions = [
        'publish_posts',
        'move_to_draft',
        'mark_featured',
        'unmark_featured',
        'duplicate_as_draft',
    ]
    formfield_overrides = {
        models.TextField: {
            'widget': forms.Textarea(attrs={
                'rows': 24,
                'style': 'font-family: Cascadia Code, JetBrains Mono, Consolas, monospace; font-size: 14px; line-height: 1.7;',
            })
        }
    }

    fieldsets = (
        ('文章正文', {
            'fields': ('title', 'content'),
        }),
        ('摘要与封面', {
            'fields': ('excerpt', 'cover_image', 'cover_preview'),
        }),
        ('文章地址', {
            'fields': ('slug',),
        }),
        ('分类与展示', {
            'fields': ('section', 'post_type', 'category', 'tags'),
        }),
        ('视频设置', {
            'fields': ('video_url', 'video_preview'),
            'description': '视频内容选择“视频”类型后，填写 B 站、YouTube、Vimeo 或可直接播放的视频地址。',
        }),
        ('发布设置', {
            'fields': ('status', 'is_featured', 'published_at'),
        }),
        ('系统信息', {
            'classes': ('collapse',),
            'fields': ('views_count', 'created_at', 'updated_at'),
        }),
    )

    def save_model(self, request, obj, form, change):
        if obj.status == PostStatus.PUBLISHED and not obj.published_at:
            obj.published_at = timezone.now()
        super().save_model(request, obj, form, change)

    @admin.display(description='封面')
    def cover_thumb(self, obj):
        if not obj.cover_image:
            return mark_safe('<span class="ec-thumb--empty">无封面</span>')
        return format_html(
            '<img class="ec-thumb" src="{}" data-full-src="{}" alt="{}" loading="lazy" />',
            obj.cover_image.url,
            obj.cover_image.url,
            obj.title,
        )

    @admin.display(description='板块', ordering='section')
    def section_badge(self, obj):
        return _render_section_badge(obj.section, obj.get_section_display())

    @admin.display(description='类型', ordering='post_type')
    def type_badge(self, obj):
        kind = 'video' if obj.post_type == PostType.VIDEO else 'article'
        return format_html(
            '<span class="ec-badge ec-badge--{}">{}</span>',
            kind,
            obj.get_post_type_display(),
        )

    @admin.display(description='前台')
    def frontend_link(self, obj):
        if obj.status != PostStatus.PUBLISHED:
            return mark_safe('<span class="ec-badge ec-badge--draft">未发布</span>')
        encoded_slug = quote(obj.slug, safe='-_.~')
        return format_html(
            '<a class="ec-front-link" href="/{}/{}" target="_blank" rel="noopener">查看 ↗</a>',
            obj.section,
            encoded_slug,
        )

    @admin.display(description='封面预览')
    def cover_preview(self, obj):
        if not obj.cover_image:
            return '上传封面图后显示预览'
        return format_html(
            '<img src="{}" style="max-width:420px;max-height:236px;border-radius:8px;object-fit:cover;border:1px solid rgba(0,0,0,.12);" />',
            obj.cover_image.url,
        )

    @admin.display(description='视频预览')
    def video_preview(self, obj):
        if not obj.video_url:
            return '填写视频链接后显示预览'

        embed_url = self.get_video_embed_url(obj.video_url)
        link_html = format_html(
            '<p style="margin:8px 0 0;"><a href="{}" target="_blank" rel="noopener">打开原链接</a></p>',
            obj.video_url,
        )
        if not embed_url:
            return format_html(
                '<p style="margin:0 0 8px;color:#6b7280;">暂不能内嵌预览，但前台会保留原链接。</p>{}',
                link_html,
            )

        if embed_url['type'] == 'direct':
            return format_html(
                '<video src="{}" controls preload="metadata" style="width:100%;max-width:720px;aspect-ratio:16/9;background:#000;border-radius:8px;"></video>{}',
                embed_url['src'],
                link_html,
            )

        return format_html(
            '<div style="width:100%;max-width:720px;aspect-ratio:16/9;border-radius:8px;overflow:hidden;background:#000;">'
            '<iframe src="{}" style="width:100%;height:100%;border:0;" allowfullscreen loading="lazy"></iframe>'
            '</div>{}',
            embed_url['src'],
            link_html,
        )

    def get_video_embed_url(self, url):
        parsed = urlparse(url)
        host = parsed.netloc.lower().removeprefix('www.')
        path = parsed.path.strip('/')
        query = parse_qs(parsed.query)

        if host in {'youtube.com', 'm.youtube.com'} and path == 'watch':
            video_id = query.get('v', [''])[0]
            if video_id:
                return {'type': 'iframe', 'src': f'https://www.youtube.com/embed/{video_id}'}
        if host == 'youtu.be' and path:
            video_id = path.split('/')[0]
            return {'type': 'iframe', 'src': f'https://www.youtube.com/embed/{video_id}'}
        if host == 'youtube.com' and path.startswith('embed/'):
            return {'type': 'iframe', 'src': url}

        if host.endswith('bilibili.com') and path.startswith('video/'):
            bvid = path.split('/')[1] if len(path.split('/')) > 1 else ''
            if bvid.startswith('BV'):
                return {'type': 'iframe', 'src': f'https://player.bilibili.com/player.html?bvid={bvid}&high_quality=1'}
        if host == 'player.bilibili.com':
            return {'type': 'iframe', 'src': url}

        if host == 'vimeo.com' and path:
            video_id = path.split('/')[0]
            if video_id.isdigit():
                return {'type': 'iframe', 'src': f'https://player.vimeo.com/video/{video_id}'}
        if host == 'player.vimeo.com' and path.startswith('video/'):
            return {'type': 'iframe', 'src': url}

        if parsed.path.lower().endswith(('.mp4', '.webm', '.mov')):
            return {'type': 'direct', 'src': url}

        return None

    class Media:
        css = {
            'all': (
                'blog/vendor/vditor/dist/index.css',
                'blog/admin/markdown_editor.css',
            ),
        }
        js = (
            'blog/vendor/vditor/dist/index.min.js',
            'blog/vendor/markdown-it/markdown-it.min.js',
            'blog/admin/markdown_preservation.js',
            'blog/admin/post_markdown_editor.js',
        )

    @admin.action(description='发布选中的内容')
    def publish_posts(self, request, queryset):
        now = timezone.now()
        queryset.filter(published_at__isnull=True).update(status=PostStatus.PUBLISHED, published_at=now)
        updated = queryset.update(status=PostStatus.PUBLISHED)
        invalidate_feed_caches()
        self.message_user(request, f'已发布 {updated} 篇内容并刷新 Sitemap/RSS 缓存。', messages.SUCCESS)

    @admin.action(description='移回草稿')
    def move_to_draft(self, request, queryset):
        updated = queryset.update(status=PostStatus.DRAFT)
        invalidate_feed_caches()
        self.message_user(request, f'已将 {updated} 篇内容移回草稿。', messages.INFO)

    @admin.action(description='设为精选')
    def mark_featured(self, request, queryset):
        updated = queryset.update(is_featured=True)
        self.message_user(request, f'已将 {updated} 篇内容设为精选。', messages.SUCCESS)

    @admin.action(description='取消精选')
    def unmark_featured(self, request, queryset):
        updated = queryset.update(is_featured=False)
        self.message_user(request, f'已取消 {updated} 篇内容的精选标记。', messages.INFO)

    @admin.action(description='复制为草稿副本')
    def duplicate_as_draft(self, request, queryset):
        created = 0
        for post in queryset.prefetch_related('tags'):
            base_slug = f'{post.slug[:180]}-copy'
            candidate = base_slug
            suffix = 2
            while Post.objects.filter(slug=candidate).exists():
                candidate = f'{base_slug}-{suffix}'
                suffix += 1
            tags = list(post.tags.all())
            cloned = Post.objects.create(
                title=f'{post.title[:190]}（副本）',
                slug=candidate,
                excerpt=post.excerpt,
                content=post.content,
                cover_image=post.cover_image,
                section=post.section,
                post_type=post.post_type,
                category=post.category,
                status=PostStatus.DRAFT,
                is_featured=False,
                video_url=post.video_url,
                views_count=0,
                published_at=None,
            )
            if tags:
                cloned.tags.set(tags)
            created += 1
        self.message_user(request, f'已复制 {created} 篇内容为草稿副本。', messages.SUCCESS)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_select_related = ['post', 'parent']
    list_display = ['nickname', 'content_preview', 'post', 'reply_target', 'is_approved', 'created_at']
    list_filter = ['is_approved', 'created_at']
    list_editable = ['is_approved']
    search_fields = ['nickname', 'content', 'post__title']
    actions = ['approve_comments', 'reject_comments']

    @admin.display(description='评论摘要')
    def content_preview(self, obj):
        return Truncator(obj.content).chars(64)

    @admin.display(description='回复对象')
    def reply_target(self, obj):
        if not obj.parent_id:
            return '主评论'
        return f'@{obj.parent.nickname}'

    @admin.action(description='审核通过')
    def approve_comments(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(request, f'已审核通过 {updated} 条评论。', messages.SUCCESS)

    @admin.action(description='取消通过')
    def reject_comments(self, request, queryset):
        updated = queryset.update(is_approved=False)
        self.message_user(request, f'已取消通过 {updated} 条评论。', messages.INFO)


class MediaImageAdminForm(forms.ModelForm):
    class Meta:
        model = MediaImage
        fields = ['image']

    def clean_image(self):
        uploaded = self.cleaned_data.get('image')
        if uploaded and hasattr(uploaded, 'content_type'):
            try:
                validate_uploaded_image(uploaded)
            except ImageValidationError as exc:
                raise forms.ValidationError(str(exc))
        return uploaded


@admin.register(MediaImage)
class MediaImageAdmin(admin.ModelAdmin):
    form = MediaImageAdminForm
    list_display = ['thumb_preview', 'filename_display', 'quick_copy', 'uploaded_at']
    list_display_links = ['thumb_preview', 'filename_display']
    search_fields = ['image']
    date_hierarchy = 'uploaded_at'
    readonly_fields = ['uploaded_at', 'image_url', 'markdown_url', 'preview']
    fields = ['image', 'preview', 'image_url', 'markdown_url', 'uploaded_at']
    list_per_page = 30

    @admin.display(description='缩略图')
    def thumb_preview(self, obj):
        if not obj.image:
            return mark_safe('<span class="ec-thumb--empty">空</span>')
        return format_html(
            '<img class="ec-thumb" src="{}" data-full-src="{}" alt="{}" loading="lazy" />',
            obj.url,
            obj.url,
            Path(obj.image.name).name,
        )

    @admin.display(description='文件', ordering='image')
    def filename_display(self, obj):
        if not obj.image:
            return '—'
        name = Path(obj.image.name).name
        size_label = ''
        try:
            size_kb = obj.image.size / 1024
            size_label = f'{size_kb:.0f} KB' if size_kb < 1024 else f'{size_kb / 1024:.2f} MB'
        except OSError:
            size_label = ''
        if size_label:
            return format_html(
                '<strong>{}</strong><br><span style="font-size:11.5px;color:var(--ec-muted);">{} · {}</span>',
                name,
                obj.image.name,
                size_label,
            )
        return format_html('<strong>{}</strong>', name)

    @admin.display(description='快捷复制')
    def quick_copy(self, obj):
        if not obj.image:
            return '—'
        alt = Path(obj.image.name).stem or '图片'
        markdown = f'![{alt}]({obj.url})'
        return format_html(
            '<span class="ec-copy-group">'
            '<button type="button" class="ec-copy-btn" data-copy-text="{}">复制 URL</button>'
            '<button type="button" class="ec-copy-btn" data-copy-text="{}">复制 Markdown</button>'
            '</span>',
            obj.url,
            markdown,
        )

    @admin.display(description='预览')
    def preview(self, obj):
        if not obj.pk:
            return '上传后显示预览'
        return format_html(
            '<img src="{}" style="max-width:360px;max-height:220px;border-radius:6px;object-fit:cover;" />',
            obj.url,
        )

    @admin.display(description='图片 URL')
    def image_url(self, obj):
        if not obj.pk:
            return '上传后生成 URL'
        return format_html(
            '<div style="display:flex;gap:8px;align-items:center;max-width:680px;">'
            '<input value="{}" readonly style="flex:1;font-family:monospace;padding:6px 8px;" />'
            '<button type="button" class="ec-copy-btn" data-copy-text="{}">复制</button>'
            '</div>',
            obj.url,
            obj.url,
        )

    @admin.display(description='Markdown 引用')
    def markdown_url(self, obj):
        if not obj.image:
            return '上传后生成 Markdown 引用'
        markdown = f'![图片]({obj.url})'
        return format_html(
            '<div style="display:flex;gap:8px;align-items:center;max-width:680px;">'
            '<input value="{}" readonly style="flex:1;font-family:monospace;padding:6px 8px;" />'
            '<button type="button" class="ec-copy-btn" data-copy-text="{}">复制</button>'
            '</div>',
            markdown,
            markdown,
        )
