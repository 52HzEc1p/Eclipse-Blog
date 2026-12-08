from django.db.models import Q
from rest_framework import serializers
from .validators import ImageValidationError, validate_uploaded_image
from .models import (
    DEFAULT_ABOUT_FACETS,
    DEFAULT_ABOUT_CONTACTS,
    DEFAULT_ABOUT_PAGE,
    DEFAULT_SECTION_PAGES,
    AboutContactLink,
    AboutFacet,
    AboutPage,
    Post,
    Category,
    Tag,
    Comment,
    MediaImage,
    SectionPage,
)


class AboutFacetSerializer(serializers.ModelSerializer):
    """About 页面卡片序列化器"""
    class Meta:
        model = AboutFacet
        fields = ['label', 'title', 'text']


class AboutContactLinkSerializer(serializers.ModelSerializer):
    """About 页面联系方式序列化器"""
    class Meta:
        model = AboutContactLink
        fields = ['name', 'value', 'url']


class AboutPageSerializer(serializers.ModelSerializer):
    """About 页面序列化器"""
    facets = serializers.SerializerMethodField()
    contacts = serializers.SerializerMethodField()

    class Meta:
        model = AboutPage
        fields = [
            'brand_name',
            'kicker',
            'hero_title',
            'hero_body',
            'identity_mark',
            'identity_name',
            'identity_meta',
            'current_direction_label',
            'current_direction',
            'contact_label',
            'facets',
            'contacts',
        ]

    def get_facets(self, obj):
        facets = sorted(
            (item for item in obj.facets.all() if item.is_visible),
            key=lambda item: (item.sort_order, item.id),
        )
        return AboutFacetSerializer(facets, many=True).data

    def get_contacts(self, obj):
        contacts = sorted(
            (item for item in obj.contacts.all() if item.is_visible),
            key=lambda item: (item.sort_order, item.id),
        )
        return AboutContactLinkSerializer(contacts, many=True).data


def get_default_about_payload():
    return {
        **DEFAULT_ABOUT_PAGE,
        'facets': DEFAULT_ABOUT_FACETS,
        'contacts': DEFAULT_ABOUT_CONTACTS,
    }


class SectionPageSerializer(serializers.ModelSerializer):
    """三大分区页面配置序列化器"""
    stat_one = serializers.SerializerMethodField()
    stat_two = serializers.SerializerMethodField()
    tags = serializers.SerializerMethodField()
    filters = serializers.SerializerMethodField()

    class Meta:
        model = SectionPage
        fields = [
            'section',
            'eyebrow',
            'title',
            'description',
            'manifesto',
            'index_label',
            'stat_one',
            'stat_two',
            'tags',
            'filters',
            'empty_text',
            'filter_aria_label',
            'extra',
        ]

    def get_stat_one(self, obj):
        return {'value': obj.stat_one_value, 'label': obj.stat_one_label}

    def get_stat_two(self, obj):
        return {'value': obj.stat_two_value, 'label': obj.stat_two_label}

    def get_tags(self, obj):
        tags = sorted(
            (item for item in obj.tags.all() if item.is_visible),
            key=lambda item: (item.sort_order, item.id),
        )
        return [item.name for item in tags]

    def get_filters(self, obj):
        filters_qs = sorted(
            (item for item in obj.filters.all() if item.is_visible),
            key=lambda item: (item.sort_order, item.id),
        )
        return [
            {'name': item.name, 'slug': item.slug or None}
            for item in filters_qs
        ]


def get_default_section_page_payload(section):
    page = DEFAULT_SECTION_PAGES[section]
    return {
        'section': section,
        'eyebrow': page['eyebrow'],
        'title': page['title'],
        'description': page['description'],
        'manifesto': page['manifesto'],
        'index_label': page['index_label'],
        'stat_one': page['stat_one'],
        'stat_two': page['stat_two'],
        'tags': page['tags'],
        'filters': page['filters'],
        'empty_text': page['empty_text'],
        'filter_aria_label': page['filter_aria_label'],
        'extra': page['extra'],
    }


