from flask import request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required

from app.extensions import db
from app.models.user import User
from app.permissions import get_current_user, require_permission
from app.utils.response import ok, fail, unauthorized, forbidden
from app.auth import bp


@bp.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    student_no = (data.get("student_no") or "").strip()
    password = data.get("password") or ""
    if not student_no or not password:
        return fail(400, "学号和密码不能为空")
    user = User.query.filter_by(student_no=student_no).first()
    if not user or not user.check_password(password) or not user.is_active:
        return fail(401, "学号或密码错误", 401)
    token = create_access_token(identity=str(user.id))
    return ok({"access_token": token, "user": user.to_dict()})


@bp.post("/auth/logout")
@jwt_required()
def logout():
    # 前后端分离，token 由前端清除；后端无状态，此处仅返回成功。
    return ok(msg="已登出")


@bp.post("/auth/register")
def register():
    """学生自助注册：注册即可用（is_active=True，角色默认「成员」）。"""
    data = request.get_json(silent=True) or {}
    student_no = (data.get("student_no") or "").strip()
    name = (data.get("name") or "").strip()
    password = data.get("password") or ""
    confirm = data.get("confirm_password") or ""
    phone = (data.get("phone") or "").strip() or None
    if not student_no or not name:
        return fail(400, "学号和姓名不能为空")
    if not password or len(password) < 6:
        return fail(400, "密码至少 6 位")
    if password != confirm:
        return fail(400, "两次输入的密码不一致")
    if User.query.filter_by(student_no=student_no).first():
        return fail(400, "该学号已被注册")
    user = User(
        student_no=student_no,
        name=name,
        phone=phone,
        system_role="student",
        role_in_class="member",
        is_active=True,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    token = create_access_token(identity=str(user.id))
    return ok({"access_token": token, "user": user.to_dict()}, msg="注册成功", http=201)


@bp.get("/auth/me")
@jwt_required()
def me():
    user = get_current_user()
    if not user:
        return unauthorized()
    return ok(user.to_dict())


@bp.put("/auth/me")
@jwt_required()
def update_me():
    user = get_current_user()
    if not user:
        return unauthorized()
    data = request.get_json(silent=True) or {}
    if "name" in data:
        user.name = data["name"]
    if "avatar_url" in data:
        user.avatar_url = data["avatar_url"]
    if "phone" in data:
        user.phone = data["phone"]
    db.session.commit()
    return ok(user.to_dict(), msg="资料已更新")


@bp.put("/auth/password")
@jwt_required()
def change_password():
    user = get_current_user()
    if not user:
        return unauthorized()
    data = request.get_json(silent=True) or {}
    old = data.get("old_password") or ""
    new = data.get("new_password") or ""
    if not user.check_password(old):
        return fail(400, "原密码不正确")
    if not new or len(new) < 6:
        return fail(400, "新密码至少 6 位")
    user.set_password(new)
    db.session.commit()
    return ok(msg="密码已修改")


@bp.post("/auth/members/<int:member_id>/reset-password")
@require_permission("member:manage")
def reset_password(member_id):
    target = db.session.get(User, member_id)
    if not target:
        return fail(404, "成员不存在")
    data = request.get_json(silent=True) or {}
    new_pwd = data.get("new_password") or "123456"
    target.set_password(new_pwd)
    db.session.commit()
    return ok({"new_password": new_pwd}, msg="密码已重置")
