import unittest
from unittest.mock import Mock
from app.legacy_chat_routes import register_legacy_chat_routes

class LegacyChatRouteRegistrationTests(unittest.TestCase):
    def test_registers_chat_and_private_voice_endpoints(self):
        routes = {}
        class App:
            def post(self, path):
                def register(handler): routes[("POST", path)] = handler; return handler
                return register
            def get(self, path):
                def register(handler): routes[("GET", path)] = handler; return handler
                return register
        class Database:
            @staticmethod
            def get_db(): return None
        def dependency(value=None): return value
        exports = register_legacy_chat_routes(App(), Database(), Mock(), Mock, Mock, dependency, dependency, Mock, Mock, dependency, dependency, Mock, Mock, Mock, Mock, Mock, Mock, "/tmp/voice-test")
        expected = {("POST", "/chat/room/clear_period/{room_id}"), ("POST", "/chat/room/create"), ("POST", "/chat/room/delete/{room_id}"), ("POST", "/api/chat/send"), ("POST", "/api/chat/edit/{msg_id}"), ("POST", "/api/chat/delete/{msg_id}"), ("GET", "/media/voice/{filename}"), ("POST", "/api/chat/voice")}
        self.assertEqual(set(routes), expected)
        self.assertEqual(set(exports), {"clear_chat_period", "create_chat_room", "delete_chat_room", "api_send_chat_message", "api_edit_chat_message", "api_delete_chat_message", "get_private_voice", "api_send_chat_voice"})
        self.assertIs(exports["api_send_chat_voice"], routes[("POST", "/api/chat/voice")])

if __name__ == "__main__": unittest.main()