class TagSerializer(serializers.ModelSerializer):
    """标签序列化器"""
    class Meta:
        model = Tag
        fields = ['id', 'name', 'slug', 'color']


class CategorySerializer(serializers.ModelSerializer):
    """分类序列化器"""
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'section', 'description']


class CommentSerializer(serializers.ModelSerializer):
    """评论序列化器 (列表用，不含子评论)"""
    class Meta:
        model = Comment
        fields = ['id', 'nickname', 'content', 'parent', 'created_at']


class PostListSerializer(serializers.ModelSerializer):
    """文章列表序列化器 — 不含正文，节省流量"""
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = Post
        fields = [
            'id', 'title', 'slug', 'excerpt', 'cover_image',
            'section', 'post_type', 'category', 'tags',
            'is_featured', 'video_url', 'views_count',
            'created_at', 'published_at',
        ]


class PostDetailSerializer(serializers.ModelSerializer):
    """文章详情序列化器 — 含正文、已审核评论及上下篇导航"""
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    comments = serializers.SerializerMethodField()
    prev_post = serializers.SerializerMethodField()
    next_post = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            'id', 'title', 'slug', 'excerpt', 'content', 'cover_image',
            'section', 'post_type', 'category', 'tags',
            'is_featured', 'video_url', 'views_count',
            'created_at', 'updated_at', 'published_at',
            'comments', 'prev_post', 'next_post',
        ]

    def get_comments(self, obj):
        # 优先复用 prefetch_related 缓存，避免 N+1 查询
        if hasattr(obj, 'prefetched_top_comments'):
            top_level = obj.prefetched_top_comments
        else:
            top_level = obj.comments.filter(is_approved=True, parent__isnull=True).prefetch_related('replies')
        return CommentWithRepliesSerializer(top_level, many=True).data

    def _get_sibling_posts(self, obj):
        cache_key = f'_siblings_{obj.pk}'
        if not hasattr(self, cache_key):
            base_qs = (
                Post.objects
                .filter(status='published', section=obj.section)
                .exclude(post_type='video', content='')
            )
            # 按 -created_at, -id 排序：上一篇是更新的一篇，下一篇是更早的一篇（索引 O(1) 查询）
            prev_item = (
                base_qs
                .filter(
                    Q(created_at__gt=obj.created_at)
                    | Q(created_at=obj.created_at, id__gt=obj.id)
                )
                .order_by('created_at', 'id')
                .values('slug', 'title')
                .first()
            )
            next_item = (
                base_qs
                .filter(
                    Q(created_at__lt=obj.created_at)
                    | Q(created_at=obj.created_at, id__lt=obj.id)
                )
                .order_by('-created_at', '-id')
                .values('slug', 'title')
                .first()
            )
            setattr(self, cache_key, (prev_item, next_item))
        return getattr(self, cache_key)

    def get_prev_post(self, obj):
        return self._get_sibling_posts(obj)[0]

    def get_next_post(self, obj):
        return self._get_sibling_posts(obj)[1]


class CommentWithRepliesSerializer(serializers.ModelSerializer):
    """带子评论的评论序列化器"""
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ['id', 'nickname', 'content', 'created_at', 'replies']

    def get_replies(self, obj):
        if hasattr(obj, 'prefetched_approved_replies'):
            replies = obj.prefetched_approved_replies
        else:
            replies = obj.replies.filter(is_approved=True)
        return CommentSerializer(replies, many=True).data


class MediaImageSerializer(serializers.ModelSerializer):
    """内容图片序列化器"""
    url = serializers.SerializerMethodField()

    class Meta:
        model = MediaImage
        fields = ['id', 'image', 'url', 'uploaded_at']
        read_only_fields = ['id', 'url', 'uploaded_at']

    def validate_image(self, value):
        try:
            validate_uploaded_image(value)
        except ImageValidationError as exc:
            raise serializers.ValidationError(str(exc))
        return value

    def get_url(self, obj):
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.url)
        return obj.url
