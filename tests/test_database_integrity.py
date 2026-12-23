import uuid

from backend.database.connection import Base, engine, SessionLocal
from backend.models.user import User
from backend.models.scan import Scan


def test_deleting_user_preserves_scans():

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    scan_id = None
    user = None

    try:
        # Create a test user
        user = User(
            full_name="Database Test",
            email=f"dbtest_{uuid.uuid4().hex}@example.com",
            hashed_password="test_hash"
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        # Create a scan belonging to this user
        scan = Scan(
            user_id=user.id,
            input_type="message",
            input_content="Test scan"
        )

        db.add(scan)
        db.commit()
        db.refresh(scan)

        scan_id = scan.id

        # Delete the user
        db.delete(user)
        db.commit()

        # Check whether the scan still exists
        saved_scan = db.get(Scan, scan_id)

        assert saved_scan is not None
        assert saved_scan.user_id is None

    finally:
        # Clean up test data
        if user is not None:
            db.rollback()

        if scan_id is not None:
            saved_scan = db.get(Scan, scan_id)

            if saved_scan is not None:
                db.delete(saved_scan)
                db.commit()

        db.close()