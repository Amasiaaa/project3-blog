from django.contrib import admin

from .models import BlogPost


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ['title', 'owner', 'date_added']
    list_filter = ['owner', 'date_added']
    search_fields = ['title', 'text']
    readonly_fields = ['date_added']
    fields = ['title', 'text', 'owner', 'date_added']
    date_hierarchy = 'date_added'
    list_select_related = ['owner']


admin.site.site_header = 'Python 学习博客管理'
admin.site.site_title = 'Project 3 管理后台'
admin.site.index_title = '文章与用户管理'
