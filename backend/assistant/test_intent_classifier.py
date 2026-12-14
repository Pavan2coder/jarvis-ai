import unittest
from backend.assistant.intent_classifier import classify_intent

class TestIntentClassifierGestures(unittest.TestCase):
    def test_enable_gestures_intents(self):
        """Verifies that various enable gestures commands classify correctly."""
        enable_cases = [
            "start gesture control",
            "enable gestures",
            "turn on camera",
            "activate gestures",
            "start gestures",
            "enable gesture mode",
            "turn on gesture control"
        ]
        for command in enable_cases:
            result = classify_intent(command)
            self.assertEqual(result["intent"], "enable_gestures", f"Failed for: {command}")
            self.assertTrue(result["confidence"] >= 0.90)

    def test_disable_gestures_intents(self):
        """Verifies that various disable gestures commands classify correctly."""
        disable_cases = [
            "stop gesture control",
            "disable gestures",
            "turn off gesture mode",
            "turn off camera",
            "deactivate gestures",
            "stop gestures",
            "disable gesture control",
            "top gesture control"
        ]
        for command in disable_cases:
            result = classify_intent(command)
            self.assertEqual(result["intent"], "disable_gestures", f"Failed for: {command}")
            self.assertTrue(result["confidence"] >= 0.80)

    def test_substring_conflict_prevention(self):
        """Verifies that substring matches like 'on' in 'control' do not misclassify."""
        # This was the core bug: 'stop gesture control' contained 'on' (inside 'control')
        # and got misclassified as 'enable_gestures'
        result = classify_intent("stop gesture control")
        self.assertEqual(result["intent"], "disable_gestures")
        
        # 'volume on' should not trigger gesture intents (no gesture keyword)
        result = classify_intent("volume on")
        self.assertEqual(result["intent"], "system_control")

    def test_contradictory_commands_prevention(self):
        """Verifies that conflicting intents in a single command are rejected."""
        contradictory_cases = [
            "start and stop gesture control",
            "enable and disable gestures",
            "turn on and turn off camera",
            "activate and deactivate gestures"
        ]
        for command in contradictory_cases:
            result = classify_intent(command)
            self.assertNotEqual(result["intent"], "enable_gestures", f"Failed conflict check for: {command}")
            self.assertNotEqual(result["intent"], "disable_gestures", f"Failed conflict check for: {command}")

    def test_greeting_needs_whole_short_word(self):
        # 'hi' inside 'something' used to hijack this into a greeting
        self.assertEqual(classify_intent("i'm bored put on something by anirudh")["intent"], "query_llm")
        self.assertEqual(classify_intent("hey what is a black hole")["intent"], "query_llm")
        self.assertEqual(classify_intent("hi jarvis")["intent"], "greeting")

    def test_folder_on_desktop_is_not_an_app(self):
        self.assertNotEqual(classify_intent("open the erp folder on the desktop")["intent"], "open_app")
        self.assertNotEqual(classify_intent("open erp on desktop")["intent"], "open_app")

    def test_google_routing(self):
        for cmd in ["check my emails", "what emails did i get", "any new mail", "read my gmail"]:
            self.assertEqual(classify_intent(cmd)["intent"], "email_updates", cmd)
        r = classify_intent("open excel sheet in google")
        self.assertEqual((r["intent"], r["entities"]["service"], r["entities"]["name"]), ("google_open", "sheet", ""))
        r = classify_intent("open google sheets budget 2026")
        self.assertEqual((r["entities"]["service"], r["entities"]["name"]), ("sheets", "budget 2026"))
        self.assertEqual(classify_intent("open gmail")["intent"], "google_open")
        self.assertEqual(classify_intent("open google calendar")["entities"]["service"], "calendar")
        # desktop apps / folders must not be hijacked
        self.assertEqual(classify_intent("open excel")["intent"], "open_app")
        self.assertEqual(classify_intent("open word")["intent"], "open_app")
        self.assertNotEqual(classify_intent("open documents")["intent"], "google_open")

    def test_substring_false_positives(self):
        # these used to lock / suspend the PC or run a RAM check
        self.assertEqual(classify_intent("open telegram")["intent"], "open_app")
        self.assertNotEqual(classify_intent("what time is it on the clock")["intent"], "system_control")
        self.assertNotEqual(classify_intent("tell me a sleep story")["intent"], "system_control")
        self.assertNotEqual(classify_intent("what is a dimension")["intent"], "system_control")
        self.assertEqual(classify_intent("lock the pc")["entities"]["action"], "lock")
        self.assertEqual(classify_intent("put the computer to sleep")["entities"]["action"], "sleep")
        self.assertEqual(classify_intent("check ram usage")["entities"]["target"], "ram")
        self.assertNotEqual(classify_intent("open wordpad")["entities"].get("app_name"), "word")

    def test_youtube_play(self):
        r = classify_intent("open youtube and play spider-man beyond the spider verse trailer")
        self.assertEqual((r["intent"], r["entities"]["query"]),
                         ("browser_automation", "spider-man beyond the spider verse trailer"))
        r = classify_intent("play lofi beats on youtube")
        self.assertEqual(r["entities"]["query"], "lofi beats")
        self.assertEqual(classify_intent("open youtube and search for cats")["entities"]["query"], "cats")

    def test_routines_and_screen(self):
        r = classify_intent("create routine morning: open chrome, play lofi on youtube then set volume to 30")
        self.assertEqual((r["intent"], r["entities"]["name"]), ("create_routine", "morning"))
        from backend.assistant.plugins.system import split_routine_steps
        self.assertEqual([s["target"] for s in split_routine_steps(r["entities"]["body"])],
                         ["open chrome", "play lofi on youtube", "set volume to 30"])
        self.assertEqual(classify_intent("make a routine called gaming that opens steam")["entities"]["name"], "gaming")
        self.assertEqual(classify_intent("run routine morning")["entities"]["name"], "morning")
        self.assertEqual(classify_intent("run my morning routine")["entities"]["name"], "morning")
        self.assertEqual(classify_intent("start chrome")["intent"], "open_app")  # no false positive
        r = classify_intent("summarize what's on my screen")
        self.assertEqual((r["intent"], r["entities"]["target"]), ("screen_summary", "screen"))
        self.assertEqual(classify_intent("summarize my clipboard")["entities"]["target"], "clipboard")
        self.assertEqual(classify_intent("take a screenshot")["intent"], "screenshot")

    def test_timers_and_media(self):
        from backend.assistant.plugins.timers import parse_when
        import datetime
        c = lambda t: classify_intent(t)
        self.assertEqual(c("set a timer for 5 minutes")["intent"], "set_timer")
        self.assertEqual(c("remind me to call mom in 10 minutes")["intent"], "set_timer")
        self.assertEqual(c("cancel the timer")["intent"], "cancel_timers")
        self.assertEqual(parse_when("set a timer for 1 hour 30 minutes")[0], 5400)
        self.assertEqual(parse_when("set a 10 second timer")[0], 10)
        self.assertEqual(parse_when("timer for an hour")[0], 3600)
        now = datetime.datetime(2026, 1, 1, 20, 0)
        self.assertEqual(parse_when("alarm at 7:30 am", now)[0], 11.5 * 3600)  # rolls to tomorrow
        self.assertEqual(parse_when("alarm at 9 pm", now)[0], 3600)
        self.assertIsNone(parse_when("alarm at 5", now))
        for phrase, key in [("next", "next"), ("pause the music", "pause"), ("skip this song", "skip"),
                            ("previous track", "previous"), ("resume", "resume")]:
            r = c(phrase)
            self.assertEqual((r["intent"], r["entities"]["key"]), ("media_control", key), phrase)
        self.assertNotEqual(c("play lofi beats")["intent"], "media_control")
        r = c("set spotify volume to 30")
        self.assertEqual((r["intent"], r["entities"]["app"], r["entities"]["action"], r["entities"]["value"]),
                         ("app_volume", "spotify", "set", 30))
        self.assertEqual(c("turn the youtube volume down")["entities"]["action"], "down")
        self.assertEqual(c("mute spotify")["entities"]["action"], "mute")
        self.assertEqual(c("set volume to 40")["intent"], "system_control")  # master volume untouched
        self.assertNotEqual(c("play lofi on youtube")["intent"], "app_volume")

if __name__ == "__main__":
    unittest.main()
