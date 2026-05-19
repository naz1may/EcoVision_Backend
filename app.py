# app.py

from dotenv import load_dotenv
import os
import uuid
import json
from datetime import timedelta, datetime

from flask import Flask, send_from_directory, jsonify, request
from flask_restful import Api, Resource
from flask_cors import CORS
from flask_jwt_extended import JWTManager, jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename

from models import db, Analysis, AnalysisImage, AnalysisResult, ServiceRequest
from predictor import EcoVisionPredictor, WastePredictor, TreeHealthPredictor
from translations import MESSAGES

from resources.user import UserRegister, UserProfile, UserHistory, UserLogin
from resources.service import ServiceRequestResource, UserServiceList
from resources.library import LibraryList, LibraryDetail, SaveToFavorites, UserFavorites
from resources.analysis import AnalysisUpload


load_dotenv()

app = Flask(__name__)

CORS(
    app,
    resources={r"/api/*": {"origins": "*"}},
    supports_credentials=True
)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")

os.makedirs(INSTANCE_DIR, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "ecovision-fallback-secret-key")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=10)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    "sqlite:///" + os.path.join(INSTANCE_DIR, "ecovision.db")
)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

db.init_app(app)
api = Api(app)
jwt = JWTManager(app)


# =========================================================
# JWT ERRORS
# =========================================================

@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({
        "message": "Срок действия токена истёк",
        "error": "token_expired"
    }), 401


@jwt.invalid_token_loader
def invalid_token_callback(error):
    return jsonify({
        "message": "Неверный токен",
        "error": "invalid_token"
    }), 401


@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify({
        "message": "Для доступа нужен токен авторизации",
        "error": "authorization_required"
    }), 401


# =========================================================
# HELPERS
# =========================================================

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def get_lang():
    lang = request.headers.get("Accept-Language", "ru").split(",")[0].lower()[:2]

    if lang not in ["ru", "en"]:
        return "ru"

    return lang


def allowed_file(filename):
    if not filename or "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[1].lower()
    return extension in ALLOWED_IMAGE_EXTENSIONS


def save_uploaded_image(file_storage):
    if not file_storage:
        raise ValueError("Файл не передан")

    if not file_storage.filename:
        raise ValueError("Файл не выбран")

    if not allowed_file(file_storage.filename):
        raise ValueError("Поддерживаются только PNG, JPG, JPEG и WEBP")

    original_filename = secure_filename(file_storage.filename)
    extension = original_filename.rsplit(".", 1)[1].lower()
    unique_filename = f"{uuid.uuid4().hex}.{extension}"

    file_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_filename)
    file_storage.save(file_path)

    return {
        "filename": unique_filename,
        "url": f"/static/uploads/{unique_filename}",
        "path": file_path
    }


def get_message(label, lang):
    fallback = MESSAGES.get("unknown", {})

    if label in MESSAGES:
        return MESSAGES[label].get(lang) or MESSAGES[label].get("ru") or fallback.get(lang)

    return fallback.get(lang) or {
        "status": "Анализ завершён",
        "diagnosis": "Результат EcoVision",
        "symptom": "Система обработала изображение.",
        "rec": "Рекомендуется проверка специалистом."
    }


