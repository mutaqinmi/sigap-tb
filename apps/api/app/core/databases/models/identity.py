from datetime import datetime
from typing import ClassVar
from uuid import UUID

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import ClusterType, UserRole, _enum


class Cluster(Base):
    __tablename__ = "clusters"
    supported_methods: Mapped[list[str] | None] = mapped_column(JSON)

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    type: Mapped[ClusterType] = mapped_column(_enum(ClusterType, "cluster_type"), nullable=False)
    address: Mapped[str | None] = mapped_column(Text)
    phone_number: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class User(Base):
    # Set only on the request's authenticated instance, never persisted on the account.
    is_companion: ClassVar[bool | None] = None

    @property
    def reporting_role(self) -> str:
        return UserRole.caregiver.value if self.is_companion else self.role.value

    __tablename__ = "users"
    phone_number: Mapped[str | None] = mapped_column(String(20))
    session_version: Mapped[int] = mapped_column(server_default="0")
    must_change_password: Mapped[bool] = mapped_column(server_default=text("false"))

    __table_args__ = (
        CheckConstraint(
            "role IN ('admin', 'pasien') OR cluster_id IS NOT NULL",
            name="ck_users_cluster_required_for_staff",
        ),
        Index("ix_users_cluster_id", "cluster_id"),
        Index("ix_users_role", "role"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    cluster_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("clusters.id", ondelete="SET NULL")
    )
    role: Mapped[UserRole] = mapped_column(_enum(UserRole, "user_role"), nullable=False)
    username: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    email: Mapped[str | None] = mapped_column(String(150), unique=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("TRUE"))
    is_caregiver: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("FALSE")
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
