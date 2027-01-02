def belongs_to_family(user, family_id: int) -> bool:
    """Check that the authenticated principal belongs to the requested family."""
    return bool(user and family_id and getattr(user, "family_id", None) == family_id)


def can_access_family_record(user, record) -> bool:
    """Fail closed when a record has no family scope or the user is not a member."""
    record_family_id = getattr(record, "family_id", None)
    if record_family_id is None:
        return False
    return belongs_to_family(user, record_family_id)