def normalize_prediction(raw_prediction, mode, lang):
    raw_prediction = raw_prediction or {}

    label = (
        raw_prediction.get("label")
        or raw_prediction.get("class")
        or ("waste_pile" if mode == "waste" else "tree_stress")
    )

    label = str(label)

    confidence = raw_prediction.get("confidence", 0.0)

    try:
        confidence = float(confidence)
    except (TypeError, ValueError):
        confidence = 0.0

    if confidence > 1:
        confidence = confidence / 100

    risk_level = (
        raw_prediction.get("risk_level")
        or raw_prediction.get("riskLevel")
        or ("high" if mode == "waste" else "medium")
    )

    objects_count = (
        raw_prediction.get("objects_count")
        or raw_prediction.get("objectsCount")
        or (6 if mode == "waste" else 1)
    )

    try:
        objects_count = int(objects_count)
    except (TypeError, ValueError):
        objects_count = 1

    visual_status = (
        raw_prediction.get("visual_status")
        or raw_prediction.get("visualStatus")
        or ("pollution_detected" if mode == "waste" else "requires_review")
    )

    detections = raw_prediction.get("detections") or []

    message_data = get_message(label, lang)

    display_label = (
        raw_prediction.get("display_label")
        or raw_prediction.get("displayLabel")
        or message_data.get("diagnosis")
        or label
    )

    if mode == "waste" and lang == "ru":
        if label in ["waste_pile", "urban_waste", "possible_waste", "no_visible_waste"]:
            display_label = message_data.get("diagnosis", display_label)

    if mode == "tree" and lang == "ru":
        display_label = message_data.get("diagnosis", display_label)

    description = (
        raw_prediction.get("description")
        or raw_prediction.get("symptom_description")
        or message_data.get("symptom")
        or ""
    )

    recommendation = (
        raw_prediction.get("recommendation")
        or message_data.get("rec")
        or ""
    )

    status_text = message_data.get("status", "Анализ завершён")

    model_name = raw_prediction.get("model") or (
        "waste_detection_demo" if mode == "waste" else "ornamental_apple_tree_pilot"
    )

    fallback = bool(raw_prediction.get("fallback", False))
    error = raw_prediction.get("error")

    return {
        "mode": mode,
        "model": model_name,
        "label": label,
        "display_label": display_label,
        "confidence": round(confidence, 4),
        "risk_level": risk_level,
        "objects_count": objects_count,
        "visual_status": visual_status,
        "description": description,
        "recommendation": recommendation,
        "status_text": status_text,
        "detections": detections,
        "fallback": fallback,
        "error": error,
        "raw": raw_prediction
    }


def split_recommendations(recommendation):
    if isinstance(recommendation, list):
        return recommendation

    if not recommendation:
        return []

    lines = [
        item.strip()
        for item in str(recommendation).replace(";", "\n").split("\n")
        if item.strip()
    ]

    return lines if lines else [str(recommendation)]


def build_analysis_response(mode, prediction, image_url=None, analysis_id=None, lang="ru"):
    normalized = normalize_prediction(prediction, mode, lang)
    recommendations = split_recommendations(normalized["recommendation"])

    if not recommendations:
        if mode == "waste":
            recommendations = [
                "Добавить точку на карту экологических рисков.",
                "Передать участок на проверку ответственной городской службе.",
                "Повторно обследовать территорию после уборки."
            ] if lang == "ru" else [
                "Add the point to the environmental risk map.",
                "Send the area for inspection by the responsible city service.",
                "Repeat the inspection after cleanup."
            ]
        else:
            recommendations = [
                "Зафиксировать дерево на карте мониторинга.",
                "Передать фото специалисту по озеленению или арбористу.",
                "Повторить наблюдение через 7–14 дней."
            ] if lang == "ru" else [
                "Mark the tree on the monitoring map.",
                "Send the photo to a greenery specialist or arborist.",
                "Repeat observation in 7–14 days."
            ]

    return {
        "project": "EcoVision",
        "analysis_id": analysis_id,
        "mode": mode,
        "image_url": image_url,
        "created_at": datetime.utcnow().isoformat(),

        "prediction": {
            "label": normalized["label"],
            "class": normalized["label"],
            "displayLabel": normalized["display_label"],
            "display_label": normalized["display_label"],
            "confidence": normalized["confidence"],
            "probability": normalized["confidence"],
            "riskLevel": normalized["risk_level"],
            "risk_level": normalized["risk_level"],
            "model": normalized["model"],
            "fallback": normalized["fallback"]
        },

        "summary": {
            "objectsCount": normalized["objects_count"],
            "objects_count": normalized["objects_count"],
            "description": normalized["description"],
            "label": normalized["display_label"],
            "confidence": normalized["confidence"],
            "riskLevel": normalized["risk_level"],
            "risk_level": normalized["risk_level"]
        },

        "detections": normalized["detections"],
        "recommendations": recommendations,

        # Старые поля для совместимости с фронтом и историей
        "visual_status": normalized["visual_status"],
        "label": normalized["label"],
        "displayLabel": normalized["display_label"],
        "display_label": normalized["display_label"],
        "confidence": normalized["confidence"],
        "confidence_percent": f"{normalized['confidence'] * 100:.2f}%",
        "status_text": normalized["status_text"],
        "diagnosis_text": normalized["display_label"],
        "symptom_description": normalized["description"],
        "recommendation": "\n".join(recommendations),

        "meta": {
            "model": normalized["model"],
            "fallback": normalized["fallback"],
            "error": normalized["error"],
            "philosophy": (
                "Pilot visual monitoring for ornamental apple trees and similar urban trees"
                if mode == "tree"
                else "Urban waste and pollution detection"
            )
        }
    }


