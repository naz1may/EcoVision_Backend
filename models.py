# models.py

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


# =========================================================
# 1. USER
# =========================================================

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(40), default="user")  # user / admin / eco_service / municipality

    phone = db.Column(db.String(40), nullable=True)
    location = db.Column(db.String(255), nullable=True)
    organization = db.Column(db.String(255), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    analyses = db.relationship(
        "Analysis",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )

    service_requests = db.relationship(
        "ServiceRequest",
        backref="user",
        lazy=True
    )

    saved_items = db.relationship(
        "UserSavedItem",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.id,
            "email": self.email,
            "name": self.name,
            "role": self.role,
            "phone": self.phone,
            "location": self.location,
            "organization": self.organization,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "analyses_count": len(self.analyses or []),
            "services_count": len(self.service_requests or []),
            "requests_count": len(self.service_requests or [])
        }


# =========================================================
# 2. ANALYSIS SESSION
# =========================================================

class Analysis(db.Model):
    __tablename__ = "analyses"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    # EcoVision mode:
    # tree  -> анализ городского дерева
    # waste -> анализ мусора / загрязнения
    mode = db.Column(db.String(40), default="tree")

    status = db.Column(db.String(30), default="processing")  # processing / completed / failed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    images = db.relationship(
        "AnalysisImage",
        backref="analysis",
        lazy=True,
        cascade="all, delete-orphan"
    )

    result = db.relationship(
        "AnalysisResult",
        backref="analysis",
        uselist=False,
        cascade="all, delete-orphan"
    )

    reports = db.relationship(
        "Report",
        backref="analysis",
        lazy=True,
        cascade="all, delete-orphan"
    )

    def to_dict(self):
        image = self.images[0] if self.images else None

        return {
            "id": self.id,
            "user_id": self.user_id,
            "mode": self.mode,
            "type": self.mode,
            "status": self.status,
            "image_url": image.image_url if image else None,
            "result": self.result.to_dict() if self.result else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


# =========================================================
# 3. ANALYSIS IMAGE
# =========================================================

class AnalysisImage(db.Model):
    __tablename__ = "analysis_images"

    id = db.Column(db.Integer, primary_key=True)

    analysis_id = db.Column(db.Integer, db.ForeignKey("analyses.id"), nullable=False)

    image_url = db.Column(db.String(500), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "analysis_id": self.analysis_id,
            "image_url": self.image_url,
            "uploaded_at": self.uploaded_at.isoformat() if self.uploaded_at else None
        }


# =========================================================
# 4. AI ANALYSIS RESULT
# =========================================================

class AnalysisResult(db.Model):
    __tablename__ = "analysis_results"

    id = db.Column(db.Integer, primary_key=True)

    analysis_id = db.Column(db.Integer, db.ForeignKey("analyses.id"), nullable=False)

    # Общий тип анализа
    analysis_type = db.Column(db.String(40), default="tree")  # tree / waste

    # Старые поля оставляем для совместимости
    visual_status = db.Column(db.String(80))
    label = db.Column(db.String(160))
    confidence = db.Column(db.Float)
    symptom_description = db.Column(db.String(800))
    recommendation = db.Column(db.Text)

    # Новые поля EcoVision
    display_label = db.Column(db.String(255))
    risk_level = db.Column(db.String(40), default="medium")  # low / medium / high
    objects_count = db.Column(db.Integer, default=1)

    # На будущее: JSON-ответ модели YOLO/OpenCV можно хранить как строку
    raw_response = db.Column(db.Text, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "analysis_id": self.analysis_id,
            "analysis_type": self.analysis_type,
            "type": self.analysis_type,
            "visual_status": self.visual_status,
            "label": self.label,
            "displayLabel": self.display_label or self.label,
            "display_label": self.display_label or self.label,
            "confidence": self.confidence,
            "riskLevel": self.risk_level,
            "risk_level": self.risk_level,
            "objectsCount": self.objects_count,
            "objects_count": self.objects_count,
            "description": self.symptom_description,
            "symptom_description": self.symptom_description,
            "recommendation": self.recommendation,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


# =========================================================
# 5. REPORT
# =========================================================

class Report(db.Model):
    __tablename__ = "reports"

    id = db.Column(db.Integer, primary_key=True)

    analysis_id = db.Column(db.Integer, db.ForeignKey("analyses.id"), nullable=False)

    title = db.Column(db.String(255), nullable=True)
    district = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(40), default="generated")

    report_url = db.Column(db.String(500), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "analysis_id": self.analysis_id,
            "title": self.title,
            "district": self.district,
            "status": self.status,
            "report_url": self.report_url,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


# =========================================================
# 6. SERVICE REQUEST
# =========================================================

class ServiceRequest(db.Model):
    __tablename__ = "service_requests"

    id = db.Column(db.Integer, primary_key=True)

    # nullable=True нужен для публичных заявок без авторизации
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    # Старые поля оставляем для совместимости
    phone = db.Column(db.String(40), nullable=True)
    location = db.Column(db.String(255), nullable=True)
    plants_description = db.Column(db.Text, nullable=True)

    # Новые поля EcoVision
    email = db.Column(db.String(120), nullable=True)
    organization = db.Column(db.String(255), nullable=True)
    contact_name = db.Column(db.String(120), nullable=True)

    request_type = db.Column(db.String(80), default="environmental_inspection")

    territory_type = db.Column(db.String(120), nullable=True)
    district = db.Column(db.String(255), nullable=True)
    address = db.Column(db.String(500), nullable=True)
    area_size = db.Column(db.String(120), nullable=True)
    preferred_date = db.Column(db.String(80), nullable=True)

    package_type = db.Column(db.String(80), nullable=True)
    goals_json = db.Column(db.Text, nullable=True)

    comment = db.Column(db.Text, nullable=True)

    status = db.Column(db.String(30), default="pending")  # pending / approved / rejected / in_progress / completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "request_id": f"ECO-{self.id}",
            "user_id": self.user_id,
            "phone": self.phone,
            "email": self.email,
            "location": self.location,
            "district": self.district,
            "address": self.address,
            "organization": self.organization,
            "contact_name": self.contact_name,
            "request_type": self.request_type,
            "territory_type": self.territory_type,
            "area_size": self.area_size,
            "preferred_date": self.preferred_date,
            "package_type": self.package_type,
            "goals": self.goals_json,
            "comment": self.comment or self.plants_description,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


# =========================================================
# 7. LIBRARY / ECO MATERIALS
# =========================================================

class LibraryItem(db.Model):
    __tablename__ = "library_items"

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.String(800))
    content = db.Column(db.Text)

    category = db.Column(db.String(80), default="reports")  # waste / trees / gis / drone / ai / reports
    tags = db.Column(db.String(500), nullable=True)
    read_time = db.Column(db.Integer, default=4)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    saved_by = db.relationship(
        "UserSavedItem",
        backref="library_item",
        lazy=True,
        cascade="all, delete-orphan"
    )

    def to_dict(self):
        tags_list = []

        if self.tags:
            tags_list = [tag.strip() for tag in self.tags.split(",") if tag.strip()]

        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "content": self.content,
            "category": self.category,
            "tags": tags_list,
            "readTime": self.read_time,
            "read_time": self.read_time,
            "date": self.created_at.isoformat() if self.created_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


# =========================================================
# 8. FAVORITES
# =========================================================

class UserSavedItem(db.Model):
    __tablename__ = "user_saved_items"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    library_item_id = db.Column(db.Integer, db.ForeignKey("library_items.id"), nullable=False)

    saved_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "library_item_id": self.library_item_id,
            "saved_at": self.saved_at.isoformat() if self.saved_at else None
        }