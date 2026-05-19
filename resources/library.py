# resources/library.py

from flask import current_app, request
from flask_restful import Resource, reqparse, abort
from flask_jwt_extended import jwt_required, get_jwt_identity

from models import db, User, LibraryItem, UserSavedItem


ALLOWED_CATEGORIES = {
    "waste",
    "trees",
    "gis",
    "drone",
    "ai",
    "reports"
}


DEFAULT_LIBRARY_ITEMS = [
    {
        "title": "Как EcoVision обнаруживает мусор и зоны загрязнения",
        "description": "ИИ-модуль анализирует изображения городской среды и помогает находить мусор, скопления отходов и потенциальные стихийные свалки.",
        "content": (
            "EcoVision использует компьютерное зрение для анализа изображений городской территории. "
            "Система может отмечать объекты, похожие на мусор, отходы или зоны загрязнения. "
            "Результат анализа можно использовать для карты экологических рисков, эко-уведомлений "
            "и последующей проверки городской службой."
        ),
        "category": "waste",
        "tags": "ИИ-распознавание,Мусор,Городской мониторинг",
        "read_time": 4
    },
    {
        "title": "Мониторинг состояния городских деревьев",
        "description": "Пилотный модуль анализирует визуальные признаки стресса, пятнистости и возможных заболеваний у городских деревьев.",
        "content": (
            "В демонстрационной версии EcoVision модуль анализа листьев используется как пилотный инструмент "
            "для проверки состояния городских деревьев. Такой анализ не заменяет специалиста, но помогает "
            "быстрее находить визуальные признаки проблемы и передавать участок на дополнительную проверку."
        ),
        "category": "trees",
        "tags": "Деревья,Зелёные зоны,Пилотный ИИ",
        "read_time": 5
    },
    {
        "title": "ГИС-карта экологических рисков",
        "description": "Карта превращает отдельные результаты ИИ-анализа в понятную систему мониторинга территории.",
        "content": (
            "ГИС-карта помогает видеть не отдельные фотографии, а распределение экологических событий по городу. "
            "На карте можно отображать маркеры, тепловые зоны, эко-уведомления и историю обследований. "
            "Это позволяет понять, где проблемы повторяются и какие районы требуют приоритетного внимания."
        ),
        "category": "gis",
        "tags": "ГИС,Карта,Тепловые зоны",
        "read_time": 3
    },
    {
        "title": "Обследование территорий с помощью дронов",
        "description": "Дроны помогают быстрее обследовать парки, дворы, промышленные зоны и окраины города.",
        "content": (
            "Обследование с помощью дронов позволяет собрать фото, видео и координаты с большой территории. "
            "После этого данные можно отправить на ИИ-анализ и отобразить результаты в панели мониторинга. "
            "Такой сценарий хорошо подходит для городских служб и smart city программ."
        ),
        "category": "drone",
        "tags": "Дроны,Обследование,Умный город",
        "read_time": 4
    },
    {
        "title": "Как работает ИИ-анализ EcoVision",
        "description": "Изображение загружается в систему, модель анализирует визуальные признаки, а результат сохраняется в истории.",
        "content": (
            "Базовый процесс EcoVision состоит из нескольких шагов: загрузка изображения, обработка на backend, "
            "ИИ-анализ, формирование результата и отображение данных во frontend. Для деревьев используется "
            "пилотная модель анализа листьев, а для мусора может использоваться отдельная модель детекции объектов."
        ),
        "category": "ai",
        "tags": "ИИ,Компьютерное зрение,Backend",
        "read_time": 4
    },
    {
        "title": "Экологические отчёты для городских служб",
        "description": "EcoVision может формировать отчёты по районам: количество проблемных зон, типы рисков и рекомендации.",
        "content": (
            "Отчёты делают EcoVision полезным не только как демонстрацию ИИ, но и как инструмент для городских служб. "
            "В отчёте можно показать количество зон загрязнения, проблемных деревьев, уровень риска и динамику изменений."
        ),
        "category": "reports",
        "tags": "Отчёты,Аналитика,Городские службы",
        "read_time": 3
    }
]


