from marshmallow import Schema, ValidationError, fields, validate, validates_schema

EVENT_TYPES = (
    "door_open",
    "call_start",
    "call_ok",
    "key_ok",
    "sip_error",
    "reboot",
    "offline",
)
SEVERITIES = ("info", "warn", "error")


class EventInSchema(Schema):
    panel_code = fields.String(required=True, validate=validate.Length(min=3, max=32))
    event_type = fields.String(required=True, validate=validate.OneOf(EVENT_TYPES))
    severity = fields.String(required=True, validate=validate.OneOf(SEVERITIES))
    message = fields.String(required=True, validate=validate.Length(min=1, max=500))
    happened_at = fields.DateTime(required=False, allow_none=True, load_default=None)

    @validates_schema
    def check_severity_matches_type(self, data, **_kwargs):
        if data.get("event_type") == "sip_error" and data.get("severity") == "info":
            raise ValidationError("sip_error не бывает info", field_name="severity")


class EventUpdateSchema(Schema):
    message = fields.String(required=False, validate=validate.Length(min=1, max=500))
    severity = fields.String(required=False, validate=validate.OneOf(SEVERITIES))

    @validates_schema
    def at_least_one(self, data, **_kwargs):
        if not data:
            raise ValidationError("нужно поле message или severity")


class PanelUpdateSchema(Schema):
    firmware = fields.String(required=False, validate=validate.Length(min=1, max=32))
    courtyard = fields.String(required=False, validate=validate.Length(min=1, max=128))

    @validates_schema
    def at_least_one(self, data, **_kwargs):
        if not data:
            raise ValidationError("нужно поле firmware или courtyard")


class RiskInSchema(Schema):
    panel_code = fields.String(required=True)
    reason = fields.String(required=True, validate=validate.Length(min=3, max=64))
    score = fields.Float(required=True, validate=validate.Range(min=0, max=100))
    details = fields.String(required=True, validate=validate.Length(max=500))


class ServiceInSchema(Schema):
    id = fields.String(required=True)
    name = fields.String(required=False, load_default="service")
    address = fields.String(required=True)
    port = fields.Integer(required=False, load_default=0)
    tags = fields.List(fields.String(), required=False, load_default=list)
    health = fields.String(required=False, load_default="passing")
