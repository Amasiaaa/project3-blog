# 昱智的学习手记 · Django 个人博客

Python 程序设计课程 Project 3。使用 Django 实现个人首页、公开文章阅读、
普通用户登录与退出、文章发布和作者编辑权限。

项目名称为 `Blog`，应用名称为 `blogs`，数据库采用 SQLite。

## 已实现的功能

- 游客无需登录即可查看个人介绍和全部文章，文章按创建时间倒序排列。
- 点击文章标题或“阅读全文”阅读完整正文，显示作者和创建日期。
- 普通用户登录后可发布文章，作者由服务器自动设为当前用户。
- 作者可编辑自己的文章；编辑更新原记录，保留主键、作者和创建时间。
- 游客发布或编辑时跳转到登录页，登录后返回原页面。
- 非作者直接访问或 POST 提交编辑地址均返回 **403**。
- 发布、编辑和退出表单均使用 CSRF 保护；退出只接受 POST。
- 文章正文按纯文本安全显示，保留段落并转义 HTML。
- 自行制作的蓝白色页面，支持桌面和手机布局。
- Django 中文管理后台，支持用户和文章管理。

普通账号可以编辑自己的文章。管理员拥有 Django 后台的管理权限，
但普通博客的编辑页面始终只允许文章作者操作。

## 环境与依赖

验证环境为 Windows、Python 3.13、Django 5.2.20。
完整依赖版本见 [requirements.txt](requirements.txt)。
SQLite 随 Python 提供，无需另外安装数据库服务。

## 下载后运行

下载并解压仓库，在 **包含 `manage.py` 的目录**中打开 PowerShell。

### 1. 创建环境、安装依赖

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

下面的命令直接使用虚拟环境中的 Python，无需执行激活脚本。

### 2. 初始化数据库与账号

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser --username admin
.\.venv\Scripts\python.exe manage.py create_demo_users
```

`createsuperuser` 会提示输入邮箱和密码，邮箱可留空。
`create_demo_users` 会创建 `writer_a`、`writer_b` 两个普通账号，均不具有后台管理权限。
随机密码写入本机的 `.local-demo-credentials.json`，该文件已被 Git 忽略。
重复运行此命令不会重置已有账号的密码。

忘记密码时，可运行以下命令并输入新密码：

```powershell
.\.venv\Scripts\python.exe manage.py changepassword writer_a
```

如果修改过密码，请使用自己设置的新密码；原账号文件不会自动同步修改。

### 3. 启动服务

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

- 博客首页：<http://127.0.0.1:8000/>
- 普通用户登录：<http://127.0.0.1:8000/accounts/login/>
- 管理后台：<http://127.0.0.1:8000/admin/>

保持运行命令的终端打开，在浏览器中访问以上地址。

### 4. 准备两篇初始文章

仓库不携带本机数据库和账号密码，因此新环境首次打开首页时文章列表为空。

1. 使用刚创建的 `admin` 账号登录 `/admin/`。
2. 进入“博客 → 文章 → 增加文章”。
3. 填写标题和正文，作者选择 `admin`，保存。
4. 再添加第二篇短文章，然后刷新博客首页。

可使用“开始记录 Python 学习”“从数据处理到 Web 开发”作为示例标题，
正文填写自己的学习记录。后台会自动保存创建时间。

## 双账号验收步骤

1. **游客阅读**：未登录打开首页及文章正文，确认标题、日期和内容可见。
2. **发布**：点击“写文章”，登录 `writer_a`，填写标题和正文并发布。
3. **作者编辑**：记录新文章地址和首页文章数量，点击“编辑文章”，修改后保存。
   刷新后仍显示新内容，文章地址和文章数量保持不变。
4. **另一账号被拒绝**：退出，登录 `writer_b`。可以阅读上述文章，但不显示编辑入口。
   直接访问同一文章的 `/posts/<文章ID>/edit/`，应看到 403 拒绝页面。
5. **退出后验证**：再次退出，访问发布或编辑地址，应跳转到登录页。

同一浏览器的多个标签页共用登录状态。测试不同账号时应先退出，
也可使用独立浏览器配置或隐私窗口。

[查看验证说明和实际截图](docs/verification.md)。

## 自动检查

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test blogs
```

共 **21 项测试**，覆盖公开阅读、排序、后台录入、登录和安全跳转、
新建及编辑表单、作者归属、跨账号 GET/POST 拒绝、CSRF 检查等。

## 关键实现

`BlogPost` 包含 `title`、`text`、`date_added` 和关联用户的 `owner` 字段。

- `blogs/forms.py`：`BlogPostForm` 只允许提交 `title`、`text`。
- `blogs/views.py`：新建时从 `request.user` 指定作者；编辑时先检查作者，
  再通过 `instance=post` 更新原记录。
- `blogs/urls.py`：公开阅读、新建、编辑、登录和退出路由。
- `blogs/templates/`、`blogs/static/`：公开页面模板、本地样式和 SVG 插画。
- `blogs/migrations/`：数据库结构迁移，下载后运行 `migrate` 即可创建表。
- `blogs/tests.py`：功能与权限测试。

```text
.
├── Blog/                  # Django 项目配置
├── blogs/                 # 模型、视图、表单、模板、样式、迁移和测试
├── docs/                  # 验证说明及截图
├── .gitignore
├── manage.py
├── README.md
└── requirements.txt
```

## 本地开发配置

本项目按课程本地运行方式配置，启用 `DEBUG`，只接受本机主机名。
默认密钥仅供本地开发；如需部署，应通过 `DJANGO_SECRET_KEY` 设置独立密钥，
关闭调试模式并按 Django 部署文档调整配置。

## 参考与素材

- [Django 5.2 官方文档](https://docs.djangoproject.com/en/5.2/)
- [Django 认证系统](https://docs.djangoproject.com/en/5.2/topics/auth/default/)
- [Django ModelForm](https://docs.djangoproject.com/en/5.2/topics/forms/modelforms/)

页面 CSS、笔记本 SVG 插画和图标为本项目制作；后台界面使用 Django 自带管理站点。
