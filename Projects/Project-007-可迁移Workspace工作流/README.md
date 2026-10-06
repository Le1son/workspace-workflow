# Project-007-可迁移Workspace工作流

状态：通用工作流维护项目。已阅读并遵守全局工作台、全局复利与踩坑日志及新项目创建 SOP。

目标：让新电脑、新工作、新Codex会话按同一套方法启动和交接；不依赖旧路径和旧账号。支持Windows/macOS/Linux流程与Python标准库工具，实际系统验证见[验证说明](docs/验证说明.md)。

入口：[工具使用](docs/工具使用.md)、[开荒](docs/新机开荒.md)、[日常流程](docs/日常工作流.md)、[恢复旧工作](docs/恢复旧工作.md)。

docs保存方法；src/workspace.py保存唯一工具入口；assets保存模板、编号登记和发行清单；outputs/work默认本地忽略。workspace.local.json是本地项目映射，不上传。

通用工作流由主仓库版本维护；业务项目用自己的仓库。更新完成后运行check和测试，再按范围提交；打包使用pack，发行清单之外的文件不会进入ZIP。
