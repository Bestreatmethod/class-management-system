from flask import request

from app.extensions import db
from app.models.announcement import Announcement, AnnouncementRead
from app.permissions import (
    get_current_user, require_login, require_permission,
    can_modify_announcement,
)
from app.utils.pagination import paginate
from app.utils.response import ok, fail, forbidden
from app.modules.announcements import bp


@bp.get("/announcements")
@require_login()
def list_announcements():
    user = get_current_user()
    page = request.args.get("page", 1)
    page_size = request.args.get("page_size", 20)
    category = request.args.get("category")

    query = Announcement.query
    if category:
        query = query.filter_by(category=category)
    query = query.order_by(Announcement.is_pinned.desc(), Announcement.created_at.desc())

    # 当前用户已读集合，用于标注 is_read
    read_ids = {
        r.announcement_id
        for r in AnnouncementRead.query.filter_by(user_id=user.id).all()
    }

    def ser(a):
        d = a.to_dict(with_author=True)
        d["is_read"] = a.id in read_ids
        return d

    result = paginate(query, page, page_size, serializer=ser)
    return ok(result)


@bp.get("/announcements/<int:ann_id>")
@require_login()
def get_announcement(ann_id):
    ann = db.session.get(Announcement, ann_id)
    if not ann:
        return fail(404, "公告不存在")
    return ok(ann.to_dict(with_author=True))


@bp.post("/announcements")
@require_permission("announcement:create")
def create_announcement():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return fail(400, "标题不能为空")
    ann = Announcement(
        author_id=user.id,
        title=title,
        content=data.get("content", ""),
        category=data.get("category", "班务"),
        is_pinned=bool(data.get("is_pinned", False)),
    )
    db.session.add(ann)
    db.session.commit()
    return ok(ann.to_dict(with_author=True), msg="公告已发布", http=201)


@bp.put("/announcements/<int:ann_id>")
@require_login()
def update_announcement(ann_id):
    user = get_current_user()
    ann = db.session.get(Announcement, ann_id)
    if not ann:
        return fail(404, "公告不存在")
    if not can_modify_announcement(user, ann):
        return forbidden()
    data = request.get_json(silent=True) or {}
    for f in ("title", "content", "category"):
        if f in data:
            setattr(ann, f, data[f])
    if "is_pinned" in data:
        ann.is_pinned = bool(data["is_pinned"])
    # 内容变更后清除所有人的已读记录，让通知重新变为未读（含编辑者本人）
    AnnouncementRead.query.filter_by(announcement_id=ann_id).delete()
    db.session.commit()
    return ok(ann.to_dict(with_author=True), msg="公告已更新")


@bp.delete("/announcements/<int:ann_id>")
@require_login()
def delete_announcement(ann_id):
    user = get_current_user()
    ann = db.session.get(Announcement, ann_id)
    if not ann:
        return fail(404, "公告不存在")
    if not can_modify_announcement(user, ann):
        return forbidden()
    AnnouncementRead.query.filter_by(announcement_id=ann_id).delete()
    db.session.delete(ann)
    db.session.commit()
    return ok(msg="公告已删除")


@bp.post("/announcements/<int:ann_id>/read")
@require_login()
def mark_read(ann_id):
    user = get_current_user()
    ann = db.session.get(Announcement, ann_id)
    if not ann:
        return fail(404, "公告不存在")
    existing = AnnouncementRead.query.filter_by(
        announcement_id=ann_id, user_id=user.id
    ).first()
    if not existing:
        db.session.add(AnnouncementRead(announcement_id=ann_id, user_id=user.id))
        db.session.commit()
    return ok(msg="已标记为已读")
