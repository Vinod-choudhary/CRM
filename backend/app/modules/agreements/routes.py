from datetime import datetime, timedelta, timezone
from uuid import uuid4
from pathlib import Path
import hashlib

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
import mimetypes
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.modules.agreements.models import (
    Agreement,
    AgreementAcceptance,
    AgreementEvent,
    AgreementTemplate,
)
from app.modules.agreements.schemas import (
    AcceptanceCreate,
    AgreementCreate,
    AgreementOut,
    TemplateCreate,
    TemplateOut,
)
from app.modules.institutions.institution import Institution
from app.modules.collaborations.school_partnership import SchoolPartnership
from app.modules.collaborations.college_engagement import CollegeEngagement


MANAGER_ROLES = {"ADMIN", "MANAGEMENT"}
CREATE_ROLES = MANAGER_ROLES | {"REGIONAL_MANAGER", "EMPLOYEE", "TRAINER_COORDINATOR"}

router = APIRouter(prefix="/agreements", tags=["Agreement Management"])


def _role(user) -> str:
    """Return a normalized role name for either a Role model or a string role."""
    role_value = getattr(user, "role", None)

    # User.role is a SQLAlchemy relationship to the Role model in this project.
    if role_value is not None and hasattr(role_value, "name"):
        role_value = role_value.name

    # Keep compatibility with authentication objects that expose role_name.
    if not role_value:
        role_value = getattr(user, "role_name", None)

    return str(role_value or "").strip().upper().replace("-", "_").replace(" ", "_")


def _require_role(user, allowed: set[str]) -> None:
    if _role(user) not in allowed:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this agreement action",
        )


def _ensure_record_scope(item: Agreement, user, db: Session) -> None:
    role = _role(user)
    if role in MANAGER_ROLES:
        return

    institution = None
    if item.institution_id is not None:
        institution = (
            db.query(Institution)
            .filter(Institution.id == item.institution_id)
            .first()
        )

    if role == "EMPLOYEE" and institution and institution.assigned_employee_id == user.id:
        return

    if item.created_by_id == user.id and role in CREATE_ROLES:
        return

    raise HTTPException(status_code=403, detail="You do not have access to this agreement")


