"""
Poker Advisor — Local Real-Time Screen Analyzer

Press F8 (or configured hotkey) while a poker table is visible
to get strategic advice in a transparent overlay.

Fully offline — uses Ollama + Qwen2.5-VL locally.
"""

import os
import queue
import sys
import threading

import anthropic

from modules.config import load_config, load_system_prompt
from modules.capture import find_poker_window, capture_window
from modules.inference import analyze, parse_advice
from modules.overlay import Overlay
from modules.hotkey import register_hotkey


# ─── Startup Checks ─────────────────────────────────────────────────────────


def startup_checks(cfg: dict) -> list[str]:
    """Run all pre-flight checks. Returns list of error strings (empty = all good)."""
    errors = []

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        errors.append(
            'ANTHROPIC_API_KEY not set. Set it with:\n'
            '  $env:ANTHROPIC_API_KEY="sk-ant-..."'
        )
        return errors

    try:
        client = anthropic.Anthropic(api_key=api_key)
        client.models.list(limit=1)
    except Exception as e:
        errors.append(f"Claude API error: {e}")

    return errors


# ─── Worker Thread ───────────────────────────────────────────────────────────


class InferenceWorker:
    def __init__(self, result_queue: queue.Queue, cfg: dict, system_prompt: str):
        self.result_queue = result_queue
        self.cfg = cfg
        self.system_prompt = system_prompt
        self.trigger = threading.Event()
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def request_analysis(self):
        if self._lock.acquire(blocking=False):
            self.trigger.set()

    def _run(self):
        while True:
            self.trigger.wait()
            self.trigger.clear()
            try:
                self.result_queue.put({"status": "working", "text": "Analyzing..."})

                win_info = find_poker_window(self.cfg["window_title"])
                if win_info is None:
                    self.result_queue.put({
                        "status": "error",
                        "text": f"No window matching '{self.cfg['window_title']}' found.\n"
                                "Open a poker client or image viewer with 'poker' in the title.",
                    })
                    continue

                image_b64 = capture_window(win_info)
                options = {
                    "temperature": self.cfg["inference"]["temperature"],
                    "num_predict": self.cfg["inference"]["num_predict"],
                }

                def progress_cb(text):
                    print(f"  [progress] {text}")
                    self.result_queue.put({"status": "working", "text": text})

                raw = analyze(image_b64, self.cfg["model"], self.system_prompt, options,
                              progress_cb=progress_cb)
                print(f"  [raw response] {raw[:500]}")
                advice = parse_advice(raw)
                print(f"  [parsed] {advice}")
                self.result_queue.put({"status": "ok", "advice": advice})

            except Exception as e:
                self.result_queue.put({"status": "error", "text": str(e)})
            finally:
                self._lock.release()


# ─── Main ────────────────────────────────────────────────────────────────────


def main():
    # Load config
    cfg = load_config()
    system_prompt = load_system_prompt()

    print(f"Poker Advisor starting...")
    print(f"  Model:   {cfg['model']}")
    print(f"  Hotkey:  {cfg['hotkey'].upper()}")
    print(f"  Window:  '{cfg['window_title']}'")

    # Pre-flight checks
    errors = startup_checks(cfg)
    if errors:
        print("\n--- Startup Checks Failed ---")
        for err in errors:
            print(f"  ERROR: {err}")
        print("\nFix the above issues and try again.")
        sys.exit(1)

    print("  Claude:  OK")

    # Build overlay
    overlay = Overlay(cfg)

    # Build worker
    worker = InferenceWorker(overlay.result_queue, cfg, system_prompt)

    # Register hotkey
    register_hotkey(cfg["hotkey"], worker.request_analysis)

    print(f"\nReady! Press {cfg['hotkey'].upper()} over a poker table.")
    overlay.run()


if __name__ == "__main__":
    main()
