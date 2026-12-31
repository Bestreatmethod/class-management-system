from app.extensions import db
from app.models.user import User
from app.utils.time import utcnow


class Activity(db.Model):
    __tablename__ = "activities"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    creator_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(200))
    start_time = db.Column(db.DateTime, nullable=True)
    end_time = db.Column(db.DateTime, nullable=True)
    max_participants = db.Column(db.Integer, nullable=True, comment="空为不限")
    status = db.Column(
        db.Enum("open", "cancelled", "finished"), default="open", nullable=False
    )
    created_at = db.Column(db.DateTime, default=utcnow)

    creator = db.relationship("User", foreign_keys=[creator_id])
    signups = db.relationship(
        "ActivitySignup", backref="activity", cascade="all, delete-orphan", lazy="dynamic"
    )

    def to_dict(self, user_id=None):
        creator = db.session.get(User, self.creator_id)
        d = {
            "id": self.id,
            "creator_id": self.creator_id,
            "creator_name": creator.name if creator else None,
            "title": self.title,
            "description": self.description,
            "location": self.location,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "max_participants": self.max_participants,
            "status": self.status,
            "signup_count": self.signups.count(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if user_id is not None:
            d["signed_up"] = (
                ActivitySignup.query.filter_by(
                    activity_id=self.id, user_id=user_id
                ).first()
                is not None
            )
        return d


class ActivitySignup(db.Model):
    __tablename__ = "activity_signups"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    activity_id = db.Column(db.Integer, db.ForeignKey("activities.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)

    __table_args__ = (
        db.UniqueConstraint("activity_id", "user_id", name="uq_activity_signup"),
    )