@router.get("/templates", response_model=list[TemplateOut])
def list_templates(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return (
        db.query(AgreementTemplate)
        .filter(AgreementTemplate.is_active.is_(True))
        .order_by(AgreementTemplate.name)
        .all()
    )


@router.post("/templates", response_model=TemplateOut, status_code=201)
def create_template(
    payload: TemplateCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    _require_role(user, MANAGER_ROLES)
    item = AgreementTemplate(**payload.model_dump(), created_by_id=user.id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.post("/templates/{template_id}/versions", response_model=TemplateOut, status_code=201)
def version_template(
    template_id: int,
    payload: TemplateCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    _require_role(user, MANAGER_ROLES)
    old = db.query(AgreementTemplate).filter(AgreementTemplate.id == template_id).first()
    if old is None:
        raise HTTPException(status_code=404, detail="Template not found")

    old.is_active = False
    item = AgreementTemplate(
        name=payload.name,
        agreement_type=payload.agreement_type,
        body=payload.body,
        version=old.version + 1,
        created_by_id=user.id,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/", response_model=list[AgreementOut])
def list_agreements(
    status_filter: str | None = None,
    institution_id: int | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    role = _role(user)
    query = db.query(Agreement)

    if role == "EMPLOYEE":
        query = (
            query.outerjoin(Institution, Agreement.institution_id == Institution.id)
            .filter(
                or_(
                    Agreement.created_by_id == user.id,
                    Institution.assigned_employee_id == user.id,
                )
            )
        )
    elif role not in MANAGER_ROLES:
        query = query.filter(Agreement.created_by_id == user.id)

    if status_filter:
        query = query.filter(Agreement.status == status_filter.strip().upper())
    if institution_id is not None:
        query = query.filter(Agreement.institution_id == institution_id)

    return query.order_by(Agreement.created_at.desc()).limit(500).all()


@router.post("/", response_model=AgreementOut, status_code=201)
async def create_agreement(
    title: str = Form(..., min_length=2, max_length=200),
    agreement_type: str = Form(..., min_length=2, max_length=60),
    institution_id: int = Form(..., gt=0),
    collaboration_type: str = Form(...),
    collaboration_id: int = Form(..., gt=0),
    expiry_date: datetime | None = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    _require_role(user, CREATE_ROLES)
    institution = db.query(Institution).filter(Institution.id == institution_id).first()
    if institution is None:
        raise HTTPException(status_code=404, detail="Institution not found")
    if _role(user) == "EMPLOYEE" and institution.assigned_employee_id != user.id:
        raise HTTPException(status_code=403, detail="You can only create agreements for institutions assigned to you")

    collaboration_models = {
        "SCHOOL_PARTNERSHIP": SchoolPartnership,
        "COLLEGE_ENGAGEMENT": CollegeEngagement,
    }
    model = collaboration_models.get(collaboration_type)
    if model is None:
        raise HTTPException(status_code=422, detail="Select a valid collaboration type")
    collaboration = db.query(model).filter(
        model.id == collaboration_id,
        model.institution_id == institution_id,
    ).first()
    if collaboration is None:
        raise HTTPException(status_code=404, detail="The selected collaboration does not belong to this institution")

    filename = (file.filename or "").strip()
    suffix = Path(filename).suffix.lower()
    allowed_suffixes = {".pdf", ".doc", ".docx"}
    if suffix not in allowed_suffixes:
        raise HTTPException(status_code=415, detail="Only PDF, DOC and DOCX files are allowed")
    allowed_types = {"application/pdf", "application/msword", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/octet-stream"}
    if file.content_type and file.content_type not in allowed_types:
        raise HTTPException(status_code=415, detail="Unsupported agreement document type")

    content = await file.read(15 * 1024 * 1024 + 1)
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded agreement document is empty")
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Agreement document must not exceed 15 MB")

    upload_dir = Path(__file__).resolve().parents[3] / "uploads" / "agreements"
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid4().hex}{suffix}"
    stored_path = upload_dir / stored_name
    stored_path.write_bytes(content)

    item = Agreement(
        agreement_uid=f"IOFT-AGR-{datetime.now(timezone.utc):%Y%m%d}-{uuid4().hex[:8].upper()}",
        title=title.strip(),
        agreement_type=agreement_type.strip().upper(),
        institution_id=institution_id,
        collaboration_type=collaboration_type,
        collaboration_id=collaboration_id,
        template_id=None,
        template_version=None,
        content_snapshot=f"Uploaded agreement document: {filename}",
        expiry_date=expiry_date,
        created_by_id=user.id,
    )
    db.add(item)
    db.flush()
    db.add(AgreementEvent(
        agreement_id=item.id,
        event_type="CREATED",
        actor_id=user.id,
        details={"status": "DRAFT", "document_filename": filename, "stored_document": stored_name},
    ))
    db.commit()
    db.refresh(item)
    return item


@router.post("/{agreement_id}/submit", response_model=AgreementOut)
def submit_agreement(
    agreement_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    item = (
        db.query(Agreement)
        .filter(Agreement.id == agreement_id)
        .with_for_update()
        .first()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Agreement not found")

    _require_role(user, MANAGER_ROLES)
    _ensure_record_scope(item, user, db)
    if item.status != "DRAFT":
        raise HTTPException(status_code=409, detail="Only draft agreements can be submitted")

    item.status = "PENDING_ACCEPTANCE"
    db.add(AgreementEvent(agreement_id=item.id, event_type="SUBMITTED", actor_id=user.id))
    db.commit()
    db.refresh(item)
    return item


@router.post("/{agreement_id}/accept", response_model=AgreementOut)
def accept_agreement(
    agreement_id: int,
    payload: AcceptanceCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    item = (
        db.query(Agreement)
        .filter(Agreement.id == agreement_id)
        .with_for_update()
        .first()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Agreement not found")

    _require_role(user, MANAGER_ROLES)
    _ensure_record_scope(item, user, db)
    if item.status != "PENDING_ACCEPTANCE":
        raise HTTPException(status_code=409, detail="Agreement is not awaiting acceptance")
    if not payload.confirm_exact_version:
        raise HTTPException(status_code=400, detail="Explicit confirmation of the displayed version is required")

    existing_acceptance = (
        db.query(AgreementAcceptance)
        .filter(AgreementAcceptance.agreement_id == item.id)
        .first()
    )
    if existing_acceptance is not None:
        raise HTTPException(status_code=409, detail="Acceptance already recorded")

    version_hash = hashlib.sha256(item.content_snapshot.encode("utf-8")).hexdigest()
    acceptance = AgreementAcceptance(
        agreement_id=item.id,
        representative_name=payload.representative_name,
        representative_email=payload.representative_email,
        acceptance_method=payload.acceptance_method,
        accepted_version=version_hash,
        evidence_reference=payload.evidence_reference,
        recorded_by_id=user.id,
    )
    db.add(acceptance)
    item.status = "ACCEPTED"
    db.add(
        AgreementEvent(
            agreement_id=item.id,
            event_type="ACCEPTED",
            actor_id=user.id,
            details={
                "accepted_version_sha256": version_hash,
                "method": payload.acceptance_method,
            },
        )
    )
    db.commit()
    db.refresh(item)
    return item


@router.post("/{agreement_id}/reject", response_model=AgreementOut)
def reject_agreement(
    agreement_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    item = (
        db.query(Agreement)
        .filter(Agreement.id == agreement_id)
        .with_for_update()
        .first()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Agreement not found")

    _require_role(user, MANAGER_ROLES)
    _ensure_record_scope(item, user, db)
    if item.status != "PENDING_ACCEPTANCE":
        raise HTTPException(status_code=409, detail="Only pending agreements can be rejected")

    item.status = "REJECTED"
    db.add(AgreementEvent(agreement_id=item.id, event_type="REJECTED", actor_id=user.id))
    db.commit()
    db.refresh(item)
    return item


@router.post("/{agreement_id}/renew", response_model=AgreementOut, status_code=201)
def renew_agreement(
    agreement_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    source = db.query(Agreement).filter(Agreement.id == agreement_id).with_for_update().first()
    if source is None:
        raise HTTPException(status_code=404, detail="Agreement not found")

    _require_role(user, MANAGER_ROLES)
    _ensure_record_scope(source, user, db)
    if source.status not in {"ACCEPTED", "EXPIRED"}:
        raise HTTPException(status_code=409, detail="Only accepted or expired agreements can be renewed")

    source.status = "RENEWAL_PENDING"
    renewed = Agreement(
        agreement_uid=f"IOFT-AGR-{datetime.now(timezone.utc):%Y%m%d}-{uuid4().hex[:8].upper()}",
        title=source.title,
        agreement_type=source.agreement_type,
        template_id=source.template_id,
        template_version=source.template_version,
        institution_id=source.institution_id,
        collaboration_type=source.collaboration_type,
        collaboration_id=source.collaboration_id,
        status="DRAFT",
        content_snapshot=source.content_snapshot,
        expiry_date=None,
        created_by_id=user.id,
    )
    db.add(renewed)
    db.flush()
    db.add(
        AgreementEvent(
            agreement_id=source.id,
            event_type="RENEWAL_INITIATED",
            actor_id=user.id,
            details={"renewal_agreement_id": renewed.id},
        )
    )
    db.add(
        AgreementEvent(
            agreement_id=renewed.id,
            event_type="CREATED_FROM_RENEWAL",
            actor_id=user.id,
            details={"previous_agreement_id": source.id},
        )
    )
    db.commit()
    db.refresh(renewed)
    return renewed


@router.post("/{agreement_id}/terminate", response_model=AgreementOut)
def terminate_agreement(
    agreement_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    item = (
        db.query(Agreement)
        .filter(Agreement.id == agreement_id)
        .with_for_update()
        .first()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Agreement not found")

    _require_role(user, MANAGER_ROLES)
    _ensure_record_scope(item, user, db)
    if item.status not in {"ACCEPTED", "EXPIRED", "RENEWAL_PENDING"}:
        raise HTTPException(
            status_code=409,
            detail="This agreement cannot be terminated in its current status",
        )

    item.status = "TERMINATED"
    db.add(AgreementEvent(agreement_id=item.id, event_type="TERMINATED", actor_id=user.id))
    db.commit()
    db.refresh(item)
    return item


@router.get("/reports/summary")
def agreement_report_summary(
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    _require_role(user, MANAGER_ROLES)
    rows = db.query(Agreement.status, func.count(Agreement.id)).group_by(Agreement.status).all()
    total = sum(count for _, count in rows)
    now = datetime.now(timezone.utc)
    expiring_count = (
        db.query(Agreement)
        .filter(
            Agreement.expiry_date.isnot(None),
            Agreement.expiry_date >= now,
            Agreement.expiry_date <= now + timedelta(days=30),
            Agreement.status == "ACCEPTED",
        )
        .count()
    )
    return {
        "total": total,
        "by_status": {status: count for status, count in rows},
        "expiring_within_30_days": expiring_count,
    }


@router.get("/{agreement_id}/document")
def get_agreement_document(
    agreement_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    item = db.query(Agreement).filter(Agreement.id == agreement_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Agreement not found")
    _ensure_record_scope(item, user, db)

    created_event = (
        db.query(AgreementEvent)
        .filter(AgreementEvent.agreement_id == agreement_id, AgreementEvent.event_type == "CREATED")
        .order_by(AgreementEvent.created_at.desc())
        .first()
    )
    details = (created_event.details or {}) if created_event else {}
    stored_name = str(details.get("stored_document") or "")
    original_name = str(details.get("document_filename") or "agreement-document")
    if not stored_name or Path(stored_name).name != stored_name:
        raise HTTPException(status_code=404, detail="Agreement document was not found")

    document_path = Path(__file__).resolve().parents[3] / "uploads" / "agreements" / stored_name
    if not document_path.is_file():
        raise HTTPException(status_code=404, detail="Agreement document is unavailable on this server")

    media_type = mimetypes.guess_type(original_name)[0] or "application/octet-stream"
    return FileResponse(
        path=document_path,
        media_type=media_type,
        filename=original_name,
    )


@router.get("/{agreement_id}/history")
def agreement_history(
    agreement_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    item = db.query(Agreement).filter(Agreement.id == agreement_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Agreement not found")

    _ensure_record_scope(item, user, db)
    return (
        db.query(AgreementEvent)
        .filter(AgreementEvent.agreement_id == agreement_id)
        .order_by(AgreementEvent.created_at.asc())
        .all()
    )
