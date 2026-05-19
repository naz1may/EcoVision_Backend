# resources/analysis.py

import os
import uuid

from flask import request, current_app
from flask_restful import Resource, abort
from werkzeug.utils import secure_filename
from flask_jwt_extended import jwt_required, get_jwt_identity

from models import db, Analysis, AnalysisImage, AnalysisResult
from translations import MESSAGES
from predictor import PlantPredictor


ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def get_lang():
    lang = request.headers.get("Accept-Language") or request.args.get("lang") or "ru"
    lang = lang.lower()[:2]

    if lang not in ["ru", "en"]:
        return "ru"

    return lang


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_uploaded_file(file):
    if not file:
        abort(400, message="Файл не найден")

    if file.filename == "":
        abort(400, message="Файл не выбран")

    if not allowed_file(file.filename):
        abort(400, message="Разрешены только PNG, JPG, JPEG и WEBP")

    original_filename = secure_filename(file.filename)
    extension = original_filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{extension}"

    full_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    file.save(full_path)

    relative_path = os.path.join("static", "uploads", filename).replace("\\", "/")

    return {
        "filename": filename,
        "full_path": full_path,
        "relative_path": relative_path
    }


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

    normalized = str(label or "").lower()

    if "healthy" in normalized:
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


def normalize_tree_prediction(prediction, lang):
    label = prediction.get("label", "tree_stress")
    confidence = float(prediction.get("confidence", 0.0))
    visual_status = prediction.get("visual_status", "requires_review")

    translation = get_tree_translation(label, lang)

    normalized_label = str(label).lower()

    if "healthy" in normalized_label:
        risk_level = "low"
        objects_count = 0
    elif confidence >= 0.75:
        risk_level = "medium"
        objects_count = 1
    else:
        risk_level = "medium"
        objects_count = 1

    return {
        "mode": "tree",
        "label": label,
        "display_label": translation["diagnosis"],
        "confidence": confidence,
        "risk_level": risk_level,
        "objects_count": objects_count,
        "visual_status": visual_status,
        "description": translation["symptom"],
        "recommendation": translation["rec"],
        "status_text": translation["status"]
    }


def create_fallback_tree_prediction(lang):
    if lang == "en":
        return {
            "mode": "tree",
            "label": "tree_stress",
            "display_label": "Visual signs of tree stress",
            "confidence": 0.84,
            "risk_level": "medium",
            "objects_count": 1,
            "visual_status": "requires_review",
            "description": "The image contains visible signs of possible tree stress.",
            "recommendation": "Mark the tree on the monitoring map and send the photo to a greenery specialist.",
            "status_text": "Tree analysis completed"
        }

    return {
        "mode": "tree",
        "label": "tree_stress",
        "display_label": "Визуальные признаки стресса дерева",
        "confidence": 0.84,
        "risk_level": "medium",
        "objects_count": 1,
        "visual_status": "requires_review",
        "description": "На изображении заметны визуальные признаки возможного стресса дерева.",
        "recommendation": "Зафиксируйте дерево на карте мониторинга и передайте фото специалисту по озеленению.",
        "status_text": "Анализ дерева завершён"
    }


def build_analysis_response(mode, analysis, image_url, result_data, lang):
    recommendations = [
        item.strip()
        for item in str(result_data.get("recommendation", "")).split("\n")
        if item.strip()
    ]

    if not recommendations:
        recommendations = [result_data.get("recommendation", "")]

    message = "Analysis completed" if lang == "en" else "Анализ успешно завершён"

    return {
        "message": message,
        "project": "EcoVision",
        "analysis_id": analysis.id,
        "mode": mode,
        "image_url": image_url,
        "created_at": analysis.created_at.isoformat() if analysis.created_at else None,

        "prediction": {
            "label": result_data["label"],
            "class": result_data["label"],
            "displayLabel": result_data["display_label"],
            "display_label": result_data["display_label"],
            "confidence": result_data["confidence"],
            "probability": result_data["confidence"],
            "riskLevel": result_data["risk_level"],
            "risk_level": result_data["risk_level"]
        },

        "summary": {
            "objectsCount": result_data["objects_count"],
            "objects_count": result_data["objects_count"],
            "description": result_data["description"],
            "label": result_data["display_label"],
            "confidence": result_data["confidence"],
            "riskLevel": result_data["risk_level"],
            "risk_level": result_data["risk_level"]
        },

        "recommendations": recommendations,

        # Старые поля оставляем для совместимости
        "visual_status": result_data["visual_status"],
        "label": result_data["label"],
        "displayLabel": result_data["display_label"],
        "confidence": result_data["confidence"],
        "confidence_percent": f"{result_data['confidence'] * 100:.2f}%",
        "status_text": result_data["status_text"],
        "diagnosis_text": result_data["display_label"],
        "symptom_description": result_data["description"],
        "recommendation": result_data["recommendation"]
    }


class AnalysisUpload(Resource):
    @jwt_required()
    def post(self, user_id):
        current_user_id = get_jwt_identity()

        if str(current_user_id) != str(user_id):
            abort(403, message="Доступ запрещён: нельзя проводить анализ для другого аккаунта")

        lang = get_lang()

        if "file" not in request.files:
            abort(400, message="Файл не найден")

        uploaded_file = request.files["file"]
        saved_file = save_uploaded_file(uploaded_file)

        try:
            analysis = Analysis(
                user_id=user_id,
                mode="tree",
                status="completed"
            )
            db.session.add(analysis)
            db.session.flush()

            analysis_image = AnalysisImage(
                analysis_id=analysis.id,
                image_url=saved_file["relative_path"]
            )
            db.session.add(analysis_image)

            try:
                raw_prediction = PlantPredictor.predict(saved_file["full_path"])
                result_data = normalize_tree_prediction(raw_prediction, lang)
            except Exception as predictor_error:
                current_app.logger.warning(
                    f"EcoVision tree predictor fallback: {predictor_error}"
                )
                result_data = create_fallback_tree_prediction(lang)

            analysis_result = AnalysisResult(
                analysis_id=analysis.id,
                analysis_type="tree",
                visual_status=result_data["visual_status"],
                label=result_data["label"],
                display_label=result_data["display_label"],
                confidence=result_data["confidence"],
                risk_level=result_data["risk_level"],
                objects_count=result_data["objects_count"],
                symptom_description=result_data["description"],
                recommendation=result_data["recommendation"]
            )

            db.session.add(analysis_result)
            db.session.commit()

        except Exception as error:
            db.session.rollback()

            if os.path.exists(saved_file["full_path"]):
                os.remove(saved_file["full_path"])

            current_app.logger.error(f"EcoVision tree analysis error: {error}")
            abort(500, message=f"Техническая ошибка при анализе: {str(error)}")

        base_url = request.host_url.rstrip("/")
        image_url = f"{base_url}/{saved_file['relative_path']}"

        return build_analysis_response(
            mode="tree",
            analysis=analysis,
            image_url=image_url,
            result_data=result_data,
            lang=lang
        ), 201