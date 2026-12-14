# Git 迁移检查

换到另一台电脑前，可以先检查别人克隆后真正会拿到的文件。只需要 Python 3.11+ 和 Git。将 [git_check.py](../src/git_check.py) 单独复制到常用工具目录即可检查其他仓库。无需安装依赖或登录 GitHub。

## 三种用法

在 Workspace 根目录运行。macOS 和 Linux 上可将 `python` 换为 `python3`。

```shell
# 核对已提交的路径，适合在 Linux 上提前发现 Windows 文件名问题
python Projects/Project-007-可迁移Workspace工作流/src/git_check.py paths

# 提交前检查整个暂存快照，包括已跟踪但本次未改动的文档
python Projects/Project-007-可迁移Workspace工作流/src/git_check.py links --staged

# 检查另一个本地仓库的指定提交，同时输出两项检查的机器可读结果
python Projects/Project-007-可迁移Workspace工作流/src/git_check.py all --repo "../demo" --ref HEAD --json
```

不带参数时检查当前仓库的 HEAD。可以传入本地分支、标签或提交号。首次提交前用 `--staged`，它和 `--ref` 互斥。工具只读取 Git 快照，不切换分支，不暂存或改写文件。

## 为什么我能看到图片，别人却看不到

假设 README 第 8 行引用 `assets/demo.png`，你本地有这张图，但只暂存了 README。运行 `links --staged` 会得到类似结果。

```text
README.md:8  目标未收录  'assets/demo.png'
快照共 2 个文件，发现 1 个问题。
```

先用 `git status --short` 和 `git check-ignore -v assets/demo.png` 确认原因。若图片适合公开，单独暂存图片，再运行相同检查。若图片需要保密，改用脱敏示例或删除引用。

| 问题代码 | 如何处理 |
| --- | --- |
| `collision` | 两个路径在忽略大小写或 Unicode 规范化后相同。统一父目录拼写或将文件改成不同名称。 |
| `reserved`、`invalid-name` | 改掉 Windows 保留名、非法字符、尾部空格或句点。 |
| `long-name` | 缩短单段名称。检查采用 255 个 UTF-8 字节或 255 个 UTF-16 代码单元的保守阈值。 |
| `case` | 使用报告中 `expected` 给出的仓库根相对路径核对大小写，按文档位置调整相对路径。 |
| `missing`、`outside` | 核对目标是否已加入快照，是否意外指向了仓库之外。 |

## 检查范围

- 路径逐级比较，能发现 `Docs/a.md` 和 `docs/b.md` 这类目录差异。大小写折叠属于迁移风险提示，不能模拟所有文件系统。工具不计算目标机器上的完整绝对路径长度。
- 读取 UTF-8 的普通 `.md` 和 `.markdown` 文件，检查常见单行内联链接、图片和引用定义。支持以仓库根为起点的斜线、中文、百分号编码和目录。忽略网络地址、查询参数、章节锚点、常见围栏代码和行内代码。
- 不跟随符号链接，不展开子模块。仅检查目标路径是否存在。复杂嵌套、多行语法、HTML、缩进代码块和转义字符可能误报或漏报。请在对象完整的本地仓库运行。
- 退出码 `0` 表示未发现问题，`1` 表示有检查结果需要处理，`2` 表示检查未能完成。JSON 的 `files` 是快照条目总数，`issues` 为问题列表。错误写到标准错误。分享报告前请核对其中的路径。

## 复现与反馈

```shell
python Projects/Project-007-可迁移Workspace工作流/src/test_git_check.py -v
```

测试用本地临时仓库构造漏提交、版本差异和符号链接，无需真实业务文件。反馈问题时请提供操作系统、Python 和 Git 版本、运行命令、最小目录结构、预期结果及脱敏后的实际输出。
