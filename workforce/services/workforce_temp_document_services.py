import base64
import logging
import os
from django.core.exceptions import ValidationError

from workforce.models import WorkforceDocument, WorkforceTempDocument
from .file_services import delete_uploaded_file

logger = logging.getLogger(__name__)


def _safe_extract_uuid(value):
    if not value:
        return None
    val_str = str(value).strip()
    if not val_str:
        return None
    # Handle already-decoded UUID strings
    if len(val_str) == 36 and val_str.count("-") == 4:
        return val_str
    # Handle Relay base64-encoded global IDs
    try:
        decoded = base64.b64decode(val_str).decode()
        if ":" in decoded:
            return decoded.split(":", 1)[1]
    except Exception:
        pass
    return val_str


def _safe_int(value):
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


class WorkforceTempDocumentServices:
    OBJECT_TYPE = WorkforceTempDocument

    def __init__(self, user=None):
        self.user = user

    def get(self, **kwargs):
        qs = (
            self.OBJECT_TYPE.objects.select_related(
                "workforce_document_type",
                "workforce_application",
            )
            .all()
            .order_by("date_created")
        )
        workforce_application_id = kwargs.get("workforce_application_id")
        if workforce_application_id:
            app_id = _safe_extract_uuid(workforce_application_id)
            if app_id:
                qs = qs.filter(workforce_application_id=app_id)
        return qs

    def upsert(self, obj_data):
        obj_data = dict(obj_data)
        obj_data.pop("json_ext", None)

        app_id = _safe_extract_uuid(obj_data.get("workforce_application_id"))
        field_key = (obj_data.get("field_key") or "").strip()
        document_type = (obj_data.get("document_type") or "").strip()
        file_name = (obj_data.get("file_name") or "").strip()
        path = (obj_data.get("path") or "").strip()
        url = (obj_data.get("url") or "").strip()

        missing = []
        if not app_id:
            missing.append("workforce_application_id")
        if not field_key:
            missing.append("field_key")
        if not document_type:
            missing.append("document_type")
        if not file_name:
            missing.append("file_name")
        if not path:
            missing.append("path")
        if not url:
            missing.append("url")
        if missing:
            raise ValidationError(f"Missing required field(s): {', '.join(missing)}")

        doc_type_id = _safe_extract_uuid(obj_data.get("workforce_document_type_id"))
        holder_id = _safe_int(obj_data.get("holder_id"))
        item_index = _safe_int(obj_data.get("item_index"))
        upload_category = (obj_data.get("upload_category") or "applicant").strip() or "applicant"
        form_step_no = (obj_data.get("form_step_no") or "").strip() or None

        defaults = {
            "workforce_document_type_id": doc_type_id or None,
            "form_step_no": form_step_no,
            "document_type": document_type,
            "upload_category": upload_category,
            "item_index": item_index,
            "file_name": file_name,
            "path": path,
            "url": url,
            "holder_id": holder_id,
        }

        self.OBJECT_TYPE.objects.update_or_create(
            workforce_application_id=app_id,
            field_key=field_key,
            defaults=defaults,
        )
        return None

    def delete_temp(self, obj_data):
        obj_data = dict(obj_data)
        obj_data.pop("json_ext", None)

        temp_id = _safe_extract_uuid(obj_data.get("id"))
        app_id = _safe_extract_uuid(obj_data.get("workforce_application_id"))
        field_key = (obj_data.get("field_key") or "").strip()

        if temp_id:
            qs = self.OBJECT_TYPE.objects.filter(id=temp_id)
        elif app_id and field_key:
            qs = self.OBJECT_TYPE.objects.filter(
                workforce_application_id=app_id,
                field_key=field_key,
            )
        else:
            raise ValidationError(
                "Either id or both workforce_application_id and field_key are required."
            )

        paths = list(qs.values_list("path", flat=True))
        qs.delete()

        # Only delete physical files if neither permanent nor remaining temp docs reference them
        for path in set(p for p in paths if p):
            still_referenced_perm = WorkforceDocument.objects.filter(
                path=path, is_deleted=False
            ).exists()
            still_referenced_temp = self.OBJECT_TYPE.objects.filter(path=path).exists()
            if not still_referenced_perm and not still_referenced_temp:
                try:
                    delete_uploaded_file(os.path.basename(path))
                except Exception as exc:
                    logger.warning(f"Failed to delete orphaned temp file {path}: {exc}")
        return None

    @classmethod
    def clear_for_application(cls, application_id):
        app_id = _safe_extract_uuid(application_id)
        if not app_id:
            return 0
        # IMPORTANT: Only delete DB rows. Physical files are now owned by WorkforceDocument.
        deleted_count, _ = cls.OBJECT_TYPE.objects.filter(
            workforce_application_id=app_id
        ).delete()
        return deleted_count
