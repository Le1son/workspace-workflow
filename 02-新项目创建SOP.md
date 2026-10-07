# 新项目创建 SOP

## 创建前

完整阅读[全局入口](00-全局工作台.md)、[复利日志](01-全局复利与踩坑日志.md)和本文件，并回复“已阅读并遵守全局工作台、全局复利与踩坑日志及新项目创建 SOP。” 代码任务阅读[代码习惯](03-代码习惯.md)，前端任务再读[前端规范](04-前端开发规范.md)。确认目标、范围、授权与完成标准后才创建或检索新项目。

## 创建

在 Workspace 根目录运行（命令只作用于当前工作台）：

    python Projects/Project-007-可迁移Workspace工作流/src/workspace.py new 项目名称 --goal "一句话目标" --rules-read

--rules-read表示执行者已经完成上述阅读/确认，不表示工具能验证人的阅读。工具取现有目录和编号登记中的最大值加1，保留001—007历史编号，首个新项目为008；创建 README、AGENTS、HANDOFF与五个标准子目录，不覆盖同名目录。

项目全部内容在新建目录内。外部已有业务仓库先登记真实路径与Git根，默认继续原位工作；需要搬迁时明确授权并保存Git/差异，不因换机器或换账号重新编号。

## README / HANDOFF

用[README模板](Projects/Project-007-可迁移Workspace工作流/assets/templates/README.md)记录目标、范围、状态、入口和结果；用[HANDOFF模板](Projects/Project-007-可迁移Workspace工作流/assets/templates/HANDOFF.md)记录实际路径/Git、已有差异、最新规则、验证层级、阻塞与下一步。

涉及前端/Figma，在批量编码前完成[设计基线](Projects/Project-007-可迁移Workspace工作流/assets/templates/设计基线.md)和[验收矩阵](Projects/Project-007-可迁移Workspace工作流/assets/templates/验收矩阵.md)，用代表页校准再扩展。

## 收尾

- 正式交付在outputs，源文件在src，素材在assets，过程与中间产物在docs/work。
- README/HANDOFF更新为实际状态，待验项保留；按[收尾模板](Projects/Project-007-可迁移Workspace工作流/assets/templates/任务收尾.md)填写。
- 可复用方法写入复利日志；一次性业务数值不升级全局规则。
- 新业务目录默认被工作流仓库忽略；提交编号登记与通用经验时按[版本与备份](Projects/Project-007-可迁移Workspace工作流/docs/版本与备份.md)检查具体范围。

编号登记应随通用工作流同步。并行机器创建项目前先同步登记，不能在离线分叉中把同一编号用于不同项目；冲突先手工核对，不自动覆盖。

## 续接与清理

先查现有README和编号登记；同一任务维护原项目，不为每次检查新建编号。005/006迁移版仍用原身份，001—007已保留，首个新项目008。标准五目录按用途保存；是否为空不证明可删除。归档/清理先核对源文件、引用、未提交与必要忽略成果、备份可恢复性，独立业务仓库不默认搬迁。
