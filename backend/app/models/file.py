from app.extensions import db
from app.utils.time import utcnow


class File(db.Model):
    __tablename__ = "files"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    uploader_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    # 分类：学习资料/班务文件/活动材料/团务文件/其他（团务文件为合理补全项）
    category = db.Column(db.String(50), default="其他")
    file_path = db.Column(db.String(500), nullable=False, comment="相对 UPLOAD_FOLDER 的存储路径")
    original_name = db.Column(db.String(300), comment="上传时的原始文件名")
    file_size = db.Column(db.Integer, default=0)
    mime_type = db.Column(db.String(100))
    version = db.Column(db.Integer, default=1, comment="版本递增，不做历史版本页")
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)

    uploader = db.relationship("User", foreign_keys=[uploader_id])

    def to_dict(self, with_uploader=False):
        d = {
            "id": self.id,
            "uploader_id": self.uploader_id,
            "title": self.title,
            "category": self.category,
            "file_size": self.file_size,
            "mime_type": self.mime_type,
            "version": self.version,
            "original_name": self.original_name,
        "download_url": f"/api/v1/files/{self.id}/download",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if with_uploader and self.uploader:
            d["uploader_name"] = self.uploader.name
        return d
