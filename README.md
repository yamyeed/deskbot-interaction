# Deskbot Interaction

[![CI](https://github.com/yamyeed/deskbot-interaction/actions/workflows/ci.yml/badge.svg)](https://github.com/yamyeed/deskbot-interaction/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

桌面智能助手交互层（WatcheRobot Application Interaction Layer）— 面向日程规划与会议纪要场景的交互状态机、端口抽象与安全确认边界。

A clean, SDK-decoupled interaction skeleton for a desktop robot assistant handling schedule planning and meeting notes via explicit port interfaces and confirmation guardrails.

## 核心设计 / Architecture & Guardrails

- **Ports & Adapters (`assistant_interaction.ports`)**：交互管理骨架本身不耦合具体日程提取、规划、录音、转写或纪要生成实现，业务服务通过协议接口接入。
- **手势与写回安全边界**：
  - 手势（`swipe_left` / `swipe_right` / `open_palm_hold` / `palm_down`）需显式开启后才生效，且仅用于导航/详情/退出识别，不会自动创建、修改或删除日程，也不会触发录音。
  - 日程写回必须经过 `confirmation.resolve`（`payload.accepted`）显式确认。
  - 业务端口未接入时显式抛出 `IntegrationUnavailable`，返回可呈现的错误提示而非伪造结果。

## 目录结构 / Project Structure

```text
desktop_assistant/
├── app.json                          # WatcheRobot 应用清单
├── app.py                            # Runtime 接入入口
├── icon.svg
├── README.md                         # 消息协议与事件字段详述
├── assistant_interaction/
│   ├── __init__.py
│   ├── manager.py                    # InteractionManager 状态机与边界校验
│   ├── models.py                     # 状态与事件数据模型
│   └── ports.py                      # 外部业务服务端口定义
└── tests/
    └── test_interaction_manager.py   # 状态机与安全边界单元测试（5 用例）
```

## 快速验证 / Quick Test

交互状态机零外部依赖，可直接运行标准库单元测试：

```bash
cd desktop_assistant
python3 -m unittest discover -s tests -v
```

安装兼容的 WatcheRobot Runtime SDK 后，可在 `desktop_assistant/` 目录下启动：

```bash
watcherobot app run
```

详细 JSON 消息协议见 [desktop_assistant/README.md](desktop_assistant/README.md)。

## License

[MIT](LICENSE)
