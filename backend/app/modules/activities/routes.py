from flask import request
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.activity import Activity, ActivitySignup
from app.models.user import User
from app.permissions import (
    get_current_user, require_login, require_permission, is_teacher,
)
from app.utils.pagination import paginate
from app.utils.response import ok, fail, forbidden
from app.utils.time import parse_dt
from app.modules.activities import bp

COMMITTEE_ROLES = {"monitor", "league_secretary", "study_committee", "life_committee"}


def _is_committee(user):
    return is_teacher(user) or (user.role_in_class in COMMITTEE_ROLES)


@bp.get("/activities")
@require_login()
def list_activities():
    user = get_current_user()
    status = request.args.get("status")
    query = Activity.query
    if status:
        query = query.filter_by(status=status)
    # MySQL 不支持 NULLS LAST，用 is_(None) 把无开始时间的活动排到后面
    query = query.order_by(
        Activity.start_time.is_(None),
        Activity.start_time.asc(),
        Activity.created_at.desc(),
    )
    result = paginate(
        query,
        request.args.get("page", 1),
        request.args.get("page_size", 20),
        serializer=lambda a: a.to_dict(user.id),
    )
    return ok(result)


@bp.get("/activities/<int:activity_id>")
@require_login()
def get_activity(activity_id):
    user = get_current_user()
    activity = db.session.get(Activity, activity_id)
    if not activity:
        return fail(404, "活动不存在")
    return ok(activity.to_dict(user.id))


@bp.post("/activities")
@require_permission("activity:create")
def create_activity():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return fail(400, "标题不能为空")
    activity = Activity(
        creator_id=user.id,
        title=title,
        description=data.get("description", ""),
        location=data.get("location", ""),
        start_time=parse_dt(data.get("start_time")),
        end_time=parse_dt(data.get("end_time")),
        max_participants=data.get("max_participants"),
        status="open",
    )
    db.session.add(activity)
    db.session.commit()
    return ok(activity.to_dict(), msg="活动已发布", http=201)


@bp.put("/activities/<int:activity_id>")
@require_login()
def update_activity(activity_id):
    user = get_current_user()
    activity = db.session.get(Activity, activity_id)
    if not activity:
        return fail(404, "活动不存在")
    if activity.creator_id != user.id and not _is_committee(user):
        return forbidden("仅发布者或班委可编辑")
    data = request.get_json(silent=True) or {}
    for f in ("title", "description", "location"):
        if f in data:
            setattr(activity, f, data[f])
    if "start_time" in data:
        activity.start_time = parse_dt(data["start_time"])
    if "end_time" in data:
        activity.end_time = parse_dt(data["end_time"])
    if "max_participants" in data:
        activity.max_participants = data["max_participants"]
    db.session.commit()
    return ok(activity.to_dict(), msg="活动已更新")


@bp.delete("/activities/<int:activity_id>")
@require_login()
def cancel_activity(activity_id):
    user = get_current_user()
    activity = db.session.get(Activity, activity_id)
    if not activity:
        return fail(404, "活动不存在")
    if activity.creator_id != user.id and not _is_committee(user):
        return forbidden("仅发布者或班委可取消")
    activity.status = "cancelled"
    db.session.commit()
    return ok(activity.to_dict(), msg="活动已取消")


@bp.post("/activities/<int:activity_id>/signup")
@require_login()
def signup(activity_id):
    user = get_current_user()
    activity = db.session.get(Activity, activity_id)
    if not activity:
        return fail(404, "活动不存在")
    if activity.status != "open":
        return fail(400, "活动不可报名")
    if activity.max_participants and activity.signups.count() >= activity.max_participants:
        return fail(400, "报名人数已满")
    try:
        db.session.add(ActivitySignup(activity_id=activity.id, user_id=user.id))
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return fail(400, "您已报名该活动")
    return ok(msg="报名成功")


@bp.delete("/activities/<int:activity_id>/signup")
@require_login()
def cancel_signup(activity_id):
    user = get_current_user()
    activity = db.session.get(Activity, activity_id)
    if not activity:
        return fail(404, "活动不存在")
    if activity.status != "open":
        return fail(400, "活动不可操作")
    rec = ActivitySignup.query.filter_by(activity_id=activity.id, user_id=user.id).first()
    if not rec:
        return fail(400, "您尚未报名")
    db.session.delete(rec)
    db.session.commit()
    return ok(msg="已取消报名")


@bp.get("/activities/<int:activity_id>/signups")
@require_login()
def list_signups(activity_id):
    user = get_current_user()
    if not _is_committee(user):
        return forbidden("仅班委可查看报名名单")
    activity = db.session.get(Activity, activity_id)
    if not activity:
        return fail(404, "活动不存在")
    rows = ActivitySignup.query.filter_by(activity_id=activity.id).all()
    data = []
    for r in rows:
        u = db.session.get(User, r.user_id)
        data.append({
            "user_id": r.user_id,
            "name": u.name if u else None,
            "student_no": u.student_no if u else None,
            "role_in_class": u.role_in_class if u else None,
            "signed_at": r.created_at.isoformat() if r.created_at else None,
        })
    return ok({"activity_id": activity_id, "signups": data, "count": len(data)})
