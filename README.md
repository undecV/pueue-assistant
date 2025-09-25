# Pueue Assistant

[English](./README.md) | [正體中文](./README.zh-TW.md)

A TUI status viewer and a modular, and a callback-based notification tool for **[Pueue](https://github.com/Nukesor/pueue)**.

This repository provides two small CLI tools:

- **`pueue-status`** — a terminal UI for monitoring Pueue task status, built with [Textual](https://github.com/Textualize/textual).
- **`pueue-notify`** — a callback triggered by Pueue when tasks finish; it can forward events to pluggable consumers:
  - [Gotify](https://gotify.net/)
  - JSONL file
  - Windows toast

![screenshot.pueue-status.png](./docs/screenshot.pueue-status.png)

## Requirements

- Windows
- Python 3.13+
- Pueue 4.0+

## Installation

```powershell
python -m pip install "git+https://github.com/undecv/pueue-assistant.git"
```

## Usage

### `pueue-status`

Launch the terminal UI to monitor tasks:

```batch
pueue-status
```

Run `pueue-status --help` for more options.

### `pueue-notify`

Configuration is optional — the program has sensible defaults and works without a config file.

**Step 0.** (Optional) Generate a sample configuration file:

```powershell
pueue-notify init
```

Run `pueue-notify init --help` for more options.

By default, the example config is saved to:
`%APPDATA%\pueue-assistant\config.example.yaml`

When not specified with `--config`, the CLI looks for:
`%APPDATA%\pueue-assistant\config.yaml`

**Step 1.** Test the command:

```powershell
pueue-notify call -vvv --id 0
```

Run `pueue-notify call --help` for more options.

**Step 2.** Configure Pueue to call the notifier when a task finishes.
Edit your Pueue daemon config (usually `%APPDATA%\pueue\pueue.yml`) and add a callback:

```yaml
daemon:
  callback: "pueue-notify call --id {{id}}"
```

Restart the Pueue daemon (administrator privilege required):

```powershell
pueued service stop
pueued service start
```

## Extending / Writing Consumers

You can easily add your own consumers. See the examples in
`pueue_assistant/consumers` for reference.
