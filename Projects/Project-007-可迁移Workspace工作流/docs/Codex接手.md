# Codex接手

1. 在新机用当前账号登录Codex，并在应用中添加/打开此Workspace目录，发送[开场消息](../assets/新会话开场消息.txt)。无需复制旧账号auth.json、sessions或客户端数据库。
2. 请求Codex说明当前工作台根路径、读取的规范、当前任务范围和验证边界；新建项目先完整读00/01/02，代码任务读03。
3. 本库的根AGENTS是简短入口，内容按任务读取；维护项目有自己的AGENTS。打开新创建业务目录时，该项目AGENTS带接手入口。独立外部Git仓库可能只发现自己的指令链，不能假定读到工作台父目录。
4. 外部仓库使用前，直接在第一条消息给出新机实际工作台入口和当前仓库路径，要求先读全局00—03和当前HANDOFF。需要跨仓库持久偏好时，参考[全局AGENTS模板](../assets/templates/全局AGENTS.md)，把新机真实入口写入当前CODEX_HOME的AGENTS并手动合并，保留原规则；不用脚本覆盖整个用户配置。
5. Skill按需重新安装/认证，先find-skills核对来源，专门Skill创建用skill-creator。本库不复制第三方Skill、许可证未知资源或失效插件登录数据；没有某Skill时说明缺口，用可用工具继续授权工作。
6. 模型、权限、MCP、插件、计划任务按当前账号实际能力配置，不冻结历史型号或自动启用旧自动化。新会话/规则修改后重新核对加载，不改变安全沙箱来掩盖路径问题。

官方说明：Codex按全局与项目层发现AGENTS，项目根到当前目录逐层合并，存在override时优先；跨独立仓库与无Git ZIP目录的发现范围需现场验证。[OpenAI AGENTS文档](https://developers.openai.com/codex/guides/agents-md/)。本库只保存小入口，不把所有历史聊天注入指令。
