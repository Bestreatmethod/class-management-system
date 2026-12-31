import os

from flask import request, current_app

from app.extensions import db
from app.models.file import File
from app.permissions import (
    get_current_user, require_login, require_permission, can_modify_file,
)
from app.utils.pagination import paginate
from app.utils.response import ok, fail, forbidden
from app.utils.storage import save_upload, serve_file, resolve_abs
from app.modules.files import bp

ALLOWED_CATEGORIES = {"学习资料", "班务文件", "活动材料", "团务文件", "其他"}


@bp.get("/files")
@require_login()
def list_files():
    page = request.args.get("page", 1)
    page_size = request.args.get("page_size", 20)
    category = request.args.get("category")
    uploader_id = request.args.get("uploader_id", type=int)

    query = File.query
    if category:
        query = query.filter_by(category=category)
    if uploader_id:
        query = query.filter_by(uploader_id=uploader_id)
    query = query.order_by(File.created_at.desc())

    result = paginate(query, page, page_size, serializer=lambda f: f.to_dict(with_uploader=True))
    return ok(result)


@bp.post("/files")
@require_permission("file:create")
def upload_file():
    user = get_current_user()
    if "file" not in request.files:
        return fail(400, "未检测到上传文件")
    f = request.files["file"]
    if not f.filename:
        return fail(400, "文件名为空")
    title = request.form.get("title") or f.filename
    category = request.form.get("category") or "其他"
    if category not in ALLOWED_CATEGORIES:
        category = "其他"

    rel_path = save_upload(f, subfolder="files")
    record = File(
        uploader_id=user.id,
        title=title,
        category=category,
        file_path=rel_path,
        original_name=f.filename,
        file_size=os.path.getsize(resolve_abs(rel_path)),
        mime_type=f.mimetype,
        version=1,
    )
    db.session.add(record)
    db.session.commit()
    return ok(record.to_dict(with_uploader=True), msg="上传成功", http=201)


@bp.put("/files/<int:file_id>")
@require_login()
def update_file(file_id):
    user = get_current_user()
    record = db.session.get(File, file_id)
    if not record:
        return fail(404, "文件不存在")
    if not can_modify_file(user, record):
        return forbidden()

    title = request.form.get("title")
    category = request.form.get("category")
    if title:
        record.title = title
    if category:
        record.category = category if category in ALLOWED_CATEGORIES else record.category

    # 替换内容：带上新文件则版本 +1
    if "file" in request.files and request.files["file"].filename:
        new_f = request.files["file"]
        rel_path = save_upload(new_f, subfolder="files")
        # 删除旧文件
        old_abs = resolve_abs(record.file_path)
        if os.path.isfile(old_abs):
            try:
                os.remove(old_abs)
            except OSError:
                pass
        record.file_path = rel_path
        record.file_size = os.path.getsize(resolve_abs(rel_path))
        record.mime_type = new_f.mimetype
        record.version += 1

    db.session.commit()
    return ok(record.to_dict(with_uploader=True), msg="文件已更新")


@bp.delete("/files/<int:file_id>")
@require_login()
def delete_file(file_id):
    user = get_current_user()
    record = db.session.get(File, file_id)
    if not record:
        return fail(404, "文件不存在")
    if not can_modify_file(user, record):
        return forbidden()
    abs_path = resolve_abs(record.file_path)
    if os.path.isfile(abs_path):
        try:
            os.remove(abs_path)
        except OSError:
            pass
    db.session.delete(record)
    db.session.commit()
    return ok(msg="文件已删除")


@bp.get("/files/<int:file_id>/download")
@require_login()
def download_file(file_id):
    record = db.session.get(File, file_id)
    if not record:
        return fail(404, "文件不存在")
    resp = serve_file(record.file_path, download_name=record.original_name or record.title)
    if resp is None:
        return fail(404, "文件已丢失")
    return resp
