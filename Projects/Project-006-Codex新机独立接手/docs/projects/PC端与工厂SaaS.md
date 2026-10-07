> 独立知识卡；2026-10-06历史证据，不代表新机已恢复。新路径填写assets/项目路径.json，不需要访问旧会话。

# PC端与工厂 SaaS 接手卡

## 同名仓库边界

- PC A：项目路径映射ID：pc-merchant，newui-master / 3372631a，当前干净。
- PC B：项目路径映射ID：pc-factory，newui-master / aca20da4，当前干净。
- 工厂 SaaS：项目路径映射ID：factory-saas，develop / b6e70f71，当前干净。

不能因两个 PC 仓库分支同名便认定内容相同，更不能把一处的 dist 或工作区变更覆盖另一处。本次没有检查远端差异。

## PC 历史任务

- 返洗入口、返洗录入订单归属日、操作记录和日期区布局。
- 返洗能力的统一开关及六处入口；PC B 后续有“打开反洗”等提交。旧聊天最后有中间态检查陈述，开关当前是否启用要读实际代码。
- createOrder 页面布局、布草配送“待更新”箭头换真实资源，不能用近似 CSS 三角替代用户指定图片。
- traditional/hotelPage 在传统类型下的特定样式，避免扩展到加芯 / 租赁。
- 打印名称固定宽度、真实字符数补空格；按实物打印结果验证中英文字符宽度，不用屏幕 CSS 推断。

## SaaS 历史任务

- 货架管理 shelf type 下拉框、芯片批号管理。
- src/views/production/report/assetInventory.vue 增加预警数占位，HEAD b6e70f71 对应该项。
- 仓库 AGENTS 说明 Vue 3 / Element Plus / Pinia / Vue Router，动态菜单权限，表格用 zsTable；列表与 API 模块沿用既有边界。
- serve、build、build:pro、lint、test:unit 当前脚本已记录在项目快照。lint 自动修复和格式化可能改变无关文件，执行前先确认范围。

## 待验收

返洗开关各入口、录入订单归属日、打印实际宽度和后端数据变化都应按实际任务核查。本轮未重跑构建，也未连接测试 / 生产环境，不把历史“测试部署”当成当前线上事实。

源会话：01a079af-802a-7293-b6af-b75299cfe6e7、01a08934-787a-7882-9c82-1ca733d8a3ef、01a0895a-5201-7fa3-a371-6ead23b3ebdb、01a07b60-3399-7122-8935-f93b8a5becab、019f8961-ad56-7872-9769-6b46ddc6545d。


> GitHub 迁移版整理：2026-10-07。正文中的旧版本、旧验收和 Git 状态均为注明日期的历史证据；新机重新核实。原机快照、会话正文与媒体不随本文迁移。
