# 可迁移 Workspace

一套从现有工作台提炼的个人工作流：新机开荒 → 读取规则 → 创建或接手项目 → 小步执行 → 分层验收 → 写交接 → 累积经验。适用于 Windows、macOS、Linux；脚本使用 Python 3.11+ 标准库。实际验证平台见[验证说明](Projects/Project-007-可迁移Workspace工作流/docs/验证说明.md)。

这就是新机上的 Workspace 根目录，可以克隆到任意可写位置，不依赖旧用户名、桌面目录、Google/Codex账号或旧聊天。

## 提交前检查 Git 仓库

只改了一张图片的名字，也可能让几个月前写的 README 失效。[Git 迁移检查工具](Projects/Project-007-可迁移Workspace工作流/docs/Git迁移检查.md) 会在两个完整的 Git 快照中查找文件名冲突和失效链接。用 `--baseline HEAD` 可只看这次暂存引入的问题。

```shell
python Projects/Project-007-可迁移Workspace工作流/src/git_check.py all --staged --baseline HEAD
```

已有提交的仓库可直接使用上面的命令。首次提交去掉 `--baseline HEAD`。可单独复制 [git_check.py](Projects/Project-007-可迁移Workspace工作流/src/git_check.py) 和 [MIT 许可](Projects/Project-007-可迁移Workspace工作流/docs/LICENSE.git-check.txt) 使用，依赖 Python 3.11+ 与 Git。许可只覆盖该脚本、配套测试和使用说明。

## 新机开始

1. 登录你有仓库权限的 GitHub 账号，安装 Git、Python 3.11+、终端与编辑器。
2. 在选好的父目录执行：

```shell
git clone https://github.com/Le1son/workspace-workflow.git Workspace
cd Workspace
python Projects/Project-007-可迁移Workspace工作流/src/workspace.py init
python Projects/Project-007-可迁移Workspace工作流/src/workspace.py check
```

Windows 的 python 若只是商店别名，换成安装好的解释器；macOS/Linux 通常使用 python3。克隆私有仓库需要 GitHub 权限，换 Codex 账号不会自动迁移 GitHub 权限。没有 Git 时也可从登录后的仓库下载 ZIP，解压后在同一目录执行脚本。

3. 在 Codex 中打开这个 Workspace，发送[新会话开场消息](Projects/Project-007-可迁移Workspace工作流/assets/新会话开场消息.txt)。根目录 AGENTS 只保存简短入口，按任务读取文档。
4. 新项目按[启动 SOP](02-新项目创建SOP.md)创建；旧项目按[恢复与接手](Projects/Project-007-可迁移Workspace工作流/docs/恢复旧工作.md)填写本地映射并核对 Git/HANDOFF。
5. 按[新机开荒](Projects/Project-007-可迁移Workspace工作流/docs/新机开荒.md)和[前端配置实操](Projects/Project-007-可迁移Workspace工作流/docs/前端配置实操.md)启动一个优先项目。

## 每次工作

[全局入口](00-全局工作台.md) · [踩坑日志](01-全局复利与踩坑日志.md) · [代码习惯](03-代码习惯.md) · [前端规范](04-前端开发规范.md)

[日常工作流](Projects/Project-007-可迁移Workspace工作流/docs/日常工作流.md) · [协作偏好](Projects/Project-007-可迁移Workspace工作流/docs/协作偏好.md) · [版本与备份](Projects/Project-007-可迁移Workspace工作流/docs/版本与备份.md) · [命令说明](Projects/Project-007-可迁移Workspace工作流/docs/工具使用.md)

## 目录

- 根目录：五份全局规范、README、AGENTS 和 Git 元数据配置。
- Projects/Project-007-可迁移Workspace工作流：工作台维护、模板、指南与可迁移工具。
- 新业务项目：按 Project-NNN 创建，默认留在本机，不自动上传；业务代码使用各自仓库。
- workspace.local.json、生成报告、工作目录和私有资料默认不进入版本库。

本库保存做事方法与已授权提炼知识，包含独立005/006交接项目。原始会话、原始附件、业务源码、登录凭据不在本版上传范围；恢复原工作仍需独立源码备份和账号权限，见[迁移范围](Projects/Project-007-可迁移Workspace工作流/docs/迁移范围.md)。

## 交接项目导航（2026-10-07）

| 目标 | 入口 | 范围 |
| --- | --- | --- |
| 换号后理解旧工作 | [Project-005](Projects/Project-005-Codex账号迁移交接/README.md) | 用户约定、业务接手卡、主题与按需私人决策方法 |
| 换机且无原资料 | [Project-006](Projects/Project-006-Codex新机独立接手/README.md) | 独立恢复、软件/前端步骤、新机工具 |
| 长期维护工作台 | [Project-007](Projects/Project-007-可迁移Workspace工作流/README.md) | 规范、模板、路径配置、编号、校验/打包 |

三项目身份保持独立。005/006是已明确授权迁移的提炼版，原机档案、原ZIP、媒体和业务源码不在本库。换工作时按新任务读取需要的知识卡，不自动加载旧公司业务或私人背景。已有任务续接原编号；新编号取目录与登记最大值加1，不复用历史编号。
