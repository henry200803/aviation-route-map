# 发布到 GitHub Pages · Publish on GitHub Pages

[中文首页](../README.md) · [English guide](#english) · [发布工作流](../.github/workflows/pages.yml) · [数据许可](../DATA_LICENSES.md)

## 仓库准备

项目使用一个默认分支和 GitHub Actions 的 Pages 部署功能。源数据、代码和双语说明保存在同一份 Git 历史中。每次发布只从当前默认分支构建 `dist/`。无需 `gh-pages` 分支、数据库服务、计费 API 凭据、外部字体或地图令牌。

维护者持有 Aviation Edge 有效订阅，依据其[服务条款](https://aviation-edge.com/api-terms-of-service/)在应用中展示数据。完整源仓库包含原始响应。Pages 产物不含这些原始响应或密钥，但浏览器使用的压缩时刻表与航迹仍可下载。底层数据再分发及实质等同访问受单独限制，发布前按实际授权检查两者的受众。GitHub 默认情况下会让 Pages 网站公开可见，即使源仓库是私有的。[可用方案及网站可见性](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

首次将默认分支推送至已选定且权限合适的 GitHub 仓库后，按以下步骤发布。

1. 在 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。保留现有工作流即可。
2. 在 **Actions → Publish AirAtlas to GitHub Pages → Run workflow** 选择默认分支并运行。普通提交仅触发测试。只有手动运行该工作流才会部署。
3. 等待 `build` 完成离线归档校验、编译、单测与网页检查。`deploy` 只接收上一步上传的 `dist/`。打开部署记录中的 `github-pages` 链接。
4. 验证首页和 `#airport%3APVG%3Eairport%3ALAX`，刷新后应保留选中的航线。每次更新数据后可重复第 2 步。回退时在默认分支还原目标提交并重新发布。

默认项目网址形如 `https://<owner>.github.io/<repository>/`。仓库名称若为 `<owner>.github.io`，则站点位于根目录。Vite 使用相对资源路径，路由状态存在 URL 片段中。两种地址都无需服务器改写。自定义域名与项目名不会写死在资源中。

## 本地模拟

先在仓库根目录运行以下命令。安装依赖后，网站构建和测试只用本地快照。浏览器测试使用 Chrome。

```sh
npm ci
npm run build:pages
npm test
npm run test:pages
npm run preview:pages
```

打开 [子路径预览](http://127.0.0.1:4175/aviation-route-map/)。`test:pages` 使用临时端口，从空白页开始拦截第三方 HTTPS 请求，然后打开部署在子目录的网页。服务器对根目录错链和不存在的文件返回 404。测试包含站内搜索、二维与三维地图、卫星层、同号经停、航迹、每日时刻表、机场设施、语言切换、刷新和不同屏幕宽度。

`npm run build:pages` 校验文件路径、HTML/CSS 资源、必需数据包、图标和站点体积，拒绝密钥配置、原始 API 响应、符号链接和源映射。`npm run data:archive` 核对版本化数据，`npm run check:git` 扫描暂存区及压缩流。静态站点大小应低于 [Pages 使用上限](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)。如需离线复制，团队内可直接通过本地 HTTP 服务使用 `dist/`。

## English

Use [the GitHub Actions publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) under **Settings → Pages**. Once the default branch is on GitHub, select **Actions → Publish AirAtlas to GitHub Pages → Run workflow** on that branch. The deployment job receives only `dist/`. Its environment URL is the live site. Normal pushes validate the repository without deploying. No separate branch or provider key is required.

Use the commands above to reproduce project-site hosting locally. The website works under both an owner domain and a repository path. Hash links survive reloads without rewrites. The browser checks exercise the production bundle over ordinary HTTP and report failed requests.

Check the intended audience of both the source repository and the website. A private source repository can still have a public Pages site. The site includes client-readable schedule and track packs. It does not contain raw API response files. See [data rights](../DATA_LICENSES.md) for the maintainer’s display license and the limits on redistribution.
