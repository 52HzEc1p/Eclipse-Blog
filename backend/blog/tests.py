from datetime import timedelta
from io import BytesIO
from xml.etree import ElementTree as ET

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from PIL import Image

from .admin import MediaImageAdmin, MediaImageAdminForm, PostAdmin, PrettyJSONWidget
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
    Section,
    SectionPage,
    SectionPageFilter,
    SectionPageTag,
    Tag,
)


def make_test_png_bytes(size=(2, 2), color=(220, 38, 38)) -> bytes:
    buf = BytesIO()
    Image.new('RGB', size, color=color).save(buf, format='PNG')
    return buf.getvalue()


class AboutPageApiTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_about_endpoint_returns_default_page_content(self):
        response = self.client.get('/api/about/')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['brand_name'], 'Eclipse')
        self.assertEqual(payload['hero_title'], '你好，这里是你的名字。')
        self.assertIn('current_direction', payload)
        self.assertEqual(payload['current_direction_label'], '正在做的事')
        self.assertEqual(payload['contact_label'], '找到你')
        self.assertEqual(
            [contact['name'] for contact in payload['contacts']],
            ['GitHub', 'Website'],
        )
        self.assertEqual(len(payload['facets']), 3)
        self.assertNotIn('Name', [facet['label'] for facet in payload['facets']])
        self.assertEqual(
            [facet['title'] for facet in payload['facets']],
            ['Articles', 'Projects', 'Gallery'],
        )

    def test_about_endpoint_uses_editable_admin_content_and_hidden_facets(self):
        self.client.get('/api/about/')

        about_page = AboutPage.objects.create(
            brand_name='Moonlit Studio',
            kicker='ABOUT / MOON',
            hero_title='新的标题',
            hero_body='新的简介',
            identity_mark='Moon',
            identity_name='Studio',
            identity_meta='Editing / Notes',
            current_direction_label='Now Building',
            current_direction='新的 Current Direction',
            contact_label='Find Me',
        )
        AboutFacet.objects.create(
            about_page=about_page,
            label='Visible',
            title='会展示的卡片',
            text='后台可以修改这里的内容。',
            sort_order=1,
        )
        AboutFacet.objects.create(
            about_page=about_page,
            label='Hidden',
            title='多余卡片',
            text='这个不应该出现在前台。',
            sort_order=2,
            is_visible=False,
        )
        AboutContactLink.objects.create(
            about_page=about_page,
            name='GitHub',
            value='代码和项目',
            url='https://github.com/example',
            sort_order=1,
        )
        AboutContactLink.objects.create(
            about_page=about_page,
            name='Hidden Contact',
            value='不展示',
            url='https://example.com/hidden',
            sort_order=2,
            is_visible=False,
        )

        response = self.client.get('/api/about/')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['brand_name'], 'Moonlit Studio')
        self.assertEqual(payload['hero_title'], '新的标题')
        self.assertEqual(payload['current_direction_label'], 'Now Building')
        self.assertEqual(payload['current_direction'], '新的 Current Direction')
        self.assertEqual(payload['contact_label'], 'Find Me')
        self.assertEqual(payload['contacts'], [
            {
                'name': 'GitHub',
                'value': '代码和项目',
                'url': 'https://github.com/example',
            }
        ])
        self.assertEqual(payload['facets'], [
            {
                'label': 'Visible',
                'title': '会展示的卡片',
                'text': '后台可以修改这里的内容。',
            }
        ])


class SectionPageApiTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_section_page_endpoint_returns_default_editable_copy(self):
        response = self.client.get('/api/section-pages/ctf/')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['section'], 'ctf')
        self.assertEqual(payload['title'], 'Articles')
        self.assertEqual(payload['eyebrow'], '// article archive')
        self.assertEqual(payload['stat_one'], {'value': 'Aa', 'label': 'ideas & stories'})
        self.assertEqual(payload['filters'][0], {'name': 'All', 'slug': None})
        self.assertIn('notes', payload['tags'])

    def test_section_page_endpoint_uses_admin_copy_and_hides_items(self):
        self.client.get('/api/section-pages/editing/')

        section_page = SectionPage.objects.get(section=Section.EDITING)
        section_page.title = 'New Frame'
        section_page.eyebrow = 'custom eyebrow'
        section_page.description = 'custom description'
        section_page.manifesto = 'custom manifesto'
        section_page.index_label = 'CUSTOM / INDEX'
        section_page.stat_one_value = 'S1'
        section_page.stat_one_label = 'stat one'
        section_page.stat_two_value = 'S2'
        section_page.stat_two_label = 'stat two'
        section_page.empty_text = 'custom empty'
        section_page.filter_aria_label = 'custom filter label'
        section_page.extra = {'craft_title': 'Custom Craft'}
        section_page.save()
        section_page.tags.update(is_visible=False)
        section_page.filters.update(is_visible=False)
        SectionPageTag.objects.create(section_page=section_page, name='visible tag', sort_order=1)
        SectionPageTag.objects.create(section_page=section_page, name='hidden tag', sort_order=2, is_visible=False)
        SectionPageFilter.objects.create(section_page=section_page, name='All Custom', slug='', sort_order=1)
        SectionPageFilter.objects.create(section_page=section_page, name='Hidden Filter', slug='hidden', sort_order=2, is_visible=False)

        response = self.client.get('/api/section-pages/editing/')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['title'], 'New Frame')
        self.assertEqual(payload['stat_two'], {'value': 'S2', 'label': 'stat two'})
        self.assertEqual(payload['tags'], ['visible tag'])
        self.assertEqual(payload['filters'], [{'name': 'All Custom', 'slug': None}])
        self.assertEqual(payload['extra']['craft_title'], 'Custom Craft')


class PostViewCountTests(TestCase):
    def test_repeated_post_detail_views_from_same_session_count_once(self):
        post = Post.objects.create(
            title='SQL note',
            slug='sql-note',
            section=Section.CTF,
            status=PostStatus.PUBLISHED,
            published_at=timezone.now(),
        )

        first = self.client.get('/api/posts/sql-note/')
        second = self.client.get('/api/posts/sql-note/')
        post.refresh_from_db()

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(post.views_count, 1)

    def test_increment_views_does_not_overwrite_updated_at(self):
        post = Post.objects.create(
            title='Atomic Views Note',
            slug='atomic-views-note',
            section=Section.CTF,
            status=PostStatus.PUBLISHED,
            published_at=timezone.now(),
        )
        past = timezone.now() - timedelta(days=3)
        Post.objects.filter(pk=post.pk).update(updated_at=past)
        post.refresh_from_db()
        original_updated_at = post.updated_at

        response = self.client.get('/api/posts/atomic-views-note/')
        post.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['views_count'], 1)
        self.assertEqual(post.views_count, 1)
        self.assertEqual(post.updated_at, original_updated_at)


class PostPaginationAndSearchTests(TestCase):
    def test_posts_list_respects_page_size_query_param(self):
        for index in range(9):
            Post.objects.create(
                title=f'Article note {index}',
                slug=f'article-note-{index}',
                section=Section.CTF,
                status=PostStatus.PUBLISHED,
                published_at=timezone.now(),
            )

        response = self.client.get('/api/posts/?section=ctf&page_size=8')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['count'], 9)
        self.assertEqual(len(payload['results']), 8)

    def test_posts_list_supports_higher_page_size_up_to_50_without_n_plus_1(self):
        category = Category.objects.create(name='Notes', slug='notes', section=Section.CTF)
        tag = Tag.objects.create(name='Guide', slug='guide')
        for index in range(12):
            post = Post.objects.create(
                title=f'Batch note {index}',
                slug=f'batch-note-{index}',
                section=Section.CTF,
                category=category,
                status=PostStatus.PUBLISHED,
                published_at=timezone.now(),
            )
            post.tags.add(tag)

        with self.assertNumQueries(3):
            response = self.client.get('/api/posts/?section=ctf&page_size=20')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['count'], 12)
        self.assertEqual(len(payload['results']), 12)

    def test_posts_search_filters_and_deduplicates_multi_tag_matches(self):
        category = Category.objects.create(name='Notes', slug='notes', section=Section.CTF)
        tag_a = Tag.objects.create(name='Shader', slug='shader')
        tag_b = Tag.objects.create(name='WebGL Shader', slug='webgl-shader')

        matched = Post.objects.create(
            title='Intro Shader Guide',
            slug='intro-shader-guide',
            excerpt='Fragment shader breakdown',
            section=Section.CTF,
            category=category,
            status=PostStatus.PUBLISHED,
            published_at=timezone.now(),
        )
        matched.tags.add(tag_a, tag_b)

        Post.objects.create(
            title='Color Grading Note',
            slug='color-grading-note',
            excerpt='LUT workflow',
            section=Section.EDITING,
            status=PostStatus.PUBLISHED,
            published_at=timezone.now(),
        )

        response = self.client.get('/api/posts/?search=shader')
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['count'], 1)
        self.assertEqual(payload['results'][0]['slug'], 'intro-shader-guide')


