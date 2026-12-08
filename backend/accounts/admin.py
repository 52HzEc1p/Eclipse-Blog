from django.contrib import admin
from django.db import models
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from blog.admin import PrettyJSONWidget
from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['avatar_thumb', 'nickname', 'slogan']
    list_display_links = ['avatar_thumb', 'nickname']
    readonly_fields = ['avatar_preview']
    fieldsets = (
        ('基础身份', {
            'fields': ('nickname', 'slogan', 'bio'),
        }),
        ('头像', {
            'fields': ('avatar', 'avatar_preview'),
        }),
        ('社交链接', {
            'fields': ('social_links',),
        }),
    )
    formfield_overrides = {
        models.JSONField: {
            'widget': PrettyJSONWidget(attrs={
                'rows': 10,
                'style': 'font-family: Cascadia Code, JetBrains Mono, Consolas, monospace; font-size: 13px; line-height: 1.6;',
            })
        }
    }

    @admin.display(description='头像')
    def avatar_thumb(self, obj):
        if not obj.avatar:
            return mark_safe('<span class="ec-thumb--empty">无</span>')
        return format_html(
            '<img class="ec-thumb" style="width:36px;height:36px;border-radius:999px;" src="{}" data-full-src="{}" alt="{}" />',
            obj.avatar.url,
            obj.avatar.url,
            obj.nickname,
        )

    @admin.display(description='头像预览')
    def avatar_preview(self, obj):
        if not obj.avatar:
            return '上传头像后显示预览'
        return format_html(
            '<img src="{}" style="width:96px;height:96px;border-radius:12px;object-fit:cover;border:1px solid rgba(0,0,0,.12);" />',
            obj.avatar.url,
        )
