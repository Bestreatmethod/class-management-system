from flask import request
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.vote import Vote, VoteOption, VoteRecord
from app.permissions import (
    get_current_user, require_login, require_permission, is_teacher,
)
from app.utils.pagination import paginate
from app.utils.response import ok, fail, forbidden
from app.utils.time import parse_dt, utcnow
from app.modules.votes import bp


@bp.get("/votes")
@require_login()
def list_votes():
    status = request.args.get("status")
    query = Vote.query
    if status:
        query = query.filter_by(status=status)
    query = query.order_by(Vote.created_at.desc())
    result = paginate(query, request.args.get("page", 1),
                      request.args.get("page_size", 20),
                      serializer=lambda v: v.to_dict(with_options=True))
    return ok(result)


@bp.get("/votes/<int:vote_id>")
@require_login()
def get_vote(vote_id):
    vote = db.session.get(Vote, vote_id)
    if not vote:
        return fail(404, "投票不存在")
    return ok(vote.to_dict(with_options=True))


@bp.post("/votes")
@require_permission("vote:create")
def create_vote():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return fail(400, "标题不能为空")
    options = [str(o).strip() for o in (data.get("options") or []) if str(o).strip()]
    if len(options) < 2:
        return fail(400, "投票至少需要 2 个选项")
    is_multiple = bool(data.get("is_multiple", False))
    max_choices = int(data.get("max_choices", 1) or 1)
    if is_multiple and max_choices < 1:
        max_choices = 1

    vote = Vote(
        creator_id=user.id,
        title=title,
        description=data.get("description", ""),
        is_anonymous=bool(data.get("is_anonymous", False)),
        is_multiple=is_multiple,
        max_choices=max_choices,
        deadline=parse_dt(data.get("deadline")),
        status="open",
    )
    db.session.add(vote)
    db.session.flush()
    for i, text in enumerate(options):
        db.session.add(VoteOption(vote_id=vote.id, option_text=text, sort_order=i))
    db.session.commit()
    return ok(vote.to_dict(with_options=True), msg="投票已创建", http=201)


@bp.post("/votes/<int:vote_id>/submit")
@require_login()
def submit_vote(vote_id):
    user = get_current_user()
    vote = db.session.get(Vote, vote_id)
    if not vote:
        return fail(404, "投票不存在")
    if vote.status != "open":
        return fail(400, "投票已关闭")
    if vote.deadline and utcnow() > vote.deadline:
        vote.status = "closed"
        db.session.commit()
        return fail(400, "投票已截止")

    data = request.get_json(silent=True) or {}
    option_ids = [int(x) for x in (data.get("option_ids") or [])]
    if not option_ids:
        return fail(400, "请选择选项")
    if not vote.is_multiple and len(option_ids) != 1:
        return fail(400, "该投票为单选")
    if vote.is_multiple and vote.max_choices and len(option_ids) > vote.max_choices:
        return fail(400, f"最多选择 {vote.max_choices} 项")

    valid_ids = {o.id for o in vote.options.all()}
    if not all(oid in valid_ids for oid in option_ids):
        return fail(400, "存在非法选项")

    try:
        for oid in option_ids:
            db.session.add(VoteRecord(vote_id=vote.id, option_id=oid, user_id=user.id))
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return fail(400, "您已对该选项投过票")
    return ok(msg="投票成功")


@bp.get("/votes/<int:vote_id>/result")
@require_login()
def vote_result(vote_id):
    vote = db.session.get(Vote, vote_id)
    if not vote:
        return fail(404, "投票不存在")
    options = vote.options.all()
    result = []
    for o in options:
        count = VoteRecord.query.filter_by(vote_id=vote.id, option_id=o.id).count()
        result.append({"option_id": o.id, "option_text": o.option_text, "count": count})
    total_voters = db.session.query(VoteRecord.user_id).filter_by(
        vote_id=vote.id).distinct().count()
    voted = VoteRecord.query.filter_by(vote_id=vote.id, user_id=get_current_user().id).first()
    return ok({
        "vote_id": vote.id,
        "status": vote.status,
        "is_anonymous": vote.is_anonymous,
        "total_voters": total_voters,
        "options": result,
        "has_voted": voted is not None,
    })


@bp.put("/votes/<int:vote_id>/close")
@require_login()
def close_vote(vote_id):
    user = get_current_user()
    vote = db.session.get(Vote, vote_id)
    if not vote:
        return fail(404, "投票不存在")
    if vote.creator_id != user.id and not is_teacher(user):
        return forbidden("仅创建者或班主任可关闭")
    vote.status = "closed"
    db.session.commit()
    return ok(vote.to_dict(with_options=True), msg="投票已关闭")


@bp.delete("/votes/<int:vote_id>")
@require_login()
def delete_vote(vote_id):
    user = get_current_user()
    vote = db.session.get(Vote, vote_id)
    if not vote:
        return fail(404, "投票不存在")
    if vote.creator_id != user.id and not is_teacher(user):
        return forbidden("仅创建者或班主任可删除")
    # 先删投票记录，避免外键约束（vote_records.option_id -> vote_options）阻止级联删除选项
    VoteRecord.query.filter_by(vote_id=vote.id).delete()
    db.session.delete(vote)
    db.session.commit()
    return ok(msg="投票已删除")