def get_lang():
    lang = request.headers.get("Accept-Language", "ru")
    lang = lang.lower()[:2]

    if lang not in ["ru", "en"]:
        return "ru"

    return lang


def normalize_category(category):
    if not category:
        return "reports"

    normalized = str(category).strip().lower()

    if normalized not in ALLOWED_CATEGORIES:
        return "reports"

    return normalized


def normalize_tags(tags):
    if tags is None:
        return ""

    if isinstance(tags, list):
        return ",".join(str(tag).strip() for tag in tags if str(tag).strip())

    return str(tags).strip()


def serialize_library_item(item):
    if not item:
        return None

    tags = []

    if getattr(item, "tags", None):
        tags = [
            tag.strip()
            for tag in item.tags.split(",")
            if tag.strip()
        ]

    read_time = getattr(item, "read_time", None) or 4
    created_at = item.created_at.isoformat() if item.created_at else None

    return {
        "id": item.id,
        "title": item.title,
        "description": item.description,
        "content": item.content,
        "category": getattr(item, "category", None) or "reports",
        "tags": tags,
        "readTime": read_time,
        "read_time": read_time,
        "date": created_at,
        "created_at": created_at
    }


def seed_default_library_if_empty():
    existing_count = LibraryItem.query.count()

    if existing_count > 0:
        return

    for item_data in DEFAULT_LIBRARY_ITEMS:
        item = LibraryItem(
            title=item_data["title"],
            description=item_data["description"],
            content=item_data["content"],
            category=item_data["category"],
            tags=item_data["tags"],
            read_time=item_data["read_time"]
        )
        db.session.add(item)

    db.session.commit()


library_parser = reqparse.RequestParser()
library_parser.add_argument("title", type=str, required=True, help="Заголовок обязателен")
library_parser.add_argument("description", type=str, required=False)
library_parser.add_argument("content", type=str, required=True, help="Контент обязателен")
library_parser.add_argument("category", type=str, required=False)
library_parser.add_argument("tags", type=str, required=False)
library_parser.add_argument("readTime", type=int, required=False)
library_parser.add_argument("read_time", type=int, required=False)


class LibraryList(Resource):
    def get(self):
        """
        Получить все материалы EcoVision.
        Доступно всем без токена.
        """
        try:
            seed_default_library_if_empty()
        except Exception as error:
            db.session.rollback()
            current_app.logger.error(f"EcoVision library seed error: {error}")

        items = (
            LibraryItem.query
            .order_by(LibraryItem.created_at.desc())
            .all()
        )

        return [serialize_library_item(item) for item in items], 200

    @jwt_required()
    def post(self):
        """
        Создать материал.
        Только для администратора.
        """
        current_user_id = get_jwt_identity()
        admin = User.query.get_or_404(current_user_id)

        if admin.role != "admin":
            abort(403, message="Доступ запрещён: только администратор может добавлять материалы")

        args = library_parser.parse_args()

        read_time = args.get("read_time") or args.get("readTime") or 4

        new_item = LibraryItem(
            title=args["title"].strip(),
            description=(args.get("description") or "").strip(),
            content=args["content"].strip(),
            category=normalize_category(args.get("category")),
            tags=normalize_tags(args.get("tags")),
            read_time=read_time
        )

        db.session.add(new_item)

        try:
            db.session.commit()
        except Exception as error:
            db.session.rollback()
            current_app.logger.error(f"EcoVision library create error: {error}")
            abort(500, message="Не удалось сохранить материал в базу знаний")

        return serialize_library_item(new_item), 201


