# Device Gateway Service

设备接入服务，负责接收遥测和 RFID 扫描、校验设备签名、写入时序数据、发布 MQTT 事件，并在 Broker 不可用时使用 JSONL outbox 缓存。
