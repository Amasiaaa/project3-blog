from datetime import timedelta

from django.contrib.admin.models import ADDITION, LogEntry
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from .models import BlogPost


class BlogAdminTests(TestCase):
    """验证第一阶段的后台新增、编辑和登录限制。"""

    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            username='test_admin', password='Test-only-password-2026!'
        )

    def test_anonymous_visitor_cannot_open_admin_add_form(self):
        add_url = reverse('admin:blogs_blogpost_add')
        response = self.client.get(add_url)
        self.assertRedirects(response, f"{reverse('admin:login')}?next={add_url}")

    def test_admin_can_save_post_with_owner_and_creation_time(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('admin:blogs_blogpost_add'),
            {'title': '第一篇学习记录', 'text': '记录数据库与模型的关系。',
             'owner': self.admin.pk, '_save': '保存'},
        )
        self.assertRedirects(response, reverse('admin:blogs_blogpost_changelist'))
        post = BlogPost.objects.get()
        self.assertEqual(post.title, '第一篇学习记录')
        self.assertEqual(post.owner, self.admin)
        self.assertIsNotNone(post.date_added)
        self.assertTrue(LogEntry.objects.filter(
            object_id=str(post.pk), action_flag=ADDITION,
        ).exists())

    def test_admin_edit_updates_existing_record(self):
        post = BlogPost.objects.create(title='修改前', text='原正文', owner=self.admin)
        original_created_at = post.date_added
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('admin:blogs_blogpost_change', args=[post.pk]),
            {'title': '修改后', 'text': '修改后的正文',
             'owner': self.admin.pk, '_save': '保存'},
        )
        self.assertRedirects(response, reverse('admin:blogs_blogpost_changelist'))
        post.refresh_from_db()
        self.assertEqual(BlogPost.objects.count(), 1)
        self.assertEqual(post.title, '修改后')
        self.assertEqual(post.text, '修改后的正文')
        self.assertEqual(post.owner, self.admin)
        self.assertEqual(post.date_added, original_created_at)


