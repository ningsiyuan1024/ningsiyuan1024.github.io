# Sylan 的个人博客

网站：https://ningsiyuan1024.github.io/

文章以已公开发表的作者版本为准。原文、强调和图片保留；平台脚本和追踪代码不进入博客。每篇包含原平台链接。正文在 `content/<slug>/body.html`，标题、发布日期和来源在同目录 `article.json`。

## 收录与发布

> 假如这篇文章没有阅读量、没有点赞、没有任何商业收益，我是否仍然愿意把它发给我最欣赏的工程师，和他讨论其中的问题？

只有答案是“愿意”时，才把文章收进个人博客。

只有 `site.json` 的 `articles` 中列出的文章和 `projects.py` 的项目进入网站。导入只保存源稿。新增深度文章时，用目录名作键，填写主题 `topic`、经正文核对的摘要 `summary` 和相关项目 slug `project`。优先收录有源码、实验记录、可检验的案例或明确技术分析的原创内容。不要同步运营文案、引流尾注和平台统计。未入选的文件仍在公开仓库中。

移除文章前检查项目的延伸阅读链接。构建会清空旧的 dist，未入选页面不再生成。RSS 只收录文章，站点地图与文本目录同时收录项目。发布后检查 Pages 工作流。

## 本地运行

需要 Python 3.11 或更新版本，无第三方依赖。

```sh
python build.py
python verify.py
python -m http.server 8769 --directory dist
```

## 同步已发表文章

从当前公开页面取得完整正文并核对作者和发表状态。准备一个 JSON，字段为 `slug`、`title`、`published_at`、`source_url`、`platform`、`html`、`status: "published_verified"`，可选 `cover_url`。只导入公开版本，不以本地草稿替代。撤回文章不得重新导入。

```sh
python import_article.py /absolute/path/to/verified-snapshot.json
python build.py
python verify.py
```

检查本地阅读效果后提交并推送到 `main`，GitHub Actions 会构建、校验并部署。完成后核对对应运行和公开页面。相同文章沿用 slug，可更新原页面；不要因改标题而重复建文。源稿撤回或删除需先确认处理博客副本的范围。

这里的自动化仅负责仓库更新后的构建与部署。文章采集由发布工作流执行，没有后台抓取平台草稿或自行生成文章的任务。

## 博客首发

作者明确授权在本站首发时，可将已核对的原文写入同样的内容目录，使用 `status: "blog_original"` 和本站文章的正式 URL 作为 `source_url`。保留原文，并登记 `text_preserved` 和正文 SHA-256；不要写入私有草稿链接，也不要走外部平台导入流程。构建和部署步骤与上文相同。
