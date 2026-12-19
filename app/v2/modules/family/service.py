from sqlalchemy.orm import Session

from ...core.permissions import belongs_to_family
from ..identity.models import User
from . import repository


def get_family_overview(db: Session, user: User) -> dict | None:
    """Return a minimal family overview; private credentials and profile secrets are excluded."""
    family_id = getattr(user, "family_id", None)
    if not family_id or not belongs_to_family(user, family_id):
        return None

    family = repository.get_family(db, family_id)
    if family is None:
        return None

    members = repository.list_members(db, family_id)
    return {
        "id": family.id,
        "name": family.name,
        "members": [
            {
                "id": member.id,
                "display_name": member.display_name,
                "role": member.role,
            }
            for member in members
        ],
    }
