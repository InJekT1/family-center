import unittest
from unittest.mock import AsyncMock

from app.realtime import FamilyConnectionManager


class FamilyConnectionManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_disconnect_removes_connection_and_empty_family_bucket(self):
        manager = FamilyConnectionManager()
        socket = AsyncMock()
        manager.active_connections[17] = [(42, socket)]

        manager.disconnect(17, socket)

        self.assertNotIn(17, manager.active_connections)

    async def test_disconnect_preserves_other_members_and_connections(self):
        manager = FamilyConnectionManager()
        first = AsyncMock()
        second = AsyncMock()
        manager.active_connections[17] = [(42, first), (43, second)]

        manager.disconnect(17, first)

        self.assertEqual(manager.active_connections[17], [(43, second)])

    async def test_disconnect_user_closes_all_family_sockets_and_preserves_other_members(self):
        manager = FamilyConnectionManager()
        moved_user_old_family = AsyncMock()
        moved_user_another_tab = AsyncMock()
        other_member = AsyncMock()
        manager.active_connections = {
            17: [(42, moved_user_old_family), (43, other_member)],
            18: [(42, moved_user_another_tab)],
        }

        await manager.disconnect_user(42)

        self.assertEqual(manager.active_connections, {17: [(43, other_member)]})
        moved_user_old_family.close.assert_awaited_once_with(
            code=1008, reason="Family membership changed",
        )
        moved_user_another_tab.close.assert_awaited_once_with(
            code=1008, reason="Family membership changed",
        )
        other_member.close.assert_not_awaited()

    async def test_broadcast_is_limited_to_explicit_recipient_ids(self):
        manager = FamilyConnectionManager()
        first = AsyncMock()
        second = AsyncMock()
        manager.active_connections[17] = [(42, first), (43, second)]

        await manager.broadcast_to_users(17, {42}, {"type": "private_update"})

        first.send_text.assert_awaited_once()
        second.send_text.assert_not_awaited()

    async def test_broadcast_does_not_cross_family_boundaries(self):
        manager = FamilyConnectionManager()
        family_a = AsyncMock()
        family_b = AsyncMock()
        manager.active_connections = {17: [(42, family_a)], 18: [(43, family_b)]}

        await manager.broadcast_to_users(17, {42, 43}, {"type": "update"})

        family_a.send_text.assert_awaited_once()
        family_b.send_text.assert_not_awaited()


    async def test_disconnect_user_removes_socket_even_when_close_fails(self):
        manager = FamilyConnectionManager()
        broken = AsyncMock()
        broken.close.side_effect = RuntimeError("socket already closed")
        manager.active_connections = {17: [(42, broken)]}

        await manager.disconnect_user(42)

        self.assertNotIn(17, manager.active_connections)
        broken.close.assert_awaited_once()

    async def test_broadcast_removes_failed_socket_and_keeps_healthy_connections(self):
        manager = FamilyConnectionManager()
        broken = AsyncMock()
        healthy = AsyncMock()
        broken.send_text.side_effect = RuntimeError("connection lost")
        manager.active_connections[17] = [(42, broken), (43, healthy)]

        await manager.broadcast_to_users(17, {42, 43}, {"type": "update"})

        self.assertEqual(manager.active_connections[17], [(43, healthy)])
        healthy.send_text.assert_awaited_once()

    async def test_broadcast_to_family_sends_to_all_family_members(self):
        from datetime import datetime

        manager = FamilyConnectionManager()
        first, second = AsyncMock(), AsyncMock()
        manager.active_connections[17] = [(42, first), (43, second)]

        await manager.broadcast_to_family(17, {"updated_at": datetime(2026, 12, 17)})

        first.send_text.assert_awaited_once()
        second.send_text.assert_awaited_once()
        self.assertIn("2026-12-17", first.send_text.await_args.args[0])

    async def test_broadcast_to_unknown_family_and_empty_recipient_set_are_noops(self):
        manager = FamilyConnectionManager()
        socket = AsyncMock()
        manager.active_connections[17] = [(42, socket)]

        await manager.broadcast_to_users(18, {42}, {"type": "update"})
        await manager.broadcast_to_users(17, set(), {"type": "update"})
        await manager.broadcast_to_family(18, {"type": "update"})

        socket.send_text.assert_not_awaited()

if __name__ == "__main__":
    unittest.main()