class PublicBlogTests(TestCase):
    """公开页面使用数据库中的文章，且安全显示用户输入的正文。"""

    @classmethod
    def setUpTestData(cls):
        cls.author = get_user_model().objects.create_user(username='writer')
        cls.older = BlogPost.objects.create(
            title='较早的文章', text='第一段正文。\n\n第二段正文。', owner=cls.author,
        )
        cls.newer = BlogPost.objects.create(
            title='较新的文章', text='新的学习记录。', owner=cls.author,
        )
        BlogPost.objects.filter(pk=cls.older.pk).update(
            date_added=timezone.now() - timedelta(days=2),
        )
        cls.older.refresh_from_db()

    def test_guest_home_contains_intro_and_all_posts_newest_first(self):
        response = self.client.get(reverse('blogs:home'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, '王昱智')
        self.assertContains(response, self.older.title)
        self.assertContains(response, self.newer.title)
        self.assertContains(response, '共 2 篇文章')
        self.assertContains(response, date_format(
            timezone.localtime(self.older.date_added), 'Y年n月j日',
        ))
        self.assertEqual(list(response.context['posts']), [self.newer, self.older])
        self.assertContains(response, reverse('blogs:post_detail', args=[self.older.pk]))

    def test_guest_can_read_full_post_and_html_is_escaped(self):
        self.older.text = '第一段正文。\n\n<script>alert("xss")</script>'
        self.older.save()
        response = self.client.get(reverse('blogs:post_detail', args=[self.older.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<p>第一段正文。</p>', html=True)
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>')
        self.assertContains(response, self.author.username)

    def test_unknown_article_returns_404(self):
        response = self.client.get(reverse('blogs:post_detail', args=[999999]))
        self.assertEqual(response.status_code, 404)

    def test_empty_home_has_useful_message(self):
        BlogPost.objects.all().delete()
        response = self.client.get(reverse('blogs:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '第一篇笔记，正在路上。')
        self.assertContains(response, '共 0 篇文章')

    def test_public_pages_reflect_saved_changes(self):
        self.older.title = '后台修改后的文章'
        self.older.text = '修改后保存到数据库的正文。'
        self.older.save()
        self.assertContains(self.client.get(reverse('blogs:home')), self.older.title)
        self.assertContains(
            self.client.get(reverse('blogs:post_detail', args=[self.older.pk])),
            self.older.text,
        )


class AuthenticationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username='member', password='Test-only-password-2026!',
        )

    def test_login_returns_to_original_protected_page(self):
        new_url = reverse('blogs:new_post')
        response = self.client.post(reverse('blogs:login'), {
            'username': 'member', 'password': 'Test-only-password-2026!',
            'next': new_url,
        })
        self.assertRedirects(response, new_url)
        self.assertEqual(int(self.client.session['_auth_user_id']), self.user.pk)

    def test_wrong_password_keeps_user_signed_out(self):
        response = self.client.post(reverse('blogs:login'), {
            'username': 'member', 'password': 'incorrect',
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].non_field_errors())
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_rejects_external_next_url(self):
        response = self.client.post(reverse('blogs:login'), {
            'username': 'member', 'password': 'Test-only-password-2026!',
            'next': 'https://example.org/untrusted',
        })
        self.assertRedirects(response, reverse('blogs:home'))

    def test_logout_requires_post_and_ends_session(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('blogs:logout')).status_code, 405)
        self.assertIn('_auth_user_id', self.client.session)
        response = self.client.post(reverse('blogs:logout'))
        self.assertRedirects(response, reverse('blogs:home'))
        self.assertNotIn('_auth_user_id', self.client.session)


class AuthorPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.author = User.objects.create_user(username='author_a')
        cls.other = User.objects.create_user(username='author_b')
        cls.post = BlogPost.objects.create(
            title='作者 A 的文章', text='只能由作者修改的原正文。', owner=cls.author,
        )

    def test_guest_get_and_post_to_writing_pages_require_login(self):
        for url in [reverse('blogs:new_post'), reverse('blogs:edit_post', args=[self.post.pk])]:
            for method in ['get', 'post']:
                with self.subTest(url=url, method=method):
                    response = getattr(self.client, method)(url)
                    self.assertRedirects(
                        response, f"{reverse('blogs:login')}?next={url}",
                    )
        self.post.refresh_from_db()
        self.assertEqual(BlogPost.objects.count(), 1)
        self.assertEqual(self.post.text, '只能由作者修改的原正文。')

    def test_new_post_uses_signed_in_author_even_with_forged_owner(self):
        self.client.force_login(self.author)
        response = self.client.post(reverse('blogs:new_post'), {
            'title': '普通页面发布', 'text': '成功发布的正文。',
            'owner': self.other.pk,
        })
        created = BlogPost.objects.exclude(pk=self.post.pk).get()
        self.assertRedirects(response, reverse('blogs:post_detail', args=[created.pk]))
        self.assertEqual(created.owner, self.author)
        self.assertEqual(BlogPost.objects.count(), 2)
        self.assertEqual(created.text, '成功发布的正文。')

    def test_invalid_create_does_not_add_record_and_retains_body(self):
        self.client.force_login(self.author)
        response = self.client.post(reverse('blogs:new_post'), {
            'title': '   ', 'text': '需要保留的输入内容。',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('title', response.context['form'].errors)
        self.assertContains(response, '需要保留的输入内容。')
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_author_gets_prefilled_edit_form_and_edit_link(self):
        self.client.force_login(self.author)
        edit_url = reverse('blogs:edit_post', args=[self.post.pk])
        response = self.client.get(edit_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form'].initial['title'], self.post.title)
        self.assertEqual(response.context['form'].initial['text'], self.post.text)
        detail = self.client.get(reverse('blogs:post_detail', args=[self.post.pk]))
        self.assertContains(detail, f'href="{edit_url}"')

    def test_author_edit_keeps_record_owner_and_original_date(self):
        self.client.force_login(self.author)
        original_pk, original_date = self.post.pk, self.post.date_added
        response = self.client.post(reverse('blogs:edit_post', args=[original_pk]), {
            'title': '修改后的标题', 'text': '保存后的新正文。', 'owner': self.other.pk,
        })
        self.assertRedirects(response, reverse('blogs:post_detail', args=[original_pk]))
        self.post.refresh_from_db()
        self.assertEqual(BlogPost.objects.count(), 1)
        self.assertEqual(self.post.pk, original_pk)
        self.assertEqual(self.post.owner, self.author)
        self.assertEqual(self.post.date_added, original_date)
        self.assertEqual(self.post.title, '修改后的标题')
        self.assertEqual(self.post.text, '保存后的新正文。')
        self.assertContains(self.client.get(reverse('blogs:home')), '修改后的标题')

    def test_invalid_edit_does_not_change_saved_content(self):
        self.client.force_login(self.author)
        response = self.client.post(reverse('blogs:edit_post', args=[self.post.pk]), {
            'title': '', 'text': '不应该保存的内容。',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('title', response.context['form'].errors)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '作者 A 的文章')
        self.assertEqual(self.post.text, '只能由作者修改的原正文。')

    def test_other_account_cannot_edit_even_by_direct_post(self):
        self.client.force_login(self.other)
        edit_url = reverse('blogs:edit_post', args=[self.post.pk])
        responses = [
            self.client.get(edit_url),
            self.client.post(edit_url, {'title': '越权修改', 'text': '应被拒绝。'}),
            self.client.post(edit_url, {'title': '', 'text': ''}),
        ]
        for response in responses:
            self.assertEqual(response.status_code, 403)
            self.assertContains(response, '这篇文章只能由作者编辑。', status_code=403)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '作者 A 的文章')
        self.assertEqual(self.post.text, '只能由作者修改的原正文。')
        self.assertEqual(self.post.owner, self.author)
        self.assertEqual(BlogPost.objects.count(), 1)
        detail = self.client.get(reverse('blogs:post_detail', args=[self.post.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertNotContains(detail, f'href="{edit_url}"')

    def test_authenticated_edit_of_unknown_article_returns_404(self):
        self.client.force_login(self.author)
        response = self.client.get(reverse('blogs:edit_post', args=[999999]))
        self.assertEqual(response.status_code, 404)

    def test_writing_and_logout_without_csrf_token_are_rejected(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.author)
        cases = [
            (reverse('blogs:new_post'), {'title': '无令牌', 'text': '不能保存。'}),
            (reverse('blogs:edit_post', args=[self.post.pk]), {'title': '无令牌', 'text': '不能保存。'}),
            (reverse('blogs:logout'), {}),
        ]
        for url, payload in cases:
            with self.subTest(url=url):
                self.assertEqual(client.post(url, payload).status_code, 403)
        self.post.refresh_from_db()
        self.assertEqual(BlogPost.objects.count(), 1)
        self.assertEqual(self.post.title, '作者 A 的文章')
        self.assertIn('_auth_user_id', client.session)
