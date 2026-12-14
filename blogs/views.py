from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import BlogPostForm
from .models import BlogPost


def home(request):
    """公开展示个人介绍和全部文章，排序沿用模型的默认设置。"""
    posts = BlogPost.objects.select_related('owner').all()
    return render(request, 'blogs/home.html', {'posts': posts, 'is_home': True})


def post_detail(request, pk):
    """游客也可以阅读文章；不存在的文章返回 404。"""
    post = get_object_or_404(BlogPost.objects.select_related('owner'), pk=pk)
    return render(request, 'blogs/post_detail.html', {
        'post': post, 'is_articles': True,
    })


@login_required
@require_http_methods(['GET', 'POST'])
def new_post(request):
    """新增文章：每次成功提交新增一条记录，作者取自当前登录用户。"""
    form = BlogPostForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.owner = request.user
        post.save()
        messages.success(request, '文章已发布。')
        return redirect('blogs:post_detail', pk=post.pk)
    return render(request, 'blogs/post_form.html', {
        'form': form, 'is_edit': False, 'is_articles': True,
    })


@login_required
@require_http_methods(['GET', 'POST'])
def edit_post(request, pk):
    """先校验作者，再构建表单；编辑绑定原对象，保持主键和作者不变。"""
    post = get_object_or_404(BlogPost.objects.select_related('owner'), pk=pk)
    if post.owner_id != request.user.pk:
        return render(request, 'blogs/permission_denied.html', {
            'post': post, 'is_articles': True,
        }, status=403)

    form = BlogPostForm(
        request.POST if request.method == 'POST' else None, instance=post,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, '修改已保存。')
        return redirect('blogs:post_detail', pk=post.pk)
    return render(request, 'blogs/post_form.html', {
        'form': form, 'post': post, 'is_edit': True, 'is_articles': True,
    })
