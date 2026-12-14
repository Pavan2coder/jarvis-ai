"""Media / entertainment command plugin.

Owns:
  Fallbacks — jokes (order 70)

Placeholder home for future media-playback commands (local music, video, etc.).
"""

import random

from backend.core import config
from backend.assistant.session_memory import session_memory
from backend.voice.audio_engine import speak


def _handle_joke(command) -> bool:
    if any(w in command for w in ["joke", "funny", "make me laugh"]):
        session_memory.set("current_task", "joke_query")
        speak(random.choice(config.jokes))
        return True
    return False


# Media keys are system-wide, so they drive whichever app owns the media session
# (Spotify, YouTube in any browser, VLC...).
_KEYS = {"next": ("nexttrack", "Skipping."), "skip": ("nexttrack", "Skipping."),
         "previous": ("prevtrack", "Going back."), "go back": ("prevtrack", "Going back."),
         "pause": ("playpause", "Pausing."), "resume": ("playpause", "Playing."),
         "play": ("playpause", "Playing.")}
_BROWSERS = {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe"}
_APP_PROCS = {"spotify": {"spotify.exe"}, "youtube": _BROWSERS, "chrome": _BROWSERS, "browser": _BROWSERS}


def _media_control(command, entities):
    key, reply = _KEYS[entities["key"]]
    import pyautogui
    pyautogui.press(key)
    speak(reply)  # note: pause/play share one toggle key, so the reply is a best guess


def _app_sessions(app):
    from pycaw.pycaw import AudioUtilities
    procs = _APP_PROCS[app]
    return [s for s in AudioUtilities.GetAllSessions()
            if s.Process and s.Process.name().lower() in procs]


def _app_volume(command, entities):
    """Per-app volume (not master) via the Windows audio mixer."""
    app, action, value = entities["app"], entities["action"], entities.get("value")
    try:
        sessions = _app_sessions(app)
    except Exception:
        speak("Per-app volume needs pycaw. Run pip install pycaw.")
        return
    if not sessions:
        speak(f"I can't find {app} playing audio. Start something playing first.")
        return
    for s in sessions:
        vol = s.SimpleAudioVolume
        if action in ("mute", "unmute"):
            vol.SetMute(action == "mute", None)
        else:
            cur = vol.GetMasterVolume()
            new = value / 100 if action == "set" else cur + (0.15 if action == "up" else -0.15)
            vol.SetMasterVolume(min(1.0, max(0.0, new)), None)
            vol.SetMute(False, None)
    speak({"mute": f"Muted {app}.", "unmute": f"Unmuted {app}."}.get(
        action, f"{app} volume set to {value} percent." if action == "set" else f"{app} volume {action}."))


INTENTS = {"media_control": _media_control, "app_volume": _app_volume}

FALLBACKS = [
    (70, _handle_joke),
]
