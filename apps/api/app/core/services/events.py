from core.databases.models import AuditLog


def audit(db, user, row, action, **data):
    db.add(
        AuditLog(
            user_id=user.id,
            table_name=row.__tablename__,
            record_id=str(row.id),
            action=action,
            new_data={"cluster_id": str(user.cluster_id) if user.cluster_id else None, **data},
        )
    )