class LibraryDetail(Resource):
    def get(self, item_id):
        """
        Просмотр одного материала.
        Доступно всем.
        """
        item = LibraryItem.query.get_or_404(item_id)
        return serialize_library_item(item), 200

    @jwt_required()
    def patch(self, item_id):
        """
        Обновить материал.
        Только для администратора.
        """
        current_user_id = get_jwt_identity()
        admin = User.query.get_or_404(current_user_id)

        if admin.role != "admin":
            abort(403, message="Доступ запрещён: только администратор может изменять материалы")

        item = LibraryItem.query.get_or_404(item_id)
        data = request.get_json(silent=True) or {}

        if "title" in data:
            item.title = str(data["title"]).strip()

        if "description" in data:
            item.description = str(data["description"]).strip()

        if "content" in data:
            item.content = str(data["content"]).strip()

        if "category" in data:
            item.category = normalize_category(data["category"])

        if "tags" in data:
            item.tags = normalize_tags(data["tags"])

        if "readTime" in data or "read_time" in data:
            item.read_time = int(data.get("read_time") or data.get("readTime") or item.read_time or 4)

        try:
            db.session.commit()
        except Exception as error:
            db.session.rollback()
            current_app.logger.error(f"EcoVision library update error: {error}")
            abort(500, message="Не удалось обновить материал")

        return serialize_library_item(item), 200

    @jwt_required()
    def delete(self, item_id):
        """
        Удалить материал.
        Только для администратора.
        """
        current_user_id = get_jwt_identity()
        admin = User.query.get_or_404(current_user_id)

        if admin.role != "admin":
            abort(403, message="Доступ запрещён: только администратор может удалять материалы")

        item = LibraryItem.query.get_or_404(item_id)

        try:
            db.session.delete(item)
            db.session.commit()
        except Exception as error:
            db.session.rollback()
            current_app.logger.error(f"EcoVision library delete error: {error}")
            abort(500, message="Не удалось удалить материал")

        return {
            "message": "Материал удалён"
        }, 200


class SaveToFavorites(Resource):
    @jwt_required()
    def post(self, user_id, item_id):
        """
        Добавить материал в избранное.
        """
        current_user_id = get_jwt_identity()

        if str(current_user_id) != str(user_id):
            abort(403, message="Нельзя изменять чужое избранное")

        LibraryItem.query.get_or_404(item_id)

        existing = UserSavedItem.query.filter_by(
            user_id=user_id,
            library_item_id=item_id
        ).first()

        if existing:
            return {
                "message": "Материал уже сохранён"
            }, 400

        saved_item = UserSavedItem(
            user_id=user_id,
            library_item_id=item_id
        )

        db.session.add(saved_item)

        try:
            db.session.commit()
        except Exception as error:
            db.session.rollback()
            current_app.logger.error(f"EcoVision save favorite error: {error}")
            abort(500, message="Ошибка при сохранении материала")

        return {
            "message": "Материал сохранён в профиль",
            "saved_item": saved_item.to_dict() if hasattr(saved_item, "to_dict") else {
                "id": saved_item.id,
                "user_id": saved_item.user_id,
                "library_item_id": saved_item.library_item_id
            }
        }, 201

    @jwt_required()
    def delete(self, user_id, item_id):
        """
        Удалить материал из избранного.
        """
        current_user_id = get_jwt_identity()

        if str(current_user_id) != str(user_id):
            abort(403, message="Нельзя изменять чужое избранное")

        saved_item = UserSavedItem.query.filter_by(
            user_id=user_id,
            library_item_id=item_id
        ).first_or_404()

        try:
            db.session.delete(saved_item)
            db.session.commit()
        except Exception as error:
            db.session.rollback()
            current_app.logger.error(f"EcoVision delete favorite error: {error}")
            abort(500, message="Ошибка при удалении из избранного")

        return {
            "message": "Материал удалён из избранного"
        }, 200


class UserFavorites(Resource):
    @jwt_required()
    def get(self, user_id):
        """
        Список избранных материалов пользователя.
        """
        current_user_id = get_jwt_identity()

        if str(current_user_id) != str(user_id):
            abort(403, message="Доступ запрещён к чужому избранному")

        saved_items = (
            UserSavedItem.query
            .filter_by(user_id=user_id)
            .order_by(UserSavedItem.saved_at.desc())
            .all()
        )

        materials = [
            serialize_library_item(saved.library_item)
            for saved in saved_items
            if saved.library_item
        ]

        return materials, 200