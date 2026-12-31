from app.extensions import db
from app.utils.time import utcnow


class LeaveRequest(db.Model):
    __tablename__ = "leave_requests"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    applicant_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    type = db.Column(db.String(20), default="事假", comment="事假/病假/其他")
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    reason = db.Column(db.Text)
    attachment_path = db.Column(db.String(500))
    status = db.Column(
        db.Enum("pending", "approved", "rejected", "cancelled"),
        default="pending", nullable=False,
    )
    approver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    approve_comment = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)

    applicant = db.relationship("User", foreign_keys=[applicant_id])
    approver = db.relationship("User", foreign_keys=[approver_id])

    def to_dict(self, with_user=False):
        d = {
            "id": self.id,
            "applicant_id": self.applicant_id,
            "type": self.type,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "reason": self.reason,
            "attachment_path": self.attachment_path,
            "status": self.status,
            "approver_id": self.approver_id,
            "approve_comment": self.approve_comment,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if with_user and self.applicant:
            d["applicant_name"] = self.applicant.name
            d["applicant_role"] = self.applicant.role_in_class
        return d
