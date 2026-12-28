import unittest
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.v2.core.workspaces import WorkspaceContext, require_module_access
from app.v2.modules.family.models import WorkspaceAccess


class WorkspaceAccessDependencyTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        WorkspaceAccess.__table__.create(self.engine)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.db = self.session_factory()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_personal_workspace_is_default_and_needs_no_acl_row(self):
        dependency = require_module_access("finance", lambda: None)
        context = dependency(owner_id=None, user=SimpleNamespace(id=10), db=self.db)
        self.assertEqual(
            context,
            WorkspaceContext(
                owner_id=10, member_id=10, is_owner=True, module_name="finance"
            ),
        )

    def test_shared_workspace_requires_active_permission_for_requested_module(self):
        self.db.add(WorkspaceAccess(
            owner_id=10, member_id=20, can_recipes=True, can_finance=False,
            is_active=True,
        ))
        self.db.commit()

        recipes = require_module_access("recipes", lambda: None)
        context = recipes(owner_id=10, user=SimpleNamespace(id=20), db=self.db)
        self.assertEqual(context.owner_id, 10)
        self.assertEqual(context.member_id, 20)
        self.assertFalse(context.is_owner)

        finance = require_module_access("finance", lambda: None)
        with self.assertRaises(HTTPException) as raised:
            finance(owner_id=10, user=SimpleNamespace(id=20), db=self.db)
        self.assertEqual(raised.exception.status_code, 403)

    def test_unknown_workspace_is_not_disclosed_and_inactive_access_is_denied(self):
        self.db.add(WorkspaceAccess(
            owner_id=10, member_id=20, can_auto=True, is_active=False,
        ))
        self.db.commit()
        dependency = require_module_access("auto", lambda: None)
        with self.assertRaises(HTTPException) as raised:
            dependency(owner_id=10, user=SimpleNamespace(id=20), db=self.db)
        self.assertEqual(raised.exception.status_code, 404)

    def test_unknown_module_fails_at_dependency_construction(self):
        with self.assertRaises(ValueError):
            require_module_access("unregistered-module", lambda: None)


if __name__ == "__main__":
    unittest.main()
