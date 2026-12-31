from app.extensions import db
from app.models.user import User
from app.utils.time import utcnow


class ClassInfo(db.Model):
    __tablename__ = "class_info"

    id = db.Column(db.SmallInteger, primary_key=True, default=1, comment="固定为 1 的单行配置")
    name = db.Column(db.String(100), comment="班名")
    description = db.Column(db.Text, comment="简介")
    cover_url = db.Column(db.String(255), comment="封面")
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"), comment="班主任")
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)

    def to_dict(self):
        teacher = db.session.get(User, self.teacher_id) if self.teacher_id else None
        # 封面可直接上传：库里存本地相对路径（covers/xxx.png）或历史外链；
        # 对外统一暴露一个无需 JWT 的读取地址，供浏览器 <img>/背景图直接加载。
        # 带 updated_at 时间戳做缓存破坏，换封面后不会命中旧图。
        cover_image_url = None
        if self.cover_url:
            stamp = int(self.updated_at.timestamp()) if self.updated_at else 0
            cover_image_url = f"/api/v1/class/cover/image?v={stamp}"
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "cover_url": self.cover_url,
            "cover_image_url": cover_image_url,
            "teacher_id": self.teacher_id,
            "teacher_name": teacher.name if teacher else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