def save_analysis_to_db(user_id, mode, saved_image, prediction, lang):
    normalized = normalize_prediction(prediction, mode, lang)
    recommendations = split_recommendations(normalized["recommendation"])

    analysis = Analysis(
        user_id=user_id,
        mode=mode,
        status="completed"
    )
    db.session.add(analysis)
    db.session.flush()

    analysis_image = AnalysisImage(
        analysis_id=analysis.id,
        image_url=saved_image["url"]
    )
    db.session.add(analysis_image)

    result = AnalysisResult(
        analysis_id=analysis.id,
        analysis_type=mode,
        visual_status=normalized["visual_status"],
        label=normalized["label"],
        display_label=normalized["display_label"],
        confidence=normalized["confidence"],
        risk_level=normalized["risk_level"],
        objects_count=normalized["objects_count"],
        symptom_description=normalized["description"],
        recommendation="\n".join(recommendations),
        raw_response=json.dumps(normalized["raw"], ensure_ascii=False)
    )
    db.session.add(result)

    db.session.commit()

    return analysis


def validate_user_access(user_id):
    current_user_id = get_jwt_identity()

    if str(current_user_id) != str(user_id):
        return False

    return True


# =========================================================
# PUBLIC ANALYSIS RESOURCES
# =========================================================

class PublicTreeAnalysisUpload(Resource):
    def post(self):
        lang = get_lang()

        try:
            uploaded_file = request.files.get("file")
            saved_image = save_uploaded_image(uploaded_file)

            prediction = TreeHealthPredictor.predict(saved_image["path"])

            response = build_analysis_response(
                mode="tree",
                prediction=prediction,
                image_url=saved_image["url"],
                analysis_id=None,
                lang=lang
            )

            return response, 200

        except ValueError as error:
            return {
                "message": str(error),
                "error": "invalid_file"
            }, 400

        except Exception as error:
            print("EcoVision public tree analysis error:", error)
            fallback_prediction = TreeHealthPredictor._fallback_result(error=str(error))

            return build_analysis_response(
                mode="tree",
                prediction=fallback_prediction,
                image_url=None,
                analysis_id=None,
                lang=lang
            ), 200


class PublicWasteAnalysisUpload(Resource):
    def post(self):
        lang = get_lang()

        try:
            uploaded_file = request.files.get("file")
            saved_image = save_uploaded_image(uploaded_file)

            prediction = WastePredictor.predict(saved_image["path"])

            response = build_analysis_response(
                mode="waste",
                prediction=prediction,
                image_url=saved_image["url"],
                analysis_id=None,
                lang=lang
            )

            return response, 200

        except ValueError as error:
            return {
                "message": str(error),
                "error": "invalid_file"
            }, 400

        except Exception as error:
            print("EcoVision public waste analysis error:", error)
            fallback_prediction = WastePredictor._fallback_result(error=str(error))

            return build_analysis_response(
                mode="waste",
                prediction=fallback_prediction,
                image_url=None,
                analysis_id=None,
                lang=lang
            ), 200


class WasteAnalysisUpload(Resource):
    @jwt_required()
    def post(self, user_id):
        lang = get_lang()

        if not validate_user_access(user_id):
            return {
                "message": "Доступ запрещён: нельзя проводить анализ для другого аккаунта",
                "error": "forbidden"
            }, 403

        try:
            uploaded_file = request.files.get("file")
            saved_image = save_uploaded_image(uploaded_file)

            prediction = WastePredictor.predict(saved_image["path"])

            analysis = save_analysis_to_db(
                user_id=user_id,
                mode="waste",
                saved_image=saved_image,
                prediction=prediction,
                lang=lang
            )

            response = build_analysis_response(
                mode="waste",
                prediction=prediction,
                image_url=saved_image["url"],
                analysis_id=analysis.id,
                lang=lang
            )

            return response, 201

        except ValueError as error:
            db.session.rollback()
            return {
                "message": str(error),
                "error": "invalid_file"
            }, 400

        except Exception as error:
            db.session.rollback()
            print("EcoVision waste analysis error:", error)
            return {
                "message": "Ошибка анализа изображения",
                "error": "analysis_failed"
            }, 500


