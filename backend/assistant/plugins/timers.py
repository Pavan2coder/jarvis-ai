"""Timers, reminders and alarms.

Owns:
  Intents — set_timer, cancel_timers

# ponytail: in-memory threading.Timer, so they vanish if Jarvis restarts.
# Persist to a JSON file and re-arm on startup if that ever matters.
"""

import re
import threading
import datetime

from backend.voice.audio_engine import speak

_ACTIVE = []  # live threading.Timer objects

_DUR = re.compile(r"(?:\b(?:in|for|after)\s+)?(?:\b(\d+(?:\.\d+)?)\s*|\b(an?)\s+)(sec(?:ond)?|min(?:ute)?|h(?:ou)?r)s?\b")
_CLOCK = re.compile(r"\b(?:at|for)\s+(\d{1,2})(?::(\d{2}))?\s*(?:([ap])\.?\s?m\b\.?)?")
_UNIT = {"s": 1, "m": 60, "h": 3600}


def parse_when(text, now=None):
    """Return (seconds, label, span) from 'in 5 minutes' / 'for 1 hour 30 minutes' /
    'at 7:30 pm', or None. `span` is the matched text, used to cut it from a reminder."""
    spans = list(_DUR.finditer(text))
    if spans:
        secs = sum(float(m[1] or 1) * _UNIT[m[3][0]] for m in spans)
        return secs, _spoken_duration(secs), spans
    m = _CLOCK.search(text)
    if m and (m[2] or m[3]):  # bare "at 5" is ambiguous; need am/pm or a colon
        hour, minute = int(m[1]), int(m[2] or 0)
        if m[3]:
            hour = hour % 12 + (12 if m[3] == "p" else 0)
        if hour > 23 or minute > 59:
            return None
        now = now or datetime.datetime.now()
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            target += datetime.timedelta(days=1)
        return (target - now).total_seconds(), target.strftime("%I:%M %p").lstrip("0"), [m]
    return None


def _spoken_duration(secs):
    secs = int(secs)
    parts = [f"{n} {u}{'s' if n != 1 else ''}" for n, u in
             ((secs // 3600, "hour"), (secs % 3600 // 60, "minute"), (secs % 60, "second")) if n]
    return " and ".join(parts) or "0 seconds"


def _ring(message):
    for _ in range(2):
        speak(message)


def _set_timer(command, entities):
    when = parse_when(command)
    if not when:
        speak("Tell me when, like set a timer for 5 minutes, or alarm at 7:30 am.")
        return
    secs, label, spans = when
    at = ("at " if ":" in label else "in ") + label  # clock labels contain a colon
    if "remind" in command:
        msg = command
        for m in reversed(spans):
            msg = msg[:m.start()] + msg[m.end():]
        msg = re.sub(r"^.*?\bremind me\b\s*(?:to\b)?\s*", "", msg).strip()
        text = f"Reminder: {msg}." if msg else "This is your reminder."
        ack = f"Okay, I'll remind you {at}."
    elif "alarm" in command:
        text, ack = f"Alarm! It's {label}.", f"Alarm set {at}."
    else:
        text, ack = f"Your timer for {label} is up.", f"Timer set for {label}."
    t = threading.Timer(secs, _ring, args=(text,))
    t.daemon = True
    _ACTIVE.append(t)
    t.start()
    speak(ack)


def _cancel_timers(command, entities):
    live = [t for t in _ACTIVE if t.is_alive()]
    for t in live:
        t.cancel()
    _ACTIVE.clear()
    speak(f"Cancelled {len(live)} timer{'s' if len(live) != 1 else ''}." if live else "You have no active timers.")


INTENTS = {"set_timer": _set_timer, "cancel_timers": _cancel_timers}

FALLBACKS = []
