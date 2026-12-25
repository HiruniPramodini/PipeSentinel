"""Identity/account persistence; services own transactions and policy decisions."""

from dataclasses import dataclass
from typing import cast
from uuid import UUID

from sqlalchemy import Table, insert, select
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import InvalidIdentityState
from pipesentinel.identity.models import User, UserIdentity


@dataclass(frozen=True, slots=True)
class IdentityAccountRecord:
    """Minimal projection; an outer join preserves a broken FK as invalid state."""

    mapped_user_id: UUID
    user_id: UUID | None
    status: str | None


class IdentityRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_account(self, issuer: str, subject: str) -> IdentityAccountRecord | None:
        """Match exact values; do not fetch email, entities or lazy relationships."""
        statement = (
            select(UserIdentity.user_id, User.id, User.status)
            .select_from(UserIdentity)
            .outerjoin(User, User.id == UserIdentity.user_id)
            .where(UserIdentity.issuer == issuer, UserIdentity.subject == subject)
            .limit(2)
        )
        # Also avoid autoflush if a caller uses a differently configured Session.
        with self._session.no_autoflush:
            rows = self._session.execute(statement).all()
        if not rows:
            return None
        if len(rows) != 1:
            raise InvalidIdentityState
        row = rows[0]
        return IdentityAccountRecord(row[0], row[1], row[2])

    def create_user(self, display_name: str) -> UUID:
        """Only profile input; defaults supply UUID, active status and timestamps."""
        statement = (
            insert(cast(Table, User.__table__))
            .values(display_name=display_name)
            .returning(User.id)
        )
        with self._session.no_autoflush:
            user_id = self._session.execute(statement).scalar_one()
        if not isinstance(user_id, UUID):
            raise InvalidIdentityState
        return user_id

    def insert_identity(self, user_id: UUID, issuer: str, subject: str) -> None:
        """No upsert/reassignment; unique conflicts must roll back the whole attempt."""
        # Inline suppresses implicit PK RETURNING: runtime may not SELECT identity.id.
        statement = (
            insert(cast(Table, UserIdentity.__table__))
            .inline()
            .values(user_id=user_id, issuer=issuer, subject=subject)
        )
        with self._session.no_autoflush:
            self._session.execute(statement)
