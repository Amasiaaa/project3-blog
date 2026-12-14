"""创建两个普通演示账号；重复运行不会重置已有用户的密码。"""

import json
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = '创建 writer_a、writer_b 两个普通演示账号，将随机密码保存到本地忽略文件。'

    def handle(self, *args, **options):
        credential_path = settings.BASE_DIR / '.local-demo-credentials.json'
        credentials = (
            json.loads(credential_path.read_text(encoding='utf-8'))
            if credential_path.exists() else {}
        )
        User = get_user_model()
        with transaction.atomic():
            for username in ['writer_a', 'writer_b']:
                user = User.objects.filter(username=username).first()
                if user is None:
                    password = secrets.token_urlsafe(18)
                    User.objects.create_user(username=username, password=password)
                    credentials[username] = password
                    self.stdout.write(f'已创建普通账号：{username}')
                elif user.is_staff or user.is_superuser:
                    raise CommandError(f'{username} 已存在且不是普通账号，请更换演示账号。')
                else:
                    self.stdout.write(f'保留已有普通账号及密码：{username}')
                    if username not in credentials:
                        self.stdout.write(
                            f'本地没有保存 {username} 的密码，可用 changepassword {username} 设置。'
                        )
            credential_path.write_text(
                json.dumps(credentials, ensure_ascii=False, indent=2), encoding='utf-8',
            )
        self.stdout.write(self.style.SUCCESS(
            '账号准备完成，密码见 .local-demo-credentials.json（不要上传）。'
        ))
