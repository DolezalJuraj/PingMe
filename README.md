# PingMe

A small Windows utility that monitors your internet latency and notifies you when it **drops below** a threshold you choose. Handy for waiting until a laggy connection becomes usable again.

## Screenshot

<img src="images/screenshot.png" alt="PingMe screenshot" width="350">

## Download

**[⬇ Download PingMe.exe (v1.0)](https://github.com/DolezalJuraj/PingMe/releases/download/v1.0/PingMe.exe)**

No installation needed, just download and run. Windows SmartScreen may warn you because the file is not signed.

## Usage

1. Set the latency threshold in milliseconds (default `100`).
2. Set the time window in seconds (default `60`).
3. Optionally change the user or server that receives the notification.
4. Click **Start**.

PingMe pings `1.1.1.1` and averages the latency over each time window. Once the average is below the threshold, it sends a Windows message and stops monitoring.

## Requirements

- Windows with the `msg` command available (usually missing on Home editions)
- `ping` output in English, Slovak or Czech

## Build from source

Requires Python 3.10+ and PyInstaller.

```bash
pip install pyinstaller
pyinstaller PingMe.spec
```

The executable is created in the `dist` folder.
