import os

from flask import request, redirect
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models.class_info import ClassInfo
from app.models.user import User
from app.permissions import (
    get_current_user, require_login, require_permission, is_teacher,
)
from app.utils.response import ok, fail, forbidden
from app.utils.storage import save_upload, resolve_abs, serve_file
from app.modules.class_members import bp

COVER_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
COVER_MAX_BYTES = 5 * 1024 * 1024


def _remove_local_cover(rel_path):
    """移除本系统上传的本地封面；历史外链或非 covers/ 路径忽略。"""
    if not rel_path or not rel_path.startswith("covers/"):
        return
    try:
        abs_path = resolve_abs(rel_path)
    except ValueError:
        return
    if os.path.isfile(abs_path):
        try:
            os.remove(abs_path)
        except OSError:
            pass


@bp.get("/class/info")
@require_login()
def get_class_info():
    info = db.session.get(ClassInfo, 1)
    return ok(info.to_dict() if info else None)


@bp.post("/class/cover")
@require_login()
def upload_cover():
    """班主任直接上传班级封面图片（multipart 字段 file）。"""
    user = get_current_user()
    if not is_teacher(user):
        return forbidden("仅班主任可上传班级封面")
    f = request.files.get("file")
    if not f or not f.filename:
        return fail(400, "未检测到图片")
    ext = os.path.splitext(secure_filename(f.filename))[1].lower()
    if ext not in COVER_EXTS:
        return fail(400, "仅支持 png/jpg/jpeg/gif/webp/bmp 图片")
    f.stream.seek(0, os.SEEK_END)
    size = f.stream.tell()
    f.stream.seek(0)
    if size > COVER_MAX_BYTES:
        return fail(400, "封面图片不能超过 5MB")

    info = db.session.get(ClassInfo, 1)
    if not info:
        info = ClassInfo(id=1, teacher_id=user.id)
        db.session.add(info)
    elif info.teacher_id is None:
        info.teacher_id = user.id
    _remove_local_cover(info.cover_url)
    info.cover_url = save_upload(f, subfolder="covers")
    db.session.commit()
    return ok(info.to_dict(), msg="封面已上传")


@bp.get("/class/cover/image")
def serve_cover_image():
    """公开读取当前封面（浏览器图片标签不带 JWT，故此处不鉴权）。"""
    info = db.session.get(ClassInfo, 1)
    if not info or not info.cover_url:
        return fail(404, "尚未设置班级封面")
    url = info.cover_url
    if url.startswith("http://") or url.startswith("https://"):
        return redirect(url)  # 兼容历史填写的外链
    resp = serve_file(url)
    if resp is None:
        return fail(404, "封面图片不存在")
    resp.headers["Cache-Control"] = "no-store"
    return resp


@bp.delete("/class/cover")
@require_login()
def delete_cover():
    """班主任移除班级封面。"""
    user = get_current_user()
    if not is_teacher(user):
        return forbidden("仅班主任可移除班级封面")
    info = db.session.get(ClassInfo, 1)
    if not info:
        return fail(404, "尚未设置班级信息")
    _remove_local_cover(info.cover_url)
    info.cover_url = None
    db.session.commit()
    return ok(info.to_dict(), msg="封面已移除")


@bp.put("/class/info")
@require_login()
def update_class_info():
    user = get_current_user()
    if not is_teacher(user):
        return forbidden("仅班主任可编辑班级信息")
    data = request.get_json(silent=True) or {}
    info = db.session.get(ClassInfo, 1)
    if not info:
        info = ClassInfo(id=1)
        db.session.add(info)
    info.name = data.get("name", info.name)
    info.description = data.get("description", info.description)
    info.cover_url = data.get("cover_url", info.cover_url)
    if data.get("teacher_id") is not None:
        info.teacher_id = data.get("teacher_id")
    elif info.teacher_id is None:
        info.teacher_id = user.id
    db.session.commit()
    return ok(info.to_dict(), msg="班级信息已更新")


@bp.get("/class/members")
@require_login()
def list_members():
    users = User.query.order_by(User.role_in_class, User.id).all()
    return ok([u.to_dict() for u in users])


@bp.post("/class/members")
@require_permission("member:manage")
def add_member():
    data = request.get_json(silent=True) or {}
    student_no = (data.get("student_no") or "").strip()
    name = (data.get("name") or "").strip()
    initial_password = data.get("initial_password") or "123456"
    role_in_class = data.get("role_in_class") or "member"
    if not student_no or not name:
        return fail(400, "学号和姓名不能为空")
    if User.query.filter_by(student_no=student_no).first():
        return fail(400, "该学号已存在")
    user = User(
        student_no=student_no,
        name=name,
        phone=data.get("phone"),
        system_role="student",
        role_in_class=role_in_class,
        is_active=True,
    )
    user.set_password(initial_password)
    db.session.add(user)
    db.session.commit()
    return ok(user.to_dict(), msg="成员已添加", http=201)


@bp.put("/class/members/<int:member_id>/role")
@require_permission("member:manage")
def set_role(member_id):
    target = db.session.get(User, member_id)
    if not target:
        return fail(404, "成员不存在")
    if is_teacher(target):
        return fail(400, "班主任账号不设班级职务")
    data = request.get_json(silent=True) or {}
    role = data.get("role_in_class")
    allowed = {"monitor", "league_secretary", "study_committee", "life_committee", "member"}
    if role not in allowed:
        return fail(400, "非法职务")
    target.role_in_class = role
    db.session.commit()
    return ok(target.to_dict(), msg="职务已更新")


@bp.delete("/class/members/<int:member_id>")
@require_permission("member:manage")
def remove_member(member_id):
    target = db.session.get(User, member_id)
    if not target:
        return fail(404, "成员不存在")
    if is_teacher(target):
        return fail(400, "不能移除班主任账号")
    target.is_active = False
    db.session.commit()
    return ok(msg="成员已移除")