# =========================================================
# PUBLIC SERVICE REQUEST
# =========================================================

class PublicServiceRequestResource(Resource):
    def post(self):
        try:
            data = request.get_json(silent=True) or {}

            goals = data.get("goals") or data.get("goals_labels") or []

            service_request = ServiceRequest(
                user_id=None,
                phone=data.get("phone") or "",
                email=data.get("email") or "",
                location=data.get("district") or data.get("location") or data.get("address") or "",
                district=data.get("district") or "",
                address=data.get("address") or "",
                organization=data.get("organization") or "",
                contact_name=data.get("contact_name") or data.get("contactName") or "",
                territory_type=data.get("territory_type") or data.get("territoryType") or "",
                area_size=data.get("area_size") or data.get("areaSize") or "",
                preferred_date=data.get("preferred_date") or data.get("preferredDate") or "",
                package_type=data.get("package_type") or data.get("packageType") or "",
                goals_json=json.dumps(goals, ensure_ascii=False),
                comment=data.get("comment") or "",
                plants_description=data.get("comment") or "",
                request_type=data.get("type") or data.get("request_type") or "environmental_inspection",
                status="pending"
            )

            db.session.add(service_request)
            db.session.commit()

            return {
                "message": "Заявка на экологическое обследование создана",
                "id": service_request.id,
                "request_id": f"ECO-{service_request.id}",
                "status": service_request.status,
                "created_at": service_request.created_at.isoformat()
            }, 201

        except Exception as error:
            db.session.rollback()
            print("EcoVision public service request error:", error)
            return {
                "message": "Ошибка создания заявки",
                "error": "service_request_failed"
            }, 500


# =========================================================
# DASHBOARD DEMO RESOURCES
# =========================================================

class DashboardResource(Resource):
    def get(self, user_id=None):
        return {
            "project": "EcoVision",
            "stats": {
                "scanned_area": 3.2,
                "pollution_zones": 14,
                "problem_trees": 8,
                "active_alerts": 5
            },
            "risk_zones": [
                {
                    "id": 1,
                    "name": "Парк Ататюрк",
                    "risk": "high",
                    "value": 87,
                    "type": "waste"
                },
                {
                    "id": 2,
                    "name": "Аллея декоративных яблонь",
                    "risk": "medium",
                    "value": 64,
                    "type": "tree"
                },
                {
                    "id": 3,
                    "name": "Промышленная зона",
                    "risk": "low",
                    "value": 32,
                    "type": "report"
                }
            ]
        }, 200


class DetectionsResource(Resource):
    def get(self, user_id=None):
        return {
            "detections": [
                {
                    "id": 1,
                    "type": "waste",
                    "label": "Потенциальная зона загрязнения",
                    "confidence": 0.88,
                    "lat": 42.8746,
                    "lng": 74.5698
                },
                {
                    "id": 2,
                    "type": "tree",
                    "label": "Декоративная яблоня: визуальные признаки стресса",
                    "confidence": 0.84,
                    "lat": 42.8791,
                    "lng": 74.6042
                }
            ]
        }, 200


class EcoAlertsResource(Resource):
    def get(self, user_id=None):
        return {
            "alerts": [
                {
                    "id": 1,
                    "type": "waste",
                    "risk": "high",
                    "message": "Обнаружена потенциальная зона загрязнения",
                    "location": "Парк Ататюрк",
                    "created_at": datetime.utcnow().isoformat()
                },
                {
                    "id": 2,
                    "type": "tree",
                    "risk": "medium",
                    "message": "Декоративная яблоня: найдены визуальные признаки стресса",
                    "location": "Аллея декоративных яблонь",
                    "created_at": datetime.utcnow().isoformat()
                }
            ]
        }, 200


class ReportsResource(Resource):
    def get(self, user_id=None):
        return {
            "reports": [
                {
                    "id": 1,
                    "title": "Демонстрационный экологический отчёт",
                    "district": "Октябрьский район",
                    "pollution_zones": 14,
                    "problem_trees": 8,
                    "status": "generated",
                    "created_at": datetime.utcnow().isoformat()
                }
            ]
        }, 200


