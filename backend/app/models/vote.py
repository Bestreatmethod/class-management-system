from app.extensions import db
from app.utils.time import utcnow


class Vote(db.Model):
    __tablename__ = "votes"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    creator_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    is_anonymous = db.Column(db.Boolean, default=False)
    is_multiple = db.Column(db.Boolean, default=False)
    max_choices = db.Column(db.Integer, default=1)
    deadline = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.Enum("open", "closed"), default="open", nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)

    creator = db.relationship("User", foreign_keys=[creator_id])
    options = db.relationship(
        "VoteOption", backref="vote", cascade="all, delete-orphan", lazy="dynamic"
    )

    def to_dict(self, with_options=False):
        total_voters = (
            db.session.query(VoteRecord.user_id)
            .filter_by(vote_id=self.id)
            .distinct()
            .count()
        )
        d = {
            "id": self.id,
            "creator_id": self.creator_id,
            "creator_name": self.creator.name if self.creator else None,
            "title": self.title,
            "description": self.description,
            "is_anonymous": self.is_anonymous,
            "is_multiple": self.is_multiple,
            "max_choices": self.max_choices,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "status": self.status,
            "total_voters": total_voters,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if with_options:
            d["options"] = [o.to_dict() for o in self.options.all()]
        return d


class VoteOption(db.Model):
    __tablename__ = "vote_options"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    vote_id = db.Column(db.Integer, db.ForeignKey("votes.id"), nullable=False)
    option_text = db.Column(db.String(200), nullable=False)
    sort_order = db.Column(db.Integer, default=0)

    def to_dict(self):
        return {
            "id": self.id,
            "vote_id": self.vote_id,
            "option_text": self.option_text,
            "sort_order": self.sort_order,
        }


class VoteRecord(db.Model):
    __tablename__ = "vote_records"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    vote_id = db.Column(db.Integer, db.ForeignKey("votes.id"), nullable=False)
    option_id = db.Column(db.Integer, db.ForeignKey("vote_options.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)

    __table_args__ = (
        # 防重复投同一项
        db.UniqueConstraint("vote_id", "user_id", "option_id", name="uq_vote_record"),
    )
