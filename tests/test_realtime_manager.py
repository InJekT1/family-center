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


if __name__ == "__main__":
    unittest.main()
