from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.utils.time import utcnow


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    student_no = db.Column(db.String(20), unique=True, nullable=False, comment="学号，登录名")
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(50))
    avatar_url = db.Column(db.String(255))
    phone = db.Column(db.String(20))
    # 系统角色：班主任/学生
    system_role = db.Column(db.Enum("teacher", "student"), nullable=False, default="student")
    # 班级职务（单班直接挂 users 表）
    role_in_class = db.Column(
        db.Enum("monitor", "league_secretary", "study_committee", "life_committee", "member"),
        nullable=True, default="member",
    )
    is_active = db.Column(db.Boolean, default=True, comment="是否在班")
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)

    def to_dict(self):
        return {
            "id": self.id,
            "student_no": self.student_no,
            "name": self.name,
            "avatar_url": self.avatar_url,
            "phone": self.phone,
            "system_role": self.system_role,
            "role_in_class": self.role_in_class,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
