# Poker Advisor

Real-time poker advisor that captures your poker table screen, sends it to Claude's vision API, and displays strategic advice in a transparent overlay.

Press a hotkey (default **F8**) while a poker table is visible to get instant action recommendations — **FOLD**, **CHECK**, **CALL**, **RAISE**, or **ALL-IN** — with reasoning.

![Windows](https://img.shields.io/badge/platform-Windows-blue)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-yellow)

## How It Works

```
F8 pressed → find poker window → capture screen region
  → send PNG to Claude (vision) → parse JSON response
  → display color-coded advice in overlay
```

- **Screen capture** — finds the poker client window by title and captures it with `mss`
- **Vision analysis** — sends the screenshot to Claude Haiku for card reading + strategy
- **Overlay** — always-on-top, semi-transparent, draggable tkinter window with color-coded actions
- **Click-through** — overlay becomes click-through after auto-hide so it doesn't interfere with gameplay

## Setup

### Prerequisites

- Python 3.11+
- An [Anthropic API key](https://console.anthropic.com/)
- Windows 11 (uses Win32 APIs for window capture)

### Install

```bash
git clone https://github.com/TeodorBanea/Poker_app.git
cd Poker_app
pip install -r requirements.txt
```

### Set your API key

```powershell
$env:ANTHROPIC_API_KEY="sk-ant-..."
```

Or set it permanently via System Environment Variables.

### Run

```bash
python poker.py
```

Open a poker client (or any window with "poker" in the title), press **F8**, and the overlay will show advice within a few seconds.

## Configuration

Edit [config.yaml](config.yaml) to customize:

```yaml
hotkey: "f8"
model: "claude-haiku-4-5-20251001"
window_title: "poker"

overlay:
  width: 340
  height: 220
  x: 50
  y: 50
  alpha: 0.85
  auto_hide_seconds: 15

inference:
  temperature: 0.3
  num_predict: 300
```

The system prompt can be edited in [prompts/system_prompt.txt](prompts/system_prompt.txt).

## Project Structure

```
Poker_app/
├── poker.py              # Entry point
├── config.yaml           # User settings
├── requirements.txt      # Dependencies
├── prompts/
│   └── system_prompt.txt # Editable poker analysis prompt
└── modules/
    ├── capture.py        # Window finding + screen capture
    ├── inference.py      # Claude API vision call + JSON parsing
    ├── overlay.py        # Tkinter overlay with click-through
    ├── hotkey.py         # Global hotkey registration
    └── config.py         # YAML config loader
```

## Action Colors

| Action   | Color   |
|----------|---------|
| FOLD     | Red     |
| CHECK    | Yellow  |
| CALL     | Yellow  |
| RAISE    | Green   |
| ALL-IN   | Magenta |

## License

MIT
