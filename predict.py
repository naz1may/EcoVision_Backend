#!/usr/bin/env python3
"""
EcoVision Tree Health AI

This module uses the existing apple leaf disease model as an MVP for
ornamental apple trees and visually similar urban trees.

Important:
- It does not replace professional tree inspection.
- It detects visual leaf symptoms only.
- It is positioned as a pilot module for urban greenery monitoring.
"""

import os

os.environ["NNPACK_DISABLE"] = "1"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["PYTHONWARNINGS"] = "ignore"

import warnings
warnings.filterwarnings("ignore")

import json
import sys

import torch
import torch.nn as nn
from torchvision import transforms, models
from PIL import Image


MODEL_PATH = os.getenv("TREE_MODEL_PATH", "apple_disease_model.pth")
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
IMG_SIZE = 224


TREE_PATTERN_LABELS = {
    "healthy": "healthy",
    "scab": "scab",
    "rust": "rust",
    "powdery_mildew": "powdery_mildew",
    "frog_eye_leaf_spot": "frog_eye_leaf_spot",
    "scab_frog_eye_leaf_spot": "scab frog_eye_leaf_spot",
    "scab_frog_eye_leaf_spot_complex": "scab frog_eye_leaf_spot complex",
    "rust_frog_eye_leaf_spot": "rust frog_eye_leaf_spot",
    "rust_complex": "rust complex",
    "frog_eye_leaf_spot_complex": "frog_eye_leaf_spot complex",
    "powdery_mildew_complex": "powdery_mildew complex",
    "complex": "complex"
}


transform = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(
        [0.485, 0.456, 0.406],
        [0.229, 0.224, 0.225]
    )
])


def normalize_class_name(class_name):
    return str(class_name).lower().replace(" ", "_").replace("-", "_")


def load_model(model_path=MODEL_PATH):
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Tree AI model not found: {model_path}")

    checkpoint = torch.load(model_path, map_location=DEVICE, weights_only=False)

    class_names = checkpoint.get("class_names", [])

    if not class_names:
        raise ValueError("Model checkpoint does not contain class_names")

    num_classes = len(class_names)

    model = models.mobilenet_v2()
    model.classifier[1] = nn.Linear(
        model.classifier[1].in_features,
        num_classes
    )

    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(DEVICE)
    model.eval()

    return model, class_names


def predict_single_image(image_path, model, class_names):
    try:
        image = Image.open(image_path).convert("RGB")
    except Exception as error:
        return {
            "mode": "tree",
            "label": "unknown",
            "display_label": "Image reading error",
            "confidence": 0.0,
            "visual_status": "error",
            "risk_level": "medium",
            "objects_count": 0,
            "error": str(error)
        }

    image_tensor = transform(image).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        outputs = model(image_tensor)
        probabilities = torch.nn.functional.softmax(outputs[0], dim=0)

    confidence, class_idx = torch.max(probabilities, 0)

    predicted_class = class_names[class_idx.item()]
    confidence_value = round(float(confidence.item()), 4)

    normalized_class = normalize_class_name(predicted_class)
    pattern_label = TREE_PATTERN_LABELS.get(normalized_class, normalized_class)

    is_healthy = pattern_label == "healthy"

    visual_status = "healthy" if is_healthy else "requires_review"
    risk_level = "low" if is_healthy else "medium"
    objects_count = 0 if is_healthy else 1

    return {
        "mode": "tree",
        "model": "ornamental_apple_tree_pilot",
        "label": pattern_label,
        "raw_class": predicted_class,
        "confidence": confidence_value,
        "visual_status": visual_status,
        "risk_level": risk_level,
        "objects_count": objects_count,
        "target": "ornamental apple trees and similar urban trees",
        "disclaimer": "Pilot visual analysis only. Specialist inspection is recommended for final decisions."
    }


def analyze(images_dir="./images_for_analysis", model_path=MODEL_PATH):
    model, class_names = load_model(model_path)

    valid_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}

    if not os.path.exists(images_dir):
        return {
            "error": f"Directory not found: {images_dir}"
        }

    image_files = [
        filename
        for filename in os.listdir(images_dir)
        if os.path.splitext(filename.lower())[1] in valid_extensions
    ]

    if not image_files:
        return {
            "error": f"No images found in {images_dir}"
        }

    results = []

    for filename in image_files:
        image_path = os.path.join(images_dir, filename)
        prediction = predict_single_image(image_path, model, class_names)

        results.append({
            "filename": filename,
            **prediction
        })

    return results


def predict_image(image_path, model_path=MODEL_PATH):
    model, class_names = load_model(model_path)
    return predict_single_image(image_path, model, class_names)


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print("""
EcoVision Tree Health AI

Usage:
  python predict.py
  python predict.py ./images_for_analysis
  python predict.py --single ./path/to/image.jpg

Purpose:
  Pilot visual analysis for ornamental apple trees and similar urban trees.

Output:
  JSON prediction with label, confidence, visual_status, risk_level.
""")
        return

    if "--single" in sys.argv:
        try:
            image_path = sys.argv[sys.argv.index("--single") + 1]
        except IndexError:
            print(json.dumps({"error": "Image path is required after --single"}, indent=2))
            return

        result = predict_image(image_path)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    images_dir = "./images_for_analysis"

    if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        images_dir = sys.argv[1]

    results = analyze(images_dir)
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()