class PostAdminWorkspaceTests(TestCase):
    def setUp(self):
        self.post_admin = PostAdmin(Post, admin.site)

    def test_video_preview_embeds_supported_video_links(self):
        post = Post(
            title='Video note',
            section=Section.EDITING,
            post_type=PostType.VIDEO,
            video_url='https://www.bilibili.com/video/BV1xx411c7mD/',
        )

        preview = self.post_admin.video_preview(post)

        self.assertIn('iframe', preview)
        self.assertIn('player.bilibili.com/player.html?bvid=BV1xx411c7mD', preview)
        self.assertIn('打开原链接', preview)

    def test_cover_preview_renders_uploaded_cover(self):
        post = Post(
            title='Article note',
            section=Section.CTF,
            post_type=PostType.ARTICLE,
            cover_image='covers/2026/05/sample.jpg',
        )

        preview = self.post_admin.cover_preview(post)

        self.assertIn('img', preview)
        self.assertIn('/media/covers/2026/05/sample.jpg', preview)

    def test_post_admin_groups_video_fields_separately(self):
        fieldset_names = [name for name, _ in self.post_admin.fieldsets]

        self.assertIn('视频设置', fieldset_names)
        self.assertIn('video_preview', self.post_admin.readonly_fields)

    def test_post_admin_loads_markdown_editor_assets(self):
        media_js = list(self.post_admin.media._js)
        media_css = self.post_admin.media._css.get('all', [])

        self.assertIn('blog/vendor/vditor/dist/index.min.js', media_js)
        self.assertIn('blog/admin/post_markdown_editor.js', media_js)
        self.assertIn('blog/vendor/vditor/dist/index.css', media_css)
        self.assertIn('blog/admin/markdown_editor.css', media_css)

    def test_markdown_content_keeps_leading_indentation_and_trailing_newlines(self):
        field = self.post_admin.formfield_for_dbfield(Post._meta.get_field('content'), None)
        markdown = '    indented_code()\n\n末尾空行\n\n'
        self.assertEqual(field.clean(markdown), markdown)


class MediaImageAdminWorkspaceTests(TestCase):
    def setUp(self):
        self.image_admin = MediaImageAdmin(MediaImage, admin.site)

    def test_markdown_url_is_ready_to_copy_after_upload(self):
        media_image = MediaImage(image='content/2026/05/sample.png')

        markdown = self.image_admin.markdown_url(media_image)

        self.assertIn('![图片](/media/content/2026/05/sample.png)', markdown)
        self.assertIn('readonly', markdown)


class AdminImageUploadTests(TestCase):
    def setUp(self):
        self.url = '/admin/blog/upload-image/'
        self.user = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='password',
        )

    def test_staff_can_upload_image_for_markdown_editor(self):
        self.client.force_login(self.user)
        image = SimpleUploadedFile(
            'screen.png',
            make_test_png_bytes(),
            content_type='image/png',
        )

        response = self.client.post(self.url, {'image': image})

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload['url'].startswith('/media/content/'))
        self.assertEqual(payload['markdown'], f'![screen]({payload["url"]})')

    def test_anonymous_users_cannot_upload_editor_images(self):
        image = SimpleUploadedFile(
            'screen.png',
            make_test_png_bytes(),
            content_type='image/png',
        )

        response = self.client.post(self.url, {'image': image})

        self.assertEqual(response.status_code, 302)

    def test_upload_requires_an_image_file(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url, {})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error'], '请选择要上传的图片')

    def test_upload_rejects_svg_xss_payloads(self):
        self.client.force_login(self.user)
        svg = SimpleUploadedFile(
            'payload.svg',
            b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            content_type='image/svg+xml',
        )

        response = self.client.post(self.url, {'image': svg})

        self.assertEqual(response.status_code, 400)
        self.assertIn('SVG', response.json()['error'])

    def test_upload_rejects_spoofed_image_mime_with_non_image_bytes(self):
        self.client.force_login(self.user)
        fake_png = SimpleUploadedFile(
            'spoof.png',
            b'not-really-a-png-file',
            content_type='image/png',
        )

        response = self.client.post(self.url, {'image': fake_png})

        self.assertEqual(response.status_code, 400)


class SitemapRssHealthAndSiblingNavTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_health_endpoint_reports_ok_and_no_store(self):
        response = self.client.get('/api/health/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok', 'db': 'ok'})
        self.assertEqual(response['Cache-Control'], 'no-store')

    def test_dynamic_sitemap_includes_only_published_posts_and_invalidates_cache(self):
        Post.objects.create(
            title='Published Demo Note',
            slug='published-demo-note',
            section=Section.CTF,
            status=PostStatus.PUBLISHED,
            content='hello',
        )
        Post.objects.create(
            title='Draft Note',
            slug='draft-note',
            section=Section.CTF,
            status=PostStatus.DRAFT,
            content='secret',
        )

        response = self.client.get('/sitemap.xml')

        self.assertEqual(response.status_code, 200)
        self.assertIn('application/xml', response['Content-Type'])
        xml = response.content.decode('utf-8')
        self.assertIn('/ctf</loc>', xml)
        self.assertIn('/ctf/published-demo-note</loc>', xml)
        self.assertNotIn('draft-note', xml)

        Post.objects.create(
            title='Fresh Post',
            slug='fresh-post',
            section=Section.GAMES,
            status=PostStatus.PUBLISHED,
            content='world',
        )
        refreshed = self.client.get('/sitemap.xml').content.decode('utf-8')
        self.assertIn('/games/fresh-post</loc>', refreshed)

    def test_rss_feed_returns_valid_rss_xml_with_published_posts_only(self):
        Post.objects.create(
            title='RSS Public Note',
            slug='rss-public-note',
            excerpt='RSS summary text',
            section=Section.CTF,
            status=PostStatus.PUBLISHED,
            published_at=timezone.now(),
            content='hello',
        )
        Post.objects.create(
            title='RSS Draft Note',
            slug='rss-draft-note',
            section=Section.CTF,
            status=PostStatus.DRAFT,
            content='hidden',
        )

        response = self.client.get('/rss.xml')

        self.assertEqual(response.status_code, 200)
        self.assertIn('application/rss+xml', response['Content-Type'])
        root = ET.fromstring(response.content)
        self.assertEqual(root.tag, 'rss')
        titles = [elem.text for elem in root.findall('./channel/item/title')]
        self.assertIn('RSS Public Note', titles)
        self.assertNotIn('RSS Draft Note', titles)

    def test_post_detail_returns_prev_next_and_prefetched_comments(self):
        older = Post.objects.create(
            title='Older Note',
            slug='older-note',
            section=Section.CTF,
            status=PostStatus.PUBLISHED,
            content='old',
        )
        middle = Post.objects.create(
            title='Middle Note',
            slug='middle-note',
            section=Section.CTF,
            status=PostStatus.PUBLISHED,
            content='mid',
        )
        newer = Post.objects.create(
            title='Newer Note',
            slug='newer-note',
            section=Section.CTF,
            status=PostStatus.PUBLISHED,
            content='new',
        )
        top_comment = Comment.objects.create(
            post=middle,
            nickname='Alice',
            content='Nice writeup',
            is_approved=True,
        )
        Comment.objects.create(
            post=middle,
            parent=top_comment,
            nickname='Bob',
            content='Agreed',
            is_approved=True,
        )
        Comment.objects.create(
            post=middle,
            parent=top_comment,
            nickname='Spam',
            content='Unapproved',
            is_approved=False,
        )

        response = self.client.get(f'/api/posts/{middle.slug}/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['prev_post'], {'slug': newer.slug, 'title': newer.title})
        self.assertEqual(data['next_post'], {'slug': older.slug, 'title': older.title})
        self.assertEqual(len(data['comments']), 1)
        self.assertEqual(data['comments'][0]['nickname'], 'Alice')
        self.assertEqual(len(data['comments'][0]['replies']), 1)
        self.assertEqual(data['comments'][0]['replies'][0]['nickname'], 'Bob')


class AdminPlatformTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_superuser(
            username='studio_admin',
            email='studio@example.com',
            password='password123',
        )

    def test_admin_login_and_dashboard_render_custom_studio_theme(self):
        login_resp = self.client.get('/admin/login/')
        self.assertEqual(login_resp.status_code, 200)
        self.assertContains(login_resp, 'admin_theme.css')
        self.assertContains(login_resp, 'Eclipse')

        self.client.force_login(self.user)
        Post.objects.create(
            title='Studio Dashboard Post',
            slug='studio-dashboard-post',
            section=Section.CTF,
            status=PostStatus.PUBLISHED,
            views_count=42,
            content='hello',
        )

        dash_resp = self.client.get('/admin/')
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, 'Eclipse 内容工作台')
        self.assertContains(dash_resp, 'Studio Dashboard Post')
        self.assertContains(dash_resp, '清空缓存')

    def test_all_admin_changelists_render_cleanly(self):
        self.client.force_login(self.user)
        cat = Category.objects.create(name='Notes', slug='notes', section=Section.CTF)
        tag = Tag.objects.create(name='Demo', slug='demo', color='#ef4444')
        post = Post.objects.create(
            title='Sample Post',
            slug='sample-post',
            section=Section.CTF,
            category=cat,
            status=PostStatus.PUBLISHED,
            content='body',
        )
        post.tags.add(tag)
        Comment.objects.create(post=post, nickname='Reader', content='Great!', is_approved=False)

        urls = [
            '/admin/blog/post/',
            f'/admin/blog/post/{post.pk}/change/',
            '/admin/blog/mediaimage/',
            '/admin/blog/category/',
            '/admin/blog/tag/',
            '/admin/blog/comment/',
            '/admin/blog/sectionpage/',
            '/admin/blog/aboutpage/',
            '/admin/accounts/profile/',
        ]
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f'Failed to render {url}')

    def test_clear_cache_endpoint_requires_staff_and_clears_cache(self):
        cache.set('test:key', 'value', 60)
        anon_resp = self.client.post('/admin/blog/clear-cache/')
        self.assertEqual(anon_resp.status_code, 302)
        self.assertEqual(cache.get('test:key'), 'value')

        self.client.force_login(self.user)
        staff_resp = self.client.post('/admin/blog/clear-cache/')
        self.assertEqual(staff_resp.status_code, 302)
        self.assertIsNone(cache.get('test:key'))

    def test_duplicate_as_draft_action_clones_post_and_tags(self):
        tag = Tag.objects.create(name='Notes', slug='notes')
        post = Post.objects.create(
            title='Original Note',
            slug='original-note',
            section=Section.CTF,
            status=PostStatus.PUBLISHED,
            is_featured=True,
            views_count=99,
            content='# Steps',
        )
        post.tags.add(tag)

        self.client.force_login(self.user)
        resp = self.client.post(
            '/admin/blog/post/',
            {
                'action': 'duplicate_as_draft',
                '_selected_action': [str(post.pk)],
            },
        )
        self.assertEqual(resp.status_code, 302)
        clone = Post.objects.get(slug='original-note-copy')
        self.assertEqual(clone.status, PostStatus.DRAFT)
        self.assertFalse(clone.is_featured)
        self.assertEqual(clone.views_count, 0)
        self.assertEqual(list(clone.tags.all()), [tag])

    def test_pretty_json_widget_keeps_chinese_readable(self):
        widget = PrettyJSONWidget()
        rendered = widget.format_value({'title': '中文测试', 'items': ['剪辑', '笔记']})
        self.assertIn('中文测试', rendered)
        self.assertNotIn('\\u4e2d', rendered)

    def test_media_image_admin_form_rejects_svg(self):
        svg = SimpleUploadedFile(
            'evil.svg',
            b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            content_type='image/svg+xml',
        )
        form = MediaImageAdminForm(data={}, files={'image': svg})
        self.assertFalse(form.is_valid())
        self.assertIn('image', form.errors)
