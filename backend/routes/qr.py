import os
import tempfile
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Request,
    UploadFile
)
from sqlalchemy.orm import Session
from urllib.parse import urlsplit
from backend.database.connection import get_db
from backend.models.user import User
from backend.routes.auth import get_current_user
from backend.services.qr_analyzer import analyze_qr_image
from backend.services.scan_recorder import record_analysis
from backend.core.rate_limit import limiter

router = APIRouter(
    prefix="/qr",
    tags=["QR Code Detection"]
)

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {"image/png", "image/jpeg"}
def get_qr_history_content(result: dict) -> str:
    """Return privacy-safe content for QR scan history."""

    content_type = result.get("content_type")
    decoded_content = result.get("decoded_content", "")

    if content_type == "upi_payment":
        return "UPI payment QR code"

    if content_type == "url":
        hostname = urlsplit(decoded_content).hostname

        if hostname:
            return f"URL QR code: {hostname}"

        return "URL QR code"

    return "QR text content"

@router.post("/analyze")
@limiter.limit("5/minute")
async def analyze_qr_endpoint(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    temp_path = None

    try:
        # Check the declared content type.
        if file.content_type not in ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Only PNG and JPEG images are allowed."
            )

        # Read at most 1 byte beyond the permitted limit.
        contents = await file.read(MAX_UPLOAD_BYTES + 1)

        if len(contents) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Image size must not exceed 5 MB."
            )

        if not contents:
            raise HTTPException(
                status_code=400,
                detail="Uploaded image is empty."
            )

        suffix = ".png" if file.content_type == "image/png" else ".jpg"

        # Store the image temporarily for analysis.
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as temp_file:
            temp_file.write(contents)
            temp_path = temp_file.name
        # The analyzer verifies the actual image format and dimensions.
        result = analyze_qr_image(temp_path)
        saved_scan = record_analysis(
            db=db,
            user_id=current_user.id,
            input_type="qr",
            input_content=get_qr_history_content(result),
            result={
                "risk_score": result["risk_score"],
                "risk_level": result["risk_level"],
                "indicators": result.get("indicators", []),
                "recommendation": result.get("recommendation", "")
            },
            scam_type="QR Code Scam Analysis"
        )
        return {
            "analysis": result,
            "saved_scan_id": saved_scan.id
        }

    except HTTPException:
        raise

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to analyze and save the QR code."
        )

    finally:
        await file.close()

        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass