# resources/user.py

from flask import request, current_app
from flask_restful import Resource, reqparse, abort
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User
from translations import MESSAGES


def get_lang():
    lang = request.headers.get("Accept-Language", "ru")
    lang = lang.lower()[:2]

    if lang not in ["ru", "en"]:
        return "ru"

    return lang


def serialize_user(user):
    if not user:
        return None

    return {
        "id": user.id,
        "user_id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "phone": user.phone,
        "location": user.location,
        "organization": getattr(user, "organization", None),
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "analyses_count": len(user.analyses or []),
        "analysis_count": len(user.analyses or []),
        "services_count": len(user.service_requests or []),
        "requests_count": len(user.service_requests or [])
    }


def normalize_role(role):
    allowed_roles = {"user", "eco_service", "municipality"}

    if not role:
        return "user"

    normalized = str(role).strip().lower()

    # Важно: через публичную регистрацию не даём создать admin.
    if normalized not in allowed_roles:
        return "user"

    return normalized


def get_tree_translation(label, lang):
    fallback = {
        "ru": {
            "status": "Анализ дерева завершён",
            "diagnosis": "Визуальные признаки требуют проверки",
            "symptom": "Система обнаружила визуальные признаки, которые могут указывать на стресс или ухудшение состояния городского дерева.",
            "rec": "Зафиксируйте дерево на карте мониторинга и передайте фото специалисту по озеленению."
        },
        "en": {
            "status": "Tree analysis completed",
            "diagnosis": "Visual signs require review",
            "symptom": "The system detected visual signs that may indicate stress or decline in the condition of an urban tree.",
            "rec": "Mark the tree on the monitoring map and send the photo to a greenery specialist."
        }
    }

    if label in MESSAGES:
        return MESSAGES[label].get(lang) or MESSAGES[label].get("ru") or fallback[lang]

    if "healthy" in str(label).lower():
        return {
            "ru": {
                "status": "Серьёзных признаков проблемы не обнаружено",
                "diagnosis": "Визуально дерево выглядит стабильным",
                "symptom": "Выраженные признаки поражения или стресса не обнаружены.",
                "rec": "Можно сохранить изображение в истории наблюдений и повторить проверку позже."
            },
            "en": {
                "status": "No serious issue signs detected",
                "diagnosis": "The tree looks visually stable",
                "symptom": "No strong signs of damage or stress were detected.",
                "rec": "The image can be saved to observation history and checked again later."
            }
        }[lang]

    return fallback[lang]


def build_history_item(analysis, lang, base_url):
    result = analysis.result
    image = analysis.images[0] if analysis.images else None

    mode = getattr(analysis, "mode", None) or getattr(result, "analysis_type", None) or "tree"

    if mode == "waste":
        label = result.label if result else "waste_zone"
        display_label = (
            result.display_label
            if result and getattr(result, "display_label", None)
            else ("Потенциальная зона загрязнения" if lang == "ru" else "Potential pollution zone")
        )

        description = (
            result.symptom_description
            if result and result.symptom_description
            else (
                "На изображении заметны объекты, похожие на мусор или скопление отходов."
                if lang == "ru"
                else "The image contains objects that look like waste or a waste cluster."
            )
        )

        recommendation = (
            result.recommendation
            if result and result.recommendation
            else (
                "Передать участок на проверку ответственной городской службе."
                if lang == "ru"
                else "Send the area for inspection by the responsible city service."
            )
        )

        title = "Анализ мусора" if lang == "ru" else "Waste analysis"
        status_text = "Обнаружена зона загрязнения" if lang == "ru" else "Pollution zone detected"

    else:
        label = result.label if result else "tree_stress"
        translation = get_tree_translation(label, lang)

        display_label = (
            result.display_label
            if result and getattr(result, "display_label", None)
            else translation["diagnosis"]
        )

        description = (
            result.symptom_description
            if result and result.symptom_description
            else translation["symptom"]
        )

        recommendation = (
            result.recommendation
            if result and result.recommendation
            else translation["rec"]
        )

        title = "Анализ дерева" if lang == "ru" else "Tree analysis"
        status_text = translation["status"]

    image_url = None

    if image:
        if image.image_url.startswith("http"):
            image_url = image.image_url
        else:
            image_url = f"{base_url}/{image.image_url.lstrip('/')}"

    confidence_value = result.confidence if result and result.confidence is not None else 0.0

    return {
        "id": analysis.id,
        "analysis_id": analysis.id,
        "mode": mode,
        "type": mode,
        "title": title,
        "status": analysis.status,
        "status_text": status_text,
        "date": analysis.created_at.strftime("%Y-%m-%d %H:%M") if analysis.created_at else None,
        "created_at": analysis.created_at.isoformat() if analysis.created_at else None,
        "image_url": image_url,
        "label": label,
        "displayLabel": display_label,
        "display_label": display_label,
        "diagnosis_text": display_label,
        "result": display_label,
        "description": description,
        "symptom_description": description,
        "recommendation": recommendation,
        "confidence": confidence_value,
        "confidence_percent": f"{confidence_value * 100:.2f}%" if confidence_value <= 1 else f"{confidence_value:.2f}%",
        "riskLevel": result.risk_level if result and getattr(result, "risk_level", None) else "medium",
        "risk_level": result.risk_level if result and getattr(result, "risk_level", None) else "medium",
        "objectsCount": result.objects_count if result and getattr(result, "objects_count", None) else 1,
        "objects_count": result.objects_count if result and getattr(result, "objects_count", None) else 1
    }


user_parser = reqparse.RequestParser()
user_parser.add_argument("name", type=str, required=True, help="Имя обязательно")
user_parser.add_argument("email", type=str, required=True, help="Email обязателен")
user_parser.add_argument("password", type=str, required=True, help="Пароль обязателен")
user_parser.add_argument("phone", type=str, required=False)
user_parser.add_argument("location", type=str, required=False)
user_parser.add_argument("organization", type=str, required=False)
user_parser.add_argument("role", type=str, required=False)

update_parser = reqparse.RequestParser()
update_parser.add_argument("name", type=str, required=False)
update_parser.add_argument("phone", type=str, required=False)
update_parser.add_argument("location", type=str, required=False)
update_parser.add_argument("organization", type=str, required=False)

login_parser = reqparse.RequestParser()
login_parser.add_argument("email", type=str, required=True, help="Email обязателен")
login_parser.add_argument("password", type=str, required=True, help="Пароль обязателен")


class UserRegister(Resource):
    def post(self):
        args = user_parser.parse_args()

        email = args["email"].strip().lower()
        password = args["password"].strip()

        if len(password) < 6:
            abort(400, message="Пароль должен содержать минимум 6 символов")

        if User.query.filter_by(email=email).first():
            abort(409, message="Пользователь с таким email уже существует")

        hashed_password = generate_password_hash(password, method="pbkdf2:sha256")

        new_user = User(
            name=args["name"].strip(),
            email=email,
            password_hash=hashed_password,
            phone=args.get("phone"),
            location=args.get("location"),
            organization=args.get("organization"),
            role=normalize_role(args.get("role"))
        )

        db.session.add(new_user)

        try:
            db.session.commit()
        except Exception as error:
            db.session.rollback()
            current_app.logger.error(f"EcoVision registration error: {error}")
            abort(500, message="Ошибка при создании пользователя")

        access_token = create_access_token(identity=str(new_user.id))
        user_data = serialize_user(new_user)

        return {
            "message": "Пользователь успешно зарегистрирован",
            "access_token": access_token,
            "token": access_token,
            **user_data
        }, 201


class UserLogin(Resource):
    def post(self):
        args = login_parser.parse_args()

        email = args["email"].strip().lower()
        password = args["password"]

        user = User.query.filter_by(email=email).first()

        if not user or not check_password_hash(user.password_hash, password):
            abort(401, message="Неверный email или пароль")

        access_token = create_access_token(identity=str(user.id))
        user_data = serialize_user(user)

        return {
            "message": "Вход выполнен успешно",
            "access_token": access_token,
            "token": access_token,
            **user_data
        }, 200


class UserProfile(Resource):
    @jwt_required()
    def get(self, user_id):
        current_user_id = get_jwt_identity()

        if str(current_user_id) != str(user_id):
            abort(403, message="Нет доступа к чужому профилю")

        user = User.query.get_or_404(user_id)

        return serialize_user(user), 200

    @jwt_required()
    def patch(self, user_id):
        current_user_id = get_jwt_identity()

        if str(current_user_id) != str(user_id):
            abort(403, message="Нельзя редактировать чужой профиль")

        args = update_parser.parse_args()
        user = User.query.get_or_404(user_id)

        if args.get("name") is not None:
            user.name = args["name"].strip()

        if args.get("phone") is not None:
            user.phone = args["phone"].strip()

        if args.get("location") is not None:
            user.location = args["location"].strip()

        if args.get("organization") is not None:
            user.organization = args["organization"].strip()

        try:
            db.session.commit()
        except Exception as error:
            db.session.rollback()
            current_app.logger.error(f"EcoVision profile update error: {error}")
            abort(500, message="Не удалось обновить данные профиля")

        return serialize_user(user), 200


class UserHistory(Resource):
    @jwt_required()
    def get(self, user_id):
        current_user_id = get_jwt_identity()

        if str(current_user_id) != str(user_id):
            abort(403, message="Доступ запрещён: нельзя смотреть чужую историю")

        lang = get_lang()
        user = User.query.get_or_404(user_id)
        base_url = request.host_url.rstrip("/")

        sorted_analyses = sorted(
            user.analyses,
            key=lambda item: item.created_at,
            reverse=True
        )

        results = [
            build_history_item(analysis, lang, base_url)
            for analysis in sorted_analyses
        ]

        return results, 200