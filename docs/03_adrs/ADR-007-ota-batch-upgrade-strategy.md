# ADR-007：OTA 批量升级策略

## 状态

Accepted

## 背景

题目要求设备固件 OTA 批量升级不影响在线设备。仓库设备数量多，若一次性全量升级，失败会扩大影响范围；若只人工逐台升级，运维成本不可接受。

## 决策驱动因素

- QAS-007：OTA 批量升级不中断在线设备。
- FR-004：运维修改设备 desired firmwareVersion。
- ASR-007：OTA 采用批量、灰度、可回滚策略。

## 可选方案

### 方案 A：一次性全量升级

- 优点：操作简单，升级窗口短。
- 缺点：失败影响面大，可能同时中断大量在线设备。
- 对质量属性影响：可靠性风险高。

### 方案 B：按批次灰度升级 + Device Shadow desired state

- 优点：可控制影响面，离线设备保留 desired，失败可暂停和回滚。
- 缺点：升级周期更长，需要状态追踪。
- 对质量属性影响：提升可靠性和可维护性。

### 方案 C：完全人工升级

- 优点：人工可现场判断。
- 缺点：规模化不可行，审计和一致性差。
- 对质量属性影响：可维护性弱。

## 决策结果

选择 **方案 B**。运维通过 Device Shadow 修改 `desired.firmwareVersion`；Inventory Shadow Service 发布 `ota-command.v1`，生产环境由边缘网关按批次、灰度、失败回滚策略执行。

## 后果

### 正面影响

- 单批影响面可控，例如不超过设备总数 10%。
- 离线设备在线后可根据 desired state 自动收敛。
- 升级过程可审计、可暂停、可回滚。

### 负面影响/权衡

- 需要跟踪每台设备升级状态和失败原因。
- 需要定义固件兼容性、回滚包和升级窗口。

### 引入的技术债务

- 原型只模拟 OTA command 事件，没有真实固件下载、校验和烧录过程。

## 验证方式

- 调用 `PATCH /v1/devices/{deviceId}/desired` 设置 `firmwareVersion`。
- 查询 shadow 查看 desired 更新。
- 查看服务日志或 MQTT 订阅确认 `events.ota.command.v1` 发布。
- 证据见 `docs/05_evidence/PoC_Report.md`。
