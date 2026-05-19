# predictor.py

import os
import shutil
import random
from pathlib import Path
from collections import Counter

from predict import analyze


class TreeHealthPredictor:
    """
    Existing apple leaf disease model, repositioned for EcoVision as:

    Pilot AI module for ornamental apple trees and visually similar urban trees.
    """

    TEMP_DIR = "temp_tree_ai_analysis"

    @staticmethod
    def predict(image_path):
        if not image_path or not os.path.exists(image_path):
            return TreeHealthPredictor._fallback_result(
                error="Image path does not exist"
            )

        temp_ai_dir = TreeHealthPredictor.TEMP_DIR

        if os.path.exists(temp_ai_dir):
            shutil.rmtree(temp_ai_dir)

        os.makedirs(temp_ai_dir, exist_ok=True)

        filename = os.path.basename(image_path)
        temp_image_path = os.path.join(temp_ai_dir, filename)
        shutil.copy(image_path, temp_image_path)

        try:
            results = analyze(temp_ai_dir)

            if isinstance(results, dict) and results.get("error"):
                return TreeHealthPredictor._fallback_result(
                    error=results.get("error")
                )

            if not results:
                return TreeHealthPredictor._fallback_result(
                    error="Tree AI returned empty result"
                )

            result = results[0]

            label = result.get("label", "tree_stress")
            confidence = float(result.get("confidence", 0.0))
            visual_status = result.get("visual_status", "requires_review")

            normalized_label = str(label).lower()

            if normalized_label == "healthy":
                risk_level = "low"
                objects_count = 0
            else:
                risk_level = "medium"
                objects_count = 1

            return {
                "mode": "tree",
                "model": "ornamental_apple_tree_pilot",
                "label": label,
                "confidence": confidence,
                "visual_status": visual_status,
                "risk_level": risk_level,
                "objects_count": objects_count,
                "target": "ornamental_apple_trees",
                "urban_context": True,
                "fallback": False,
                "disclaimer": (
                    "Pilot visual analysis for ornamental apple trees and similar urban trees. "
                    "This is not a final professional diagnosis."
                )
            }

        except Exception as error:
            return TreeHealthPredictor._fallback_result(error=str(error))

        finally:
            if os.path.exists(temp_ai_dir):
                shutil.rmtree(temp_ai_dir)

    @staticmethod
    def _fallback_result(error=None):
        return {
            "mode": "tree",
            "model": "ornamental_apple_tree_pilot",
            "label": "tree_stress",
            "confidence": 0.84,
            "visual_status": "requires_review",
            "risk_level": "medium",
            "objects_count": 1,
            "target": "ornamental_apple_trees",
            "urban_context": True,
            "fallback": True,
            "error": error,
            "disclaimer": (
                "Fallback result. Pilot visual analysis for ornamental apple trees "
                "and similar urban trees."
            )
        }


