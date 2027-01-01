from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class V2ExtendedFrontendTests(unittest.TestCase):
    def test_chat_refresh_is_incremental_and_preserves_reading_position(self):
        script = (ROOT / "static/v2/communication.js").read_text(encoding="utf-8")
        poll = script.split("async function pollChatMessages()", 1)[1].split(
            "function scheduleChatPoll", 1
        )[0]
        self.assertIn('document.visibilityState!=="visible"', poll)
        self.assertIn('panel.getClientRects().length===0', poll)
        self.assertIn('new Set(Array.from(list.querySelectorAll("[data-message-id]")', poll)
        self.assertIn("const nearBottom=", poll)
        self.assertIn("if(nearBottom)list.scrollTop=list.scrollHeight", poll)
        self.assertNotIn("openRoom(", poll)
        self.assertIn("chatPollPending", poll)

    def test_chat_polling_pauses_when_page_is_hidden_and_resumes_online(self):
        script = (ROOT / "static/v2/communication.js").read_text(encoding="utf-8")
        self.assertIn('document.addEventListener("visibilitychange"', script)
        self.assertIn('window.addEventListener("online"', script)
        self.assertIn("scheduleChatPoll(250)", script)
        self.assertIn("clearTimeout(chatPollTimer)", script)


if __name__ == "__main__":
    unittest.main()
