"""Vision / gesture / camera command plugin.

Owns:
  Intents — camera_capture (photo), enable_gestures, disable_gestures
"""

import os

from backend.assistant.session_memory import session_memory
from backend.voice.audio_engine import speak


# ── Intent handlers (Layer A) ──────────────────────────────────────────────

def _camera_capture(command, entities):
    session_memory.set("current_task", "camera_capture")
    from backend.system import camera_ops
    speak("Taking a photo. Please look at the camera.")
    photo_path = camera_ops.capture_photo()
    if photo_path:
        filename = os.path.basename(photo_path)
        speak(f"Photo captured and saved to Desktop as {filename}.")
    else:
        speak("I was unable to capture a photo. Make sure your camera is connected.")


def _enable_gestures(command, entities):
    session_memory.set("current_task", "enable_gestures")
    from backend.vision.gesture_state import gesture_state_manager, GestureState
    current_state = gesture_state_manager.get_state()

    if current_state in (GestureState.RUNNING, GestureState.STARTING):
        speak("Gesture control is already active.")
    else:
        speak("Starting hand gesture control. Initializing camera.")
        from backend.system import gesture_engine
        gesture_engine.start_gestures()


def _disable_gestures(command, entities):
    session_memory.set("current_task", "disable_gestures")
    from backend.vision.gesture_state import gesture_state_manager, GestureState
    current_state = gesture_state_manager.get_state()

    if current_state == GestureState.STOPPED:
        speak("Gesture control is not running.")
    else:
        speak("Stopping hand gesture control. Releasing camera.")
        from backend.system import gesture_engine
        gesture_engine.stop_gestures()


def _enable_keyboard(command, entities):
    session_memory.set("current_task", "enable_keyboard")
    from backend.vision import virtual_keyboard
    if virtual_keyboard.is_running():
        speak("The gesture keyboard is already open.")
    else:
        speak("Opening the gesture keyboard. Point at a key and pinch to type.")
        if not virtual_keyboard.start_keyboard():
            speak("I couldn't start the gesture keyboard. Make sure your camera is connected.")


def _disable_keyboard(command, entities):
    session_memory.set("current_task", "disable_keyboard")
    from backend.vision import virtual_keyboard
    if not virtual_keyboard.is_running():
        speak("The gesture keyboard is not open.")
    else:
        speak("Closing the gesture keyboard.")
        virtual_keyboard.stop_keyboard()


def _clipboard_text():
    import subprocess
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                       capture_output=True, text=True, timeout=5)
    return r.stdout


pending_summary = {"what": None}


def _screen_summary(command, entities):
    """Ask for consent first: the text is sent to Google's Gemini API."""
    what = entities.get("target", "screen")
    pending_summary["what"] = what
    speak(f"This will send your {what} text to Google Gemini. Say yes to continue or no to cancel.")


def handle_summary_confirm(command) -> bool:
    what, pending_summary["what"] = pending_summary["what"], None
    if not what:
        return False
    if any(w in command.split() for w in ["yes", "yeah", "confirm", "sure", "continue", "go"]):
        _do_summary(what)
    else:
        speak("Cancelled. Nothing was sent.")
    return True


def _do_summary(what):
    """OCR the screen (or read the clipboard), then have Gemini summarize it."""
    session_memory.set("current_task", "screen_summary")
    if what == "clipboard":
        text = _clipboard_text()
    else:
        speak("Reading your screen.")
        from backend.vision import ocr_engine
        res = ocr_engine.capture_screen()
        if res is None:
            speak("I can't capture the screen. Install mss: pip install mss.")
            return
        text = res.text
    text = (text or "").strip()[:4000]  # keep the prompt (and chat history) small
    if not text:
        speak(f"I couldn't find any text on your {what}. Screen reading needs "
              "pytesseract and the Tesseract app installed.")
        return
    from backend.assistant.brain import ask_gemini
    speak(ask_gemini(f"Summarize what's on my {what} in two short spoken sentences. Raw text:\n{text}",
                      remember=False))  # screen/clipboard text must not linger in chat history


INTENTS = {
    "screen_summary": _screen_summary,
    "camera_capture": _camera_capture,
    "enable_gestures": _enable_gestures,
    "disable_gestures": _disable_gestures,
    "enable_keyboard": _enable_keyboard,
    "disable_keyboard": _disable_keyboard,
}

# order 5: runs before every other fallback so the yes/no answer isn't misrouted
FALLBACKS = [(5, handle_summary_confirm)]
