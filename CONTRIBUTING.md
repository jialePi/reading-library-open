# 改进一条学习路径

从[学习首页](README.md)走到一篇讲义、一道练习或一个阅读器操作，说明学习者在哪里卡住、改完后如何独立判断自己做对了。一次只改一个主题。

只用模拟进度和最小示例。请勿上传教材、个人学习记录、下载记录、本机索引、密钥或私有项目数据。提交内容须为原创或已获相应授权，引用第三方内容时请注明来源与许可条件。

## 从分支到合并

1. 无写入权限的贡献者请先 Fork 仓库，同步上游最新的 `main`，在自己的 Fork 中新建短期分支并向上游 `main` 提交 PR。有写入权限的贡献者可直接从最新的 `main` 新建短期分支。使用 `类型/英文短语`，短语用小写字母、数字和连字符。每个 PR 只解决一个问题。
2. 提交与 PR 标题用 `类型(范围): 摘要`，范围可省，破坏性变更在冒号前加 `!`。标题最多 72 个字符。正文说明动机、复现方式、验证结果和未测项。
3. 检查通过后，由维护者选择 **Squash and merge**，确认最终提交标题沿用 PR 标题。用户能感知的改动请同步[更新记录](CHANGELOG.md)。

| 示例 | 回到列表后保留检索词 |
| --- | --- |
| 分支 | `fix/restore-search` |
| 标题 | `fix(reader): restore the last search after opening a note` |

可用类型为 `feat` · `fix` · `docs` · `refactor` · `test` · `perf` · `ci` · `build` · `chore` · `style` · `revert`。

[贡献检查](https://github.com/jialePi/reading-library-open/blob/main/.github/workflows/contributions.yml)校验人工 PR 的标题和本仓库分支名。直接推送到 `main` 只提示格式问题。人工 PR 合并后，首次运行时只清理本仓库符合命名规范、未受保护、提交号未变且没有其他开放 PR 引用的临时分支。

## 验证

目标分支为 `main` 的 PR 自动运行 [CI](.github/workflows/ci.yml) 的仓库基线、Ubuntu 和 Windows 双版本 Python 检查，以及 [Linux 容器全检](.github/workflows/library-full.yml)。推送到 `main` 时，CI 只运行仓库基线和 Ubuntu 检查，容器全检不重复运行。

需要补测时，在 GitHub 的 **Actions** 页选择 **CI** 或 **Reading Library full checks**，点击 **Run workflow** 并选定分支。手动运行 CI 包含 Windows。两条工作流分别触发。

修改课程时请保留书目编号与来源。新增讲义请给出可运行的例子、独立练习、通过标准和单独放置的参考答案，详见[内容约定](AGENTS.md)。

```sh
python3 verify_library.py
python3 reader.py
```

启动阅读器后，用模拟进度验证首页、搜索和书目跳转。练习有变动时请实际运行，分别记录结果和未覆盖的情况。不要运行会覆盖现有笔记的旧建库脚本。

## 发布前检查

运行 `python3 knowledge-base/tools/check_public_tree.py` 检查 Git 已跟踪文件的常见受限扩展名、本机路径、凭据特征和工作流引用。脚本只报告路径和类别，覆盖当前工作树，不能判定版权归属或历史提交是否适合公开。

另用完整克隆运行以下只读检查。第一步将远端分支和标签取回本机，不会改写发布历史。

```bash
git fetch origin --tags
python3 knowledge-base/tools/test_public_history.py
python3 knowledge-base/tools/check_public_history.py
```

扫描范围为本机已有的 `origin` 远端跟踪分支和标签。单分支克隆或自定义抓取规则可能缺少引用，先与远端核对。工具会统计历史版本、合并改动、已删除文件、提交说明及非隐私转发邮箱的提交数量。只输出类别与计数。发现项以非零状态退出，需私下复核，不要把命中的内容贴到公开讨论区。未匹配规则仍应继续以下检查。

- 核查代码、讲义、题库及第三方脚本、样式和字体的授权，补齐许可证与必要的版权声明。
- 检查 Git 历史、分支、快照标签、归档提交和发布附件，排除未授权教材、敏感数据、密钥及不宜公开的旧脚本。
- 核查私有项目引用，确保公开练习可用模拟数据完成。
- 复核沙箱、同步中继和本机助教的访问限制与数据隔离，在干净环境验证安装、练习和外部 Fork PR 检查。

## 发布多端应用

从干净的公开仓库检出版本构建。下列命令写入新目录，目标目录不能已经存在。请勿直接将仓库根目录提供给静态托管服务。

```sh
python3 reader.py --prepare-offline
python3 knowledge-base/tools/build_app.py ../reader-site/reading-library-open
python3 -m http.server 8080 --bind 127.0.0.1 --directory ../reader-site
```

打开 `http://localhost:8080/reading-library-open/`。容器的 reader 测试会在临时目录构建另一份站点，用独立浏览器档案检查子路径、离线、升级和加密迁移。构建目录只包含白名单资源、公开课程包、安装信息和授权声明。

PR 通过并合并后，确认目标 main 提交和检查结果，在仓库 Pages 设置中选择 GitHub Actions。手动运行 **Publish reader**，仅允许从 main 发布。工作流使用干净检出，构建与部署权限分开。记录运行地址和提交号，核对正式站点 `release.json` 的版本前 12 位与离线面板一致，再做桌面、移动视口和断网验收。

回退时从当前主线新建修复分支，恢复最近验证过的源文件，重新走 PR、CI、合并与发布流程。不要移动已有标签。提醒已安装用户保存草稿、检查更新并确认切换，保留原站点数据。

## 发布

从通过检查的 `main` 提交创建 `vX.Y.Z` 标签。修复升补丁号，向后兼容的功能升次版本，破坏性变更升主版本。用 [GitHub Releases](https://github.com/jialePi/reading-library-open/releases) 生成[分类说明](https://github.com/jialePi/reading-library-open/blob/main/.github/release.yml)，补充升级步骤和已知限制。不要移动已经发布的标签。

`snapshot/YYYY-MM-DD` 仅标记历史快照。`archive/` 前缀保留旧的一次性验收提交。
