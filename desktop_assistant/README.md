# 桌面智能助手：交互层

这是 WatcheRobot Application 的交互管理骨架。它不实现日程提取、日程规划、录音、转写或纪要生成；这些业务能力通过 `assistant_interaction.ports` 中的接口接入。

## 桌面消息协议

桌面端通过 SDK 的 Desktop channel 发送 JSON：

```json
{"type":"ui.set_gesture_mode","payload":{"enabled":true}}
```

应用回复：

```json
{"type":"ui.state","payload":{"activeView":"today","mode":"idle"}}
```

支持的事件：

- `ui.open_view`：`payload.view` 为 `today`、`schedule`、`meetings` 或 `reminders`。
- `ui.set_gesture_mode`：`payload.enabled` 是布尔值。
- `gesture.detected`：`payload.gesture` 为 `swipe_left`、`swipe_right`、`open_palm_hold` 或 `palm_down`。
- `plan.request`、`recording.start`、`recording.stop`、`summary.request`：预留给对应业务服务。
- `confirmation.resolve`：`payload.accepted` 是布尔值；这是日程写回唯一允许的确认路径。

## 安全边界

- 手势只做导航、详情打开或退出识别，不会创建、修改、删除日程，也不会开始录音。
- 日程写回必须来自 `confirmation.resolve` 的显式确认。
- 日程和会议服务未接入时，应用会返回可呈现的“接口尚未接入”错误，不伪造业务结果。

## 验证

交互状态机不依赖 SDK，可直接执行：

```bash
python3.11 -m unittest discover -s tests -v
```

安装兼容 SDK 后，从本目录启动受 Runtime 管理的应用：

```bash
watcherobot app run
```
