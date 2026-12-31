import os
import time
import uuid
from pathlib import Path

from flask import current_app, send_file
from werkzeug.utils import secure_filename


def _upload_root():
    """上传根目录（绝对、归一化）。"""
    return Path(current_app.config["UPLOAD_FOLDER"]).resolve()


def save_upload(file_storage, subfolder="files"):
    """保存上传文件到本地磁盘，返回相对上传根的存储路径（posix 风格，跨平台）。"""
    root = _upload_root()
    folder = root / subfolder
    folder.mkdir(parents=True, exist_ok=True)

    ext = os.path.splitext(secure_filename(file_storage.filename or ""))[1]
    fname = f"{int(time.time() * 1000)}_{uuid.uuid4().hex}{ext}"
    abs_path = folder / fname
    file_storage.save(str(abs_path))

    # 存库用相对路径（posix 斜杠），便于迁移/备份
    rel = abs_path.relative_to(root).as_posix()
    return rel


def resolve_abs(rel_path):
    """将相对路径解析为绝对路径，并做目录穿越防护。"""
    root = _upload_root()
    rel = Path(rel_path)
    abs_path = (root / rel).resolve()
    # 必须仍位于上传根目录内，阻止 ../../ 穿越
    if abs_path != root and root not in abs_path.parents:
        raise ValueError("非法文件路径")
    return str(abs_path)


def serve_file(rel_path, download_name=None):
    try:
        abs_path = resolve_abs(rel_path)
    except ValueError:
        return None
    if not os.path.isfile(abs_path):
        return None
    return send_file(
        abs_path,
        as_attachment=bool(download_name),
        download_name=download_name,
    )
