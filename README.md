# ![LearnAtlas · 知途 · Map your knowledge. Master your craft.](.github/cover.svg)

[![CI](https://github.com/jialePi/reading-library-open/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jialePi/reading-library-open/actions/workflows/ci.yml) [![macOS](https://github.com/jialePi/reading-library-open/actions/workflows/library-macos.yml/badge.svg?branch=main)](https://github.com/jialePi/reading-library-open/actions/workflows/library-macos.yml)

**LearnAtlas（知途）** 是面向中文学习者的计算机科学自学库与零依赖本机交互阅读器，覆盖从零基础 Python 到系统、算法、AI 开发与项目实战的完整路径。讲义、练习与参考解均可直接在 GitHub 阅读，也可在本机离线运行。

**[快速开始](#快速开始)** · **[课程体系](#课程体系)** · **[本机阅读器](#本机阅读器)** · **[仓库结构](#仓库结构)** · **[许可与贡献](#许可与贡献)**

**[逐章研读](knowledge-base/逐章研读.md)** · 按固定版本学习智能体、MCP 和语言模型，逐步推演后独立复算。

## 核心特性

- **结构化课程体系**：8 个学习阶段、30 个核心模块，配套 20 门项目源码课、180 讲工程实战、330 节自学小课与 211 道迁移题。
- **零依赖本机阅读器**：仅需 Python 3.11+，即可在浏览器中使用全文检索、算法/系统分步推演、在线编程练习、自测与错题复习。
- **离线优先与本机隐私**：支持 PWA 离线阅读与本地档案加密备份，学习记录默认仅保存在当前设备。
- **可校验的仓库质量**：内置 `verify_library.py` 自动化校验脚本，覆盖链接、目录结构与课程一致性。

## 快速开始

### 在手机、平板和电脑上学习

**[打开 LearnAtlas · 知途](https://jialepi.github.io/reading-library-open/)**　·　[安装、离线与换设备](阅读器指南.md#安装多端应用)

直接用浏览器打开，无需注册或启动本机服务。首次访问请保持联网，等「离线与安装」显示课程已下载。进度保存在当前浏览器。换设备或从本机版迁移时，请先在原地址下载加密副本，到新设备预览并确认导入。

### 在 GitHub 直接阅读

- 零基础入门：[编程第一步 · 第 1 讲](knowledge-base/知识体系补全/编程第一步/01.md)（[十个入门单元总览](knowledge-base/知识体系补全/启蒙.md)）
- 全局选课与先修关系：[课程地图](knowledge-base/课程地图.md)

<a id="在本机阅读"></a>
### 启动本机阅读器

环境要求：Python 3.11 或更新版本（未安装可参考[第零课](knowledge-base/第零课.md)）。

```sh
git clone https://github.com/jialePi/reading-library-open.git
cd reading-library-open
python reader.py
```

在浏览器打开终端打印的地址（默认 `http://localhost:8765`），按 `Ctrl+C` 停止服务。macOS/Linux 如无 `python` 命令，请改用 `python3 reader.py`。

> 离线安装、Docker 运行、可选的 Linux 隔离沙箱及本机助教配置，详见[阅读器指南](阅读器指南.md)。

## 课程体系

| 方向 | 适用目标 | 入口 |
|---|---|---|
| **编程入门与主线** | 从零写程序，过渡到文件处理、版本管理与基础算法 | [编程第一步](knowledge-base/知识体系补全/编程第一步/01.md) · [G1 读文件](knowledge-base/知识体系补全/G1.md) · [G2 版本管理](knowledge-base/知识体系补全/G2.md) · [G3 最短路线](knowledge-base/知识体系补全/G3.md) |
| **算法与系统基础** | 用分步推演掌握数据结构、调度、网络与数据库 | [M02 算法专题](knowledge-base/知识体系补全/M02.md) · [课程地图](knowledge-base/课程地图.md#八个阶段) · [算法/系统推演](阅读器指南.md#推演一个算法) |
| **项目源码与实战** | 拆解真实工程代码，练习故障定位与回归验收 | [20 门项目源码课](knowledge-base/知识体系补全/项目源码课.md) · [180 讲工程实战](knowledge-base/知识体系补全/工程实战/README.md) · [30 门实例课](knowledge-base/知识体系补全/实例课/README.md) |
| **AI 与研究能力** | 理解模型计算预算、工具协议及证据评估方法 | [AI 开发路线](knowledge-base/AI开发路线.md) · [跨学科研读](knowledge-base/跨学科研读.md) · [研究训练](knowledge-base/知识体系补全/研究训练.md) |
| **综合工程项目** | 独立完成服务、语言、权限与决策类 capstone | [P1–P6 项目指南](练习与项目.md) · [项目交付实战](knowledge-base/项目交付.md) |
| **专项查阅与复测** | 按主题、问题、错例或书目快速定位补读内容 | [全库主题导航](knowledge-base/全库主题导航.md) · [211 道迁移题](knowledge-base/迁移题/README.md) · [研读书目索引](knowledge-base/研读书目索引.md) |

## 本机阅读器

- **交互推演**：算法与系统（调度、TCP、事务）逐步回放与先猜后看。
- **练习闭环**：讲义内写代码、自测、错题复习与进度记录，详见[练习与项目](练习与项目.md)。
- **离线与同步**：默认仅存本机；多设备加密同步默认关闭，启用前请查阅[进度与备份](knowledge-base/知识体系补全/进度同步.md)，勿将个人记录或口令提交到仓库。
- **可选隔离沙箱**：支持 Python 3.12（网络隔离依赖 Linux 网络命名空间；Windows/macOS 原生环境不具备相同隔离能力）。

## 仓库结构

```text
reading-library-open/
├── reader.py            # 本机交互阅读器入口（零第三方依赖）
├── web/                 # 阅读器前端界面、推演模型与 PWA 资源
├── knowledge-base/      # 讲义、课程地图、实例课、工程实战与参考解
├── study.py             # 终端学习与小课工具
├── verify_library.py    # 仓库内容与链接自动化校验脚本
├── 阅读器指南.md         # 离线安装、Docker、沙箱与本机助教说明
└── 练习与项目.md         # 练习路线、自评与综合项目说明
```

## 校验与维护

修改讲义、链接或目录后，在仓库根目录运行：

```sh
python verify_library.py
```

## 许可与贡献

- **代码许可**：原创程序代码采用 [MIT 许可证](LICENSE)。讲义、练习、书目、数据与图像的授权范围另行核对，未明确授权的内容请联系相应权利人。
- **第三方声明**：外部资源与排版组件见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
- **参与贡献**：请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)；安全问题请参考 [SECURITY.md](SECURITY.md)；版本变更见 [CHANGELOG.md](CHANGELOG.md)。

## English Overview

**Map your knowledge. Master your craft.**

LearnAtlas (知途) is a Chinese-language computer science self-study curriculum with a zero-dependency local interactive reader (Python 3.11+). It covers 8 stages, 30 core modules, 20 source-code walkthroughs, and 180 engineering case studies.

- Read directly on GitHub starting from the [first Python lesson](knowledge-base/知识体系补全/编程第一步/01.md) or the [curriculum map](knowledge-base/课程地图.md).
- Run `python reader.py` locally for search, step-by-step traces, coding exercises, and offline reading.
- Run `python verify_library.py` to validate links and repository integrity. No account is required.
