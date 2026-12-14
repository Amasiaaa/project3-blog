from django.conf import settings
from django.db import models


class BlogPost(models.Model):
    """保存文章内容、创建时间以及文章所属的用户。"""

    title = models.CharField('标题', max_length=200)
    text = models.TextField('正文')
    date_added = models.DateTimeField('创建时间', auto_now_add=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name='作者',
        on_delete=models.CASCADE,
        related_name='blog_posts',
    )

    class Meta:
        ordering = ['-date_added', '-pk']
        verbose_name = '文章'
        verbose_name_plural = '文章'

    def __str__(self):
        return self.title
