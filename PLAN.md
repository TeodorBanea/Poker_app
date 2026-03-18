# Poker Advisor — Local Real-Time Screen Analyzer

## Context

Build a hotkey-triggered poker advisor that captures the poker table from screen, sends it to a local vision model, and displays strategic advice in a transparent overlay. Fully offline, runs on AMD RX 9060 XT 16GB (RDNA 4) + Windows 11.

---

## Research Findings

### Inference Backend: Ollama (Vulkan fallback)

| Backend | RDNA 4 Status | Notes |
|---------|--------------|-------|
| **Ollama ≥ 0.17.8** | ✅ Works | ROCm 7 support for gfx1200. Set `OLLAMA_VULKAN=1` if ROCm is unstable |
| llama.cpp Vulkan | ✅ Works | Best raw performance, but more manual setup for vision models |
| ONNX + DirectML | ✅ Works | GPU-agnostic fallback, lower perf |
| vLLM | ❌ Linux-only | Not suitable |

**Decision**: Ollama for simplicity. If GPU not detected, set env var `OLLAMA_VULKAN=1` for Vulkan offload.

### Vision Model: Qwen2.5-VL 7B (Q4_K_M)

| Model | Disk | VRAM | OCR (DocVQA) | Reasoning (MMMU) | Notes |
|-------|------|------|-------------|-------------------|-------|
| **Qwen2.5-VL 7B** | ~4.5 GB | ~6-7 GB | 95.7 | 58.6 | Best OCR + reasoning combo |
| MiniCPM-V 2.6 | ~4.4 GB | ~7 GB | Strong | Moderate | Good alternative |
| Llama 3.2 Vision 11B | ~6.5 GB | ~8-10 GB | 88.4 | Lower | Faster but weaker OCR |
| Moondream 2 | ~1.5 GB | ~2.5 GB | Basic | Weak | Too small for strategy |

**Decision**: `qwen2.5vl:7b` via Ollama. Best card/text reading accuracy, strong enough reasoning for pot odds and action recommendations. Fits easily in 16GB VRAM with room to spare.

### Python Stack (5 dependencies)

| Component | Library | Why |
|-----------|---------|-----|
| Screen capture | **mss** | 3ms/capture, reliable |
| Window finding | **pywin32** | `win32gui.EnumWindows` to locate poker window |
| Hotkey | **keyboard** | Simplest global hotkey API, works while poker client is focused |
| Overlay | **tkinter** (stdlib) | Zero extra deps, transparent + click-through via ctypes |
| LLM client | **ollama** (Python) | Auto base64 encoding, native vision support |
| Config | **pyyaml** | Simple config file |

---

## Architecture

```
F8 pressed (keyboard) → find poker window (win32gui) → capture region (mss)
  → base64 PNG → Ollama qwen2.5vl:7b → parse JSON response
  → update tkinter overlay with color-coded advice
```

**Threading model**:
- Main thread: tkinter event loop (overlay)
- Daemon thread: inference worker, waits on `threading.Event`, posts results via `queue.Queue`
- Keyboard thread: managed internally by `keyboard` library

---

## Project Structure

```
C:\Poker_app\
├── poker.py              # Phase 1: single-file prototype (~250 lines)
├── config.yaml           # User settings (Phase 2)
├── requirements.txt      # mss, keyboard, ollama, pywin32, pyyaml
├── prompts/
│   └── system_prompt.txt # Editable poker prompt (Phase 2)
└── modules/              # Refactored modules (Phase 2)
    ├── capture.py
    ├── inference.py
    ├── overlay.py
    ├── hotkey.py
    └── config.py
```

---

## System Prompt (for poker analysis)

```
You are an expert poker advisor analyzing a screenshot from an online poker table.

STEP 1 - READ THE TABLE:
- Identify your hole cards (face-up cards closest to bottom/hero position)
- Identify community cards (center of table)
- Identify current street (preflop, flop, turn, river)
- Read pot size, hero's stack, villain stacks
- Identify hero's position and current action required

STEP 2 - ANALYZE:
- Hand strength (made hand + draw potential)
- Pot odds if facing a bet
- Position advantage, number of players, stack-to-pot ratio

STEP 3 - RESPOND with ONLY this JSON:
{
  "hand": "e.g. As Kh",
  "board": "e.g. Td 7s 2c",
  "street": "preflop|flop|turn|river",
  "pot": "pot size",
  "action": "FOLD | CHECK | CALL | RAISE | ALL-IN",
  "sizing": "bet/raise amount if applicable",
  "reasoning": "One sentence explaining why"
}

If you cannot read cards clearly, say so and recommend CHECK or FOLD.
```

---

## Implementation Phases

### Phase 1 — Single-File Prototype
**Goal**: Prove the full pipeline works end-to-end.

1. Install Ollama, pull model: `ollama pull qwen2.5vl:7b`
   - If GPU not detected: `set OLLAMA_VULKAN=1` then restart Ollama
2. Create `C:\Poker_app\`
3. Write `requirements.txt`: mss, keyboard, ollama, pywin32, pyyaml
4. Write `poker.py` — single file with:
   - Hardcoded config at top (hotkey, model, window title)
   - `find_poker_window()` — EnumWindows + title substring match
   - `capture_window()` — mss region capture → PNG bytes → base64
   - `analyze()` — ollama.chat with system prompt + image
   - `parse_advice()` — regex JSON extraction with raw-text fallback
   - Worker thread: Event → capture → inference → Queue
   - Tkinter overlay: always-on-top, semi-transparent, polls Queue every 100ms
   - F8 hotkey with Lock-based debouncing

**Test**: Open a poker screenshot in an image viewer, set window title to match, press F8, verify advice appears in overlay within 10 seconds.

### Phase 2 — Refactor and Polish
- Extract modules: capture.py, inference.py, overlay.py, hotkey.py, config.py
- Add click-through overlay (ctypes `WS_EX_TRANSPARENT`)
- Add config.yaml with overlay position, model, hotkey, window title
- Externalize system prompt to `prompts/system_prompt.txt`
- Color-coded actions: red=FOLD, yellow=CHECK/CALL, green=RAISE, magenta=ALL-IN
- Auto-hide overlay after 15 seconds

### Phase 3 — Reliability and Prompt Tuning
- Error handling: Ollama not running, model not found, window not found → show in overlay
- Startup check: verify Ollama + model available before entering main loop
- Stress-test with various poker situations (preflop, multiway, all-in)
- Tune system prompt based on actual model output quality
- Performance optimization: adjust `num_predict`, try lower temperature

### Phase 4 — Optional: Two-Stage Pipeline
Only if Qwen2.5-VL consistently misreads cards:
- Add OCR stage (PaddleOCR/EasyOCR) to extract text from screenshot
- Feed structured text to a text-only reasoning model
- Separates "reading" from "thinking" for better accuracy

---

## Verification Plan

1. **Model test**: `ollama run qwen2.5vl:7b` with a poker screenshot → verify it reads cards correctly
2. **GPU test**: Check `ollama ps` shows GPU layers loaded, not CPU-only
3. **Capture test**: Run `find_poker_window()` → verify it finds the poker client
4. **End-to-end**: Press F8 over poker table → advice appears in overlay within 10s
5. **Edge cases**: Test with minimized window (should error), obscured window, different poker variants
