from functools import wraps

from flask_jwt_extended import jwt_required, get_jwt_identity

from app.extensions import db
from app.models.user import User
from app.utils.response import unauthorized, forbidden

# ===== 角色 -> 权限点字典（初期写死，不上配置表）=====
ROLE_PERMISSIONS = {
    "monitor": {
        "file:create", "file:update_any", "file:delete_any",
        "announcement:create", "announcement:update_any", "announcement:delete_any",
        "leave:approve",
        "vote:create", "vote:close",
        "activity:create", "activity:manage",
    },
    "league_secretary": {
        "announcement:create", "file:create", "vote:create", "activity:create",
    },
    "study_committee": {"file:create", "announcement:create"},
    "life_committee": {"file:create", "announcement:create"},
    "member": {"file:create", "announcement:create"},
}

# 文件分类 -> 可改该分类的班委角色（合理补全：团支书↔团务文件）
CATEGORY_COMMITTEE = {
    "学习资料": "study_committee",
    "活动材料": "life_committee",
    "团务文件": "league_secretary",
}

# 公告分类 -> 可改该分类的班委角色（合理补全：团支书↔团务公告）
ANNOUNCEMENT_CATEGORY_COMMITTEE = {
    "团务": "league_secretary",
}


# ===== 基础工具 =====
def get_current_user():
    uid = get_jwt_identity()
    if uid is None:
        return None
    return db.session.get(User, int(uid))


def is_teacher(user):
    return user is not None and user.system_role == "teacher"


def has_permission(user, perm):
    if not user or not user.is_active:
        return False
    if is_teacher(user):  # 班主任：超级权限，可覆盖任意
        return True
    perms = ROLE_PERMISSIONS.get(user.role_in_class or "member", set())
    return perm in perms


# ===== 装饰器 =====
def require_login():
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user or not user.is_active:
                return unauthorized()
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def require_permission(perm):
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user or not user.is_active:
                return unauthorized()
            if not has_permission(user, perm):
                return forbidden()
            return fn(*args, **kwargs)
        return wrapper
    return decorator


# ===== 业务级修改判定（规则见任务书 4.3 / 4.4，并补全团支书团务）=====
def can_modify_file(user, file):
    if not user or not user.is_active:
        return False
    if is_teacher(user):
        return True
    if user.role_in_class == "monitor":
        return True
    if file.uploader_id == user.id:
        return True
    expected = CATEGORY_COMMITTEE.get(file.category)
    if expected and user.role_in_class == expected:
        return True
    return False


def can_modify_announcement(user, announcement):
    if not user or not user.is_active:
        return False
    if is_teacher(user):
        return True
    if user.role_in_class == "monitor":
        return True
    if announcement.author_id == user.id:
        return True
    expected = ANNOUNCEMENT_CATEGORY_COMMITTEE.get(announcement.category)
    if expected and user.role_in_class == expected:
        return True
    return False