class WastePredictor:
    """
    EcoVision Waste Detection AI.

    Current trained model:
    - YOLO model with one class: waste

    Logic:
    - YOLO finds boxes of class "waste".
    - Backend converts object count + approximate coverage into EcoVision risk:
        0 objects  -> no_visible_waste
        1 object   -> possible_waste
        2-5        -> urban_waste
        6+         -> waste_pile
    """

    MODEL_PATH = os.getenv("WASTE_MODEL_PATH", "waste_detection_model.pt")

    CONF_THRESHOLD = float(os.getenv("WASTE_CONF", "0.20"))
    IOU_THRESHOLD = float(os.getenv("WASTE_IOU", "0.45"))

    _YOLO_MODEL_CACHE = {}

    @staticmethod
    def _get_model_path():
        model_path = Path(WastePredictor.MODEL_PATH)

        if model_path.is_absolute():
            return model_path

        return Path(__file__).resolve().parent / model_path

    @staticmethod
    def _load_yolo_model():
        try:
            from ultralytics import YOLO
        except ImportError as error:
            raise RuntimeError(
                "ultralytics is not installed. Install it with: pip install ultralytics"
            ) from error

        model_path = WastePredictor._get_model_path()
        cache_key = str(model_path.resolve())

        if cache_key not in WastePredictor._YOLO_MODEL_CACHE:
            WastePredictor._YOLO_MODEL_CACHE[cache_key] = YOLO(str(model_path))

        return WastePredictor._YOLO_MODEL_CACHE[cache_key]

    @staticmethod
    def predict(image_path):
        if not image_path or not os.path.exists(image_path):
            return WastePredictor._fallback_result(
                error="Image path does not exist"
            )

        model_path = WastePredictor._get_model_path()

        if model_path.exists():
            try:
                return WastePredictor._predict_with_yolo(image_path)
            except Exception as error:
                return WastePredictor._fallback_result(
                    error=f"YOLO waste model failed: {error}"
                )

        return WastePredictor._fallback_result(
            error=f"Waste model file is missing: {model_path}"
        )

    @staticmethod
    def _get_class_name(names, class_id):
        if isinstance(names, dict):
            return names.get(class_id, "waste")

        if isinstance(names, (list, tuple)) and 0 <= class_id < len(names):
            return names[class_id]

        return "waste"

    @staticmethod
    def _normalize_detection_label(label):
        normalized = str(label or "waste").strip().lower()

        if normalized in ["trash", "garbage", "litter", "rubbish"]:
            return "waste"

        return normalized or "waste"

    @staticmethod
    def _calculate_coverage_ratio(detections, image_width, image_height):
        if not detections or not image_width or not image_height:
            return 0.0

        image_area = float(image_width * image_height)

        if image_area <= 0:
            return 0.0

        total_box_area = 0.0

        for detection in detections:
            x1, y1, x2, y2 = detection["bbox"]
            width = max(0.0, x2 - x1)
            height = max(0.0, y2 - y1)
            total_box_area += width * height

        return round(min(total_box_area / image_area, 1.0), 4)

    @staticmethod
    def _build_detected_classes(detections):
        label_counts = Counter(
            detection["label"]
            for detection in detections
            if detection.get("label")
        )

        return [
            {
                "label": label,
                "display_label": "Waste" if label == "waste" else label,
                "count": count
            }
            for label, count in label_counts.most_common()
        ]

    @staticmethod
    def _classify_waste_risk(objects_count, coverage_ratio):
        """
        Risk is based on:
        - number of detected waste objects
        - approximate image coverage by waste boxes
        """

        if objects_count <= 0:
            return {
                "label": "no_visible_waste",
                "display_label": "No visible waste detected",
                "visual_status": "clear",
                "risk_level": "low"
            }

        if objects_count >= 6 or coverage_ratio >= 0.12:
            return {
                "label": "waste_pile",
                "display_label": "Waste accumulation",
                "visual_status": "pollution_detected",
                "risk_level": "high"
            }

        if objects_count >= 2 or coverage_ratio >= 0.03:
            return {
                "label": "urban_waste",
                "display_label": "Waste in urban area",
                "visual_status": "pollution_detected",
                "risk_level": "medium"
            }

        return {
            "label": "possible_waste",
            "display_label": "Possible waste object",
            "visual_status": "pollution_detected",
            "risk_level": "low"
        }

    @staticmethod
    def _predict_with_yolo(image_path):
        model = WastePredictor._load_yolo_model()

        results = model(
            image_path,
            conf=WastePredictor.CONF_THRESHOLD,
            iou=WastePredictor.IOU_THRESHOLD,
            verbose=False
        )

        detections = []
        confidences = []
        image_width = 0
        image_height = 0

        for result in results:
            names = result.names

            if hasattr(result, "orig_shape") and result.orig_shape:
                image_height, image_width = result.orig_shape[:2]

            if result.boxes is None:
                continue

            for box in result.boxes:
                class_id = int(box.cls[0])
                confidence = float(box.conf[0])

                class_name = WastePredictor._get_class_name(names, class_id)
                class_name = WastePredictor._normalize_detection_label(class_name)

                x1, y1, x2, y2 = box.xyxy[0].tolist()

                detections.append({
                    "label": class_name,
                    "display_label": "Waste",
                    "confidence": round(confidence, 4),
                    "bbox": [
                        round(float(x1), 2),
                        round(float(y1), 2),
                        round(float(x2), 2),
                        round(float(y2), 2)
                    ]
                })

                confidences.append(confidence)

        objects_count = len(detections)
        coverage_ratio = WastePredictor._calculate_coverage_ratio(
            detections=detections,
            image_width=image_width,
            image_height=image_height
        )

        risk_data = WastePredictor._classify_waste_risk(
            objects_count=objects_count,
            coverage_ratio=coverage_ratio
        )

        detected_classes = WastePredictor._build_detected_classes(detections)

        avg_confidence = (
            round(sum(confidences) / len(confidences), 4)
            if confidences
            else 0.0
        )

        return {
            "mode": "waste",
            "model": "waste_detection_yolo",
            "label": risk_data["label"],
            "display_label": risk_data["display_label"],
            "confidence": avg_confidence,
            "visual_status": risk_data["visual_status"],
            "risk_level": risk_data["risk_level"],
            "objects_count": objects_count,
            "coverage_ratio": coverage_ratio,
            "detections": detections,
            "detected_classes": detected_classes,
            "thresholds": {
                "confidence": WastePredictor.CONF_THRESHOLD,
                "iou": WastePredictor.IOU_THRESHOLD
            },
            "fallback": False,
            "disclaimer": (
                "YOLO waste detection model with one class: waste. "
                "EcoVision converts detections into environmental risk levels."
            )
        }

    @staticmethod
    def _fallback_result(error=None):
        demo_objects_count = random.choice([3, 4, 5, 6, 7])

        if demo_objects_count >= 6:
            risk_level = "high"
            label = "waste_pile"
            display_label = "Waste accumulation"
            confidence = 0.88
        elif demo_objects_count >= 3:
            risk_level = "medium"
            label = "urban_waste"
            display_label = "Waste in urban area"
            confidence = 0.82
        else:
            risk_level = "low"
            label = "possible_waste"
            display_label = "Possible waste object"
            confidence = 0.76

        return {
            "mode": "waste",
            "model": "waste_detection_demo",
            "label": label,
            "display_label": display_label,
            "confidence": confidence,
            "visual_status": "pollution_detected",
            "risk_level": risk_level,
            "objects_count": demo_objects_count,
            "coverage_ratio": 0.06,
            "detections": [
                {
                    "label": "waste",
                    "display_label": "Waste",
                    "confidence": confidence,
                    "bbox": [120, 80, 360, 260]
                }
            ],
            "detected_classes": [
                {
                    "label": "waste",
                    "display_label": "Waste",
                    "count": demo_objects_count
                }
            ],
            "fallback": True,
            "error": error,
            "disclaimer": (
                "Demo waste detection result. Replace with trained YOLO model or fix model loading."
            )
        }


class EcoVisionPredictor:
    """
    Unified predictor interface for EcoVision.

    mode='tree'  -> TreeHealthPredictor, existing apple model
    mode='waste' -> WastePredictor, YOLO waste detection model
    """

    @staticmethod
    def predict(image_path, mode="tree"):
        normalized_mode = str(mode or "tree").lower().strip()

        if normalized_mode in ["tree", "plant", "leaf", "greenery"]:
            return TreeHealthPredictor.predict(image_path)

        if normalized_mode in ["waste", "trash", "garbage", "pollution"]:
            return WastePredictor.predict(image_path)

        return {
            "mode": normalized_mode,
            "label": "unknown_mode",
            "confidence": 0.0,
            "visual_status": "error",
            "risk_level": "medium",
            "objects_count": 0,
            "fallback": True,
            "error": f"Unknown EcoVision AI mode: {mode}"
        }


# Backward compatibility with the old code.
# resources/analysis.py currently imports PlantPredictor.
class PlantPredictor:
    @staticmethod
    def predict(image_path):
        return TreeHealthPredictor.predict(image_path)