# Pueue Assistant

[English](./README.md) | [正體中文](./README.zh-TW.md)

一個 **[Pueue](https://github.com/Nukesor/pueue)** 的 TUI 狀態檢視器，以及基於 Callback 的模組化通知工具。

本專案提供兩個小巧的 CLI 工具：

- **`pueue-status`** — 以終端機 UI 監控 Pueue 任務狀態。基於 [Textual](https://github.com/Textualize/textual) 開發。
- **`pueue-notify`** — 在 Pueue 任務完成時觸發的 Callback，可將事件轉發至可插拔的消費者：
  - [Gotify](https://gotify.net/)
  - JSONL file
  - Windows toast

![screenshot.pueue-status.png](./docs/screenshot.pueue-status.png)

## 系統需求

- Windows
- Python 3.13+
- Pueue 4.0+

## 安裝方式

```powershell
python -m pip install "git+https://github.com/undecv/pueue_assistant.git"
```

## 使用方式

### `pueue-status`

啟動終端機 UI 以監控任務：

```batch
pueue-status
```

執行 `pueue-status --help` 可查看更多選項。

### `pueue-notify`

此工具有預設值，不一定需要設定檔即可使用。

**Step 0.** （可選）產生範例設定檔：

```powershell
pueue-notify init
```

執行 `pueue-notify init --help` 可查看更多選項。

預設會將範例設定檔寫入：
`%APPDATA%\pueue-assistant\config.example.yaml`

若未指定 `--config`，CLI 預設會讀取：
`%APPDATA%\pueue-assistant\config.yaml`

**Step 1.** 測試指令：

```powershell
pueue-notify call -vvv --id 0
```

執行 `pueue-notify call --help` 可查看更多選項。

**Step 2.** 設定 Pueue 在任務完成時呼叫 notifier。
編輯 Pueue daemon 的設定檔（通常是 `%APPDATA%\pueue\pueue.yml`）：

```yaml
daemon:
  callback: "pueue-notify call --id {{id}}"
```

然後重新啟動 Pueue daemon（需要系統管理員權限）：

```powershell
pueued service stop
pueued service start
```

## 擴充 / 撰寫消費者

你可以很容易地新增自己的消費者，請參考 `pueue_assistant/consumers` 中的範例。
