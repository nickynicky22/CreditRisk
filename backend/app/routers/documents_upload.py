"""LOT 2D — dépôt contrôlé des pièces justificatives.

Les fichiers sont écrits hors de toute racine servie en statique, sous un nom
UUID : le nom fourni par le client ne détermine jamais le chemin de stockage.
"""
import uuid
from datetime import date
from pathlib import Path

from fastapi import (
    APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth.access import ensure_customer_access
from app.auth.dependencies import get_current_user, require_write_role
from app.database import get_db
from app.demo.guards import deny_in_demo
from app.models import Customer, DocumentAttachment, User
from app.services.audit import write_audit_log

router = APIRouter(prefix="/customers", tags=["Clients"])

MAX_SIZE_BYTES = 5 * 1024 * 1024
STORAGE_ROOT = Path(__file__).resolve().parents[2] / "storage" / "documents"

# Le type est vérifié par signature binaire, pas seulement par l'extension.
ALLOWED_SIGNATURES = {
    b"%PDF": ".pdf",
    b"\xff\xd8\xff": ".jpg",
    b"\x89PNG\r\n\x1a\n": ".png",
}
ALLOWED_DOCUMENT_TYPES = {
    "cni", "passeport", "titre_sejour", "justificatif_domicile", "bulletin_salaire",
    "releve_bancaire", "contrat_travail", "avis_imposition", "photo", "autre",
}

MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


@router.post("/{customer_id}/documents/upload", status_code=201,
             dependencies=[Depends(deny_in_demo), Depends(require_write_role)])
async def upload_document(
    customer_id: uuid.UUID,
    request: Request,
    file: UploadFile = File(...),
    document_type: str = Form(...),
    expiry_date: date | None = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if customer is None:
        raise HTTPException(status_code=404, detail="Client introuvable.")
    ensure_customer_access(current_user, customer, request)

    if document_type not in ALLOWED_DOCUMENT_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"Type de document invalide. Valeurs admises : {sorted(ALLOWED_DOCUMENT_TYPES)}.",
        )
    content = await file.read(MAX_SIZE_BYTES + 1)
    if len(content) > MAX_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Fichier trop volumineux : 5 Mo maximum.",
        )
    if not content:
        raise HTTPException(status_code=422, detail="Fichier vide.")
    extension = next(
        (ext for signature, ext in ALLOWED_SIGNATURES.items() if content.startswith(signature)),
        None,
    )
    if extension is None:
        raise HTTPException(
            status_code=415,
            detail="Format non accepté : seuls PDF, JPEG et PNG sont autorisés.",
        )

    directory = STORAGE_ROOT / str(customer.id)
    directory.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{extension}"
    destination = directory / stored_name
    destination.write_bytes(content)

    row = DocumentAttachment(
        customer_id=customer.id,
        document_type=document_type,
        file_name=file.filename or f"piece{extension}",
        file_path=str(destination),
        status="recu",
        expiry_date=expiry_date,
        uploaded_by=current_user.id,
    )
    db.add(row)
    db.flush()
    write_audit_log(
        db, "document_attachments", row.id, "INSERT", current_user.id,
        new_values={"customer": str(customer.id), "document_type": document_type,
                    "size_bytes": len(content), "stored_name": stored_name},
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    return {
        "id": str(row.id),
        "document_type": row.document_type,
        "file_name": row.file_name,
        "status": row.status,
        "expiry_date": row.expiry_date.isoformat() if row.expiry_date else None,
    }


@router.get("/{customer_id}/documents/{document_id}/download", dependencies=[Depends(deny_in_demo)])
def download_document(
    customer_id: uuid.UUID,
    document_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Renvoie le fichier après contrôle d'accès à la fiche client.

    Le chemin stocké n'est jamais exposé : il est relu en base et vérifié comme
    étant bien sous la racine de stockage, pour qu'une valeur altérée ne serve
    pas à lire un autre fichier du serveur.
    """
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if customer is None:
        raise HTTPException(status_code=404, detail="Client introuvable.")
    ensure_customer_access(current_user, customer, request)

    doc = (
        db.query(DocumentAttachment)
        .filter(DocumentAttachment.id == document_id, DocumentAttachment.customer_id == customer.id)
        .first()
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Justificatif introuvable.")

    path = Path(doc.file_path).resolve()
    if STORAGE_ROOT.resolve() not in path.parents:
        raise HTTPException(status_code=404, detail="Justificatif introuvable.")
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Fichier introuvable sur le serveur.")

    write_audit_log(
        db, "document_attachments", doc.id, "CONSULTATION", current_user.id,
        new_values={"document_type": doc.document_type, "download": True},
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    return FileResponse(
        path,
        media_type=MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream"),
        filename=doc.file_name,
    )
