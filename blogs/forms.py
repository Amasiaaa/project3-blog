from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import BlogPost


class BlogAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label='用户名',
        widget=forms.TextInput(attrs={
            'autocomplete': 'username', 'autofocus': True,
            'placeholder': '输入你的用户名', 'spellcheck': 'false',
        }),
    )
    password = forms.CharField(
        label='密码', strip=False,
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'current-password', 'placeholder': '输入你的密码',
        }),
    )


class BlogPostForm(forms.ModelForm):
    """普通发文和编辑表单只接收标题、正文，作者不由浏览器指定。"""

    class Meta:
        model = BlogPost
        fields = ['title', 'text']
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': '给这次记录起个标题', 'autofocus': True,
            }),
            'text': forms.Textarea(attrs={
                'rows': 12, 'placeholder': '写下你学到的、尝试过的，或还没解决的问题……',
            }),
        }
        help_texts = {
            'title': '最多 200 个字符。',
            'text': '用空行分段。文章发布后，所有访客都可以阅读。',
        }
