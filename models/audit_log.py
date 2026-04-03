from models.base_model import BaseModel


class AuditLog(BaseModel):
    CSV_FILE = "audit_logs.csv"
    COLUMNS = [
        "id", "entity_type", "entity_id", "action",
        "changes_json", "details",
        "created_at", "updated_at",
    ]
    SEARCHABLE = ["entity_type", "action", "details"]
    SORTABLE = ["created_at"]

    @classmethod
    def log(cls, entity_type, entity_id, action, details="", changes=None):
        import json
        return cls.create({
            "entity_type": entity_type,
            "entity_id": entity_id,
            "action": action,
            "details": details,
            "changes_json": json.dumps(changes) if changes else "",
        })