# =========================================================
# ROOT / HEALTH
# =========================================================

@app.route("/")
def index():
    return jsonify({
        "status": "EcoVision API is running",
        "version": "2.1.0",
        "project": "EcoVision",
        "description": "AI platform for urban environmental monitoring",
        "ai_modules": {
            "tree": {
                "status": "active",
                "model": "ornamental_apple_tree_pilot",
                "description": "Existing apple leaf model used as MVP for ornamental apple trees and similar urban trees"
            },
            "waste": {
                "status": "demo_or_active_if_model_exists",
                "model": "waste_detection_model.pt",
                "description": "Future YOLO-based waste detection module with demo fallback"
            }
        },
        "endpoints": {
            "auth": ["/api/register", "/api/login"],
            "analysis": [
                "/api/analyze",
                "/api/analyze/waste",
                "/api/user/<id>/analyze",
                "/api/user/<id>/analyze/waste"
            ],
            "services": [
                "/api/service-request",
                "/api/user/<id>/service-request",
                "/api/user/<id>/services"
            ],
            "library": ["/api/library"],
            "dashboard": [
                "/api/dashboard",
                "/api/detections",
                "/api/eco-alerts",
                "/api/reports"
            ]
        }
    })


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "project": "EcoVision",
        "time": datetime.utcnow().isoformat(),
        "tree_ai": "active",
        "waste_ai": "demo_or_active_if_model_exists"
    })


@app.route("/static/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# =========================================================
# ROUTES
# =========================================================

api.add_resource(UserRegister, "/api/register")
api.add_resource(UserLogin, "/api/login")
api.add_resource(UserProfile, "/api/user/<int:user_id>")
api.add_resource(UserHistory, "/api/user/<int:user_id>/history")

api.add_resource(AnalysisUpload, "/api/user/<int:user_id>/analyze", "/api/user/<int:user_id>/analyze/tree")
api.add_resource(WasteAnalysisUpload, "/api/user/<int:user_id>/analyze/waste")

api.add_resource(PublicTreeAnalysisUpload, "/api/analyze", "/api/analyze/tree")
api.add_resource(PublicWasteAnalysisUpload, "/api/analyze/waste")

api.add_resource(ServiceRequestResource, "/api/user/<int:user_id>/service-request")
api.add_resource(PublicServiceRequestResource, "/api/service-request")
api.add_resource(UserServiceList, "/api/user/<int:user_id>/services")

api.add_resource(LibraryList, "/api/library")
api.add_resource(LibraryDetail, "/api/library/<int:item_id>")
api.add_resource(SaveToFavorites, "/api/user/<int:user_id>/save/<int:item_id>")
api.add_resource(UserFavorites, "/api/user/<int:user_id>/favorites")

api.add_resource(DashboardResource, "/api/dashboard", "/api/user/<int:user_id>/dashboard")
api.add_resource(DetectionsResource, "/api/detections", "/api/user/<int:user_id>/detections")
api.add_resource(EcoAlertsResource, "/api/eco-alerts", "/api/user/<int:user_id>/eco-alerts")
api.add_resource(ReportsResource, "/api/reports", "/api/user/<int:user_id>/reports")


# =========================================================
# ERROR HANDLERS
# =========================================================

@app.errorhandler(404)
def handle_404(error):
    return jsonify({
        "message": "Ресурс не найден",
        "error": "not_found"
    }), 404


@app.errorhandler(405)
def handle_405(error):
    return jsonify({
        "message": "Метод не поддерживается для этого endpoint",
        "error": "method_not_allowed"
    }), 405


@app.errorhandler(413)
def handle_413(error):
    return jsonify({
        "message": "Файл слишком большой. Максимальный размер — 20MB",
        "error": "file_too_large"
    }), 413


@app.errorhandler(500)
def handle_500(error):
    return jsonify({
        "message": "Внутренняя ошибка сервера",
        "error": "server_error"
    }), 500


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    is_debug = os.getenv("DEBUG", "False").lower() == "true"
    server_port = int(os.getenv("PORT", 5000))

    app.run(
        debug=is_debug,
        host="0.0.0.0",
        port=server_port
    )