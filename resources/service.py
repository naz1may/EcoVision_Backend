# resources/service.py

import json

from flask import current_app, request
from flask_restful import Resource, abort
from flask_jwt_extended import jwt_required, get_jwt_identity

from models import db, ServiceRequest


ALLOWED_STATUSES = {
    "pending",
    "approved",
    "rejected",
    "in_progress",
    "completed"
}


def get_lang():
    lang = request.headers.get("Accept-Language", "ru")
    lang = lang.lower()[:2]

    if lang not in ["ru", "en"]:
        return "ru"

    return lang


def get_request_data():
    data = request.get_json(silent=True)

    if isinstance(data, dict):
        return data

    return {}


def safe_strip(value):
    if value is None:
        return ""

    return str(value).strip()


def normalize_goals(data):
    goals = data.get("goals")
    goals_labels = data.get("goals_labels")

    if isinstance(goals, list):
        return goals

    if isinstance(goals_labels, list):
        return goals_labels

    if isinstance(goals, str) and goals.strip():
        return [goals.strip()]

    return []


def serialize_service_request(service_request):
    if not service_request:
        return None

    goals = []

    try:
        if service_request.goals_json:
            goals = json.loads(service_request.goals_json)
    except Exception:
        goals = []

    return {
        "id": service_request.id,
        "request_id": f"ECO-{service_request.id}",
        "user_id": service_request.user_id,

        "phone": service_request.phone,
        "email": getattr(service_request, "email", None),
        "location": service_request.location,
        "district": getattr(service_request, "district", None),
        "address": getattr(service_request, "address", None),

        "organization": getattr(service_request, "organization", None),
        "contact_name": getattr(service_request, "contact_name", None),

        "request_type": getattr(service_request, "request_type", None),
        "territory_type": getattr(service_request, "territory_type", None),
        "area_size": getattr(service_request, "area_size", None),
        "preferred_date": getattr(service_request, "preferred_date", None),

        "package_type": getattr(service_request, "package_type", None),
        "goals": goals,

        "comment": getattr(service_request, "comment", None),
        "plants_description": service_request.plants_description,

        "status": service_request.status,
        "created_at": service_request.created_at.isoformat() if service_request.created_at else None
    }


def create_service_request_from_payload(user_id, data):
    goals = normalize_goals(data)

    district = (
        data.get("district")
        or data.get("location")
        or data.get("city")
        or ""
    )

    location = (
        data.get("location")
        or data.get("district")
        or data.get("address")
        or ""
    )

    comment = (
        data.get("comment")
        or data.get("plants_description")
        or data.get("description")
        or ""
    )

    phone = data.get("phone") or ""
    email = data.get("email") or ""

    if not phone and not email:
        abort(400, message="Укажите телефон или email для связи")

    if not location and not district and not data.get("address"):
        abort(400, message="Укажите локацию или адрес территории")

    service_request = ServiceRequest(
        user_id=user_id,

        # Старые поля для совместимости
        phone=safe_strip(phone),
        location=safe_strip(location),
        plants_description=safe_strip(comment),

        # Новые поля EcoVision
        email=safe_strip(email),
        organization=safe_strip(data.get("organization")),
        contact_name=safe_strip(data.get("contact_name") or data.get("contactName")),

        request_type=safe_strip(data.get("type") or data.get("request_type") or "environmental_inspection"),

        territory_type=safe_strip(data.get("territory_type") or data.get("territoryType")),
        district=safe_strip(district),
        address=safe_strip(data.get("address")),
        area_size=safe_strip(data.get("area_size") or data.get("areaSize")),
        preferred_date=safe_strip(data.get("preferred_date") or data.get("preferredDate")),

        package_type=safe_strip(data.get("package_type") or data.get("packageType")),
        goals_json=json.dumps(goals, ensure_ascii=False),

        comment=safe_strip(comment),
        status="pending"
    )

    return service_request


class ServiceRequestResource(Resource):
    @jwt_required()
    def post(self, user_id):
        current_user_id = get_jwt_identity()

        if str(current_user_id) != str(user_id):
            abort(403, message="Запрещено создавать заявки для другого аккаунта")

        data = get_request_data()
        service_request = create_service_request_from_payload(user_id, data)

        db.session.add(service_request)

        try:
            db.session.commit()
        except Exception as error:
            db.session.rollback()
            current_app.logger.error(f"EcoVision service request create error: {error}")
            abort(500, message="Не удалось сохранить заявку. Пожалуйста, попробуйте позже.")

        lang = get_lang()

        message = (
            "Inspection request created successfully"
            if lang == "en"
            else "Заявка на экологическое обследование создана"
        )

        response = serialize_service_request(service_request)

        return {
            "message": message,
            **response
        }, 201

    @jwt_required()
    def patch(self, user_id):
        current_user_id = get_jwt_identity()

        if str(current_user_id) != str(user_id):
            abort(403, message="Нет прав для изменения этой заявки")

        data = get_request_data()
        request_id = data.get("id") or data.get("request_id")
        status = data.get("status")

        if not request_id:
            abort(400, message="ID заявки обязателен")

        if isinstance(request_id, str) and request_id.startswith("ECO-"):
            request_id = request_id.replace("ECO-", "")

        if status not in ALLOWED_STATUSES:
            abort(400, message="Недопустимый статус заявки")

        service_request = ServiceRequest.query.filter_by(
            id=request_id,
            user_id=user_id
        ).first_or_404()

        service_request.status = status

        try:
            db.session.commit()
        except Exception as error:
            db.session.rollback()
            current_app.logger.error(f"EcoVision service request update error: {error}")
            abort(500, message="Ошибка при обновлении статуса заявки")

        return serialize_service_request(service_request), 200


class UserServiceList(Resource):
    @jwt_required()
    def get(self, user_id):
        current_user_id = get_jwt_identity()

        if str(current_user_id) != str(user_id):
            abort(403, message="Доступ запрещён к чужому списку услуг")

        requests = (
            ServiceRequest.query
            .filter_by(user_id=user_id)
            .order_by(ServiceRequest.created_at.desc())
            .all()
        )

        return [serialize_service_request(item) for item in requests], 200