# Eclipse / 日蚀

[先看看实际效果：52HzEc1p](https://52hzec1p.cn/)

Eclipse 是我基于 Vue 3、Vite 和 Django 开发的个人博客模板。首页以 WebGL 魔眼睁眼动画开场，整体偏暗黑风格，动效比较多。内容分为三个栏目，可以按自己的需要重新命名和安排，文章、页面文案和联系方式都能在 Django 后台直接编辑。

**[下载服务器部署包（v0.1.0）](https://github.com/52HzEc1p/Eclipse-Blog/releases/download/v0.1.0/Eclipse-Blog-a868489-deploy.zip)** · [查看版本说明](https://github.com/52HzEc1p/Eclipse-Blog/releases/tag/v0.1.0) · [源码部署说明](DEPLOY.md)

![Eclipse 首页示例](docs/screenshots/home.png)

[Articles](docs/screenshots/ctf.png) · [文章详情](docs/screenshots/ctf-demo-notes-01.png) · [Projects](docs/screenshots/editing.png) · [Gallery](docs/screenshots/games.png) · [About](docs/screenshots/about.png)

> 我拥有版权的原创部分采用 [Unlicense](LICENSE)，允许自由使用、修改、分发和商用，不要求署名，修改后也不必继续开源。第三方组件有各自的许可，不能一并按 Unlicense 处理。动效组件的来源和分发条件还在核对，具体见 [许可范围](LICENSE_SCOPE.md) 和 [第三方说明](THIRD_PARTY_NOTICES.md)。

## 界面与功能

- 首页：红蓝紫双色 WebGL 魔眼开场（雷劈裂隙后上下眼睑撑开，眼球在眼眶内自主扫视，鼠标可控制猩红竖瞳，切往 About 时无闪电闭眼，右下角可重播），搭配聚焦标题、发光卡片和流体导航。
- Articles：暗色索引列表，支持分类、分页、关键词搜索和 Markdown；文章页带代码高亮与长代码折叠、图片点击放大、滚动高亮目录、阅读进度条、返回顶部和上下篇切换。
- Projects：暗色放映台配合右侧片单缩略图切换，适合展示视频与作品封面。
- Gallery：带动态视频背景的主展示区和合集列表，支持在多条影像间切换。
- About：左侧介绍配右侧蚀日印记身份卡，简介、栏目卡片和联系方式都在后台维护；联系方式留空链接时，前台会自动切换为点击复制。
- 管理后台：暗红主题，适配 Django 原生浅色与深色切换；首页自带文章数、栏目分布、待审评论提醒、图床数、热门阅读排行和一键清空缓存；文章列表带封面预览和复制草稿副本，图床支持缩略图放大与一键复制 URL / Markdown，JSON 字段保留中文缩进；正文使用 Vditor 编辑器，带实时字数统计、即时渲染、源码模式、全屏和本机草稿恢复。
- 后端与运维：SQLite 自动开启 WAL 并发模式，内置复合索引、服务端短缓存与自动失效、图片真实格式校验（禁用 SVG），以及 `/sitemap.xml`、`/rss.xml` 和 `/api/health/` 接口。

模板里放的是虚构的示例文章、程序生成的几何配图和演示素材。About 和 Gallery 保留了从原站选入的两段背景视频，个人博客的数据库、账号、私人文章和原始文章截图没有放进来。

## 下载与服务器部署

想直接部署并体验新版内容，建议克隆仓库或下载最新源码按 [DEPLOY.md](DEPLOY.md) 构建；`v0.1.0` 部署包是早期打包版本，暂未包含后续更新。

| 下载方式 | 适合用途 | 包含内容 |
|---|---|---|
| 克隆仓库或下载源码（Source code） | 获取最新界面与后台功能，或继续修改样式和动效 | 完整前后端源码，需要安装前端依赖并构建 |
| [服务器部署包（v0.1.0）](https://github.com/52HzEc1p/Eclipse-Blog/releases/download/v0.1.0/Eclipse-Blog-a868489-deploy.zip) | 快速试用早期版本，省去首次前端构建 | Django 后端、已生成的 `frontend/dist`、示例素材和部署说明 |

如果使用 `v0.1.0` 部署包，首次部署不用在服务器上安装 Node.js，后端仍需 Python 3.12+、Nginx 和 HTTPS，大致步骤如下：

1. 下载 `Eclipse-Blog-a868489-deploy.zip`，把包内 `Eclipse-Blog` 文件夹里的内容放到服务器的项目目录。
2. 按包内 `README.md` 安装 Python 依赖，在 `backend/.env` 里填写密钥、域名和可信的 HTTPS 来源地址。
3. 运行数据库迁移并收集静态文件，用 `createsuperuser` 创建管理员账号。想先看示例文章，可以运行 `seed_demo`。
4. 配置 Gunicorn 让后端常驻运行，再按 `nginx.conf.example` 配置 Nginx 和 HTTPS，网站根目录指向 `frontend/dist`。
5. 打开 `https://你的域名/admin/`，登录后修改内容并保存，刷新前台即可生效。

日常更新都能直接在后台完成：写文章、改摘要和封面、填视频链接、调发布状态、管分类和标签，也能修改 About 介绍、联系方式以及各栏目的标题、描述和筛选项。首页栏目卡片会自动读取后台填写的栏目标题和描述，保存后刷新页面就能看到，不用重新构建前端。

全站名称、站徽、首页主标题和标语、备案号、导航名称、社交链接和背景视频配置需要在前端修改；调整布局、样式和动效也一样，改完后重新构建并替换 `frontend/dist`。后台 About 页里的“站点名”只影响 About 页面。

如果服务器上已经有旧版博客，更新前先备份 `backend/.env`、`backend/db.sqlite3` 和 `backend/media/`，替换代码时保留这些文件，更新后再运行一次 `migrate` 和 `collectstatic --noinput`。

## 源码版：本地运行

本地运行需要 Python 3.12+ 和 Node.js 22.12+。先在项目根目录启动后端：

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
.\.venv\Scripts\python.exe backend/manage.py migrate
.\.venv\Scripts\python.exe backend/manage.py seed_demo
.\.venv\Scripts\python.exe backend/manage.py createsuperuser
.\.venv\Scripts\python.exe backend/manage.py runserver 127.0.0.1:8000
```

后端启动后，另开一个终端启动前端：

```powershell
cd frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

### macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
.venv/bin/python backend/manage.py migrate
.venv/bin/python backend/manage.py seed_demo
.venv/bin/python backend/manage.py createsuperuser
.venv/bin/python backend/manage.py runserver 127.0.0.1:8000
```

后端启动后，另开一个终端进入 `frontend`，依次执行 `npm ci`、`cp .env.example .env` 和 `npm run dev`。

- 前台：<http://127.0.0.1:5173>
- 后台：<http://127.0.0.1:8000/admin/>
- 项目没有预设管理员或默认密码，用 `createsuperuser` 创建自己的账号后再登录。
- `seed_demo` 可以重复执行，不会覆盖已有文章；示例文章可在后台直接删除。
- 开发环境未设置密钥时会临时生成随机密钥，重启后需要重新登录；想保持登录状态，可以在本地 `backend/.env` 中填入固定密钥。

## 从哪里替换为自己的博客（建议直接用 Agent 辅助修改）

| 要改的内容 | 位置 |
|---|---|
| 站点名、首页标题、标语、备案号、导航社交链接 | `frontend/.env`，参照 `.env.example` |
| 站徽与网站图标 | `frontend/public/favicon.svg`、`frontend/src/components/common/BrandLogo.vue` |
| 站点分享标题和描述 | `frontend/index.html` |
| 文章、分类、标签、About、分区文案 | Django 管理后台 |
| 导航栏目名称 | `frontend/src/components/common/NavBar.vue`；首页卡片与页面标题见对应页面及 `router/index.js` |
| 默认示例文章 | `backend/demo/posts.json` |
| 主题颜色、字体和基础样式 | `frontend/src/styles/main.scss` |
| 各页布局、动效参数 | `frontend/src/views/` 和 `frontend/src/components/effects/` |
| About / Gallery 背景 | `frontend/public/wallpaper/aboutme.mp4` / `elden-ring-wallpaper.mp4`；也可通过 `VITE_ABOUT_VIDEO` / `VITE_GAMES_VIDEO` 替换 |
| 示例作品视频 | `frontend/public/demo/ambient.mp4` |
| 服务端密钥、域名、Sitemap/RSS 站点地址 | `backend/.env` |

`VITE_*` 变量会随网页发送到浏览器，不要往里面写密码或服务端密钥。改完前端环境变量后，开发时重启 Vite，线上重新构建。

字体默认从 Google Fonts 加载，加载失败时会回退到本地字体。需要离线使用时，可删掉 `frontend/index.html` 中的远程字体链接，或把字体托管在自己的服务器上。

## 检查和构建

```bash
python tools/check_release.py
python backend/manage.py check
python backend/manage.py test blog accounts
node --test backend/blog/browser_tests/markdown_preservation.test.cjs
cd frontend
npm run check:nav
npm run build
```

上面的 Python 命令请用前面创建的虚拟环境执行。服务器部署步骤见 [DEPLOY.md](DEPLOY.md)，发布前整理文件见 [PUBLISHING.md](PUBLISHING.md)。

后台编辑器资源已经打包在源码里，不依赖外部 CDN。没有改动正文时，保存会原样保留原有 Markdown；本机草稿按用户和文章分别保存七天，恢复后仍需手动点保存。浏览器回归测试见 [编辑器测试说明](backend/blog/browser_tests/README.md)。

## 目录

```text
backend/            Django API、后台、数据库迁移和示例内容
frontend/           Vue 页面、样式、动效与示例素材
docs/screenshots/   README 展示截图
tools/              示例素材生成、发布检查与打包工具
licenses/           第三方许可证原文
```

SQLite 数据库、上传文件、真实 `.env`、依赖目录和构建产物都已在 `.gitignore` 中排除，不会进入源码仓库。

三个栏目默认叫 Articles（文章）、Projects（作品）和 Gallery（影像），可以按自己的内容安排使用。About 里的姓名、身份、介绍和联系地址均为示例，上线前记得替换。

内部标识和路径保留了 `ctf`、`editing`、`games`，但栏目内容不必受这些名字限制。新安装时的页面初始文案在 `backend/blog/migrations/`，API 备用文案在 `backend/blog/models.py`，前端各页面也有备用文案；已经运行的站点直接在后台改即可。
