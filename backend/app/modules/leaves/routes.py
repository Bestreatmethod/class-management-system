from flask import request

from app.extensions import db
from app.models.leave import LeaveRequest
from app.permissions import (
    get_current_user, require_login, require_permission, has_permission, is_teacher,
)
from app.utils.pagination import paginate
from app.utils.response import ok, fail, forbidden
from app.utils.time import parse_dt
from app.modules.leaves import bp


@bp.get("/leaves")
@require_login()
def list_leaves():
    user = get_current_user()
    status = request.args.get("status")
    # 班委/班主任看全班，普通学生只看自己
    if has_permission(user, "leave:approve"):
        query = LeaveRequest.query
    else:
        query = LeaveRequest.query.filter_by(applicant_id=user.id)
    if status:
        query = query.filter_by(status=status)
    query = query.order_by(LeaveRequest.created_at.desc())

    result = paginate(query, request.args.get("page", 1),
                      request.args.get("page_size", 20),
                      serializer=lambda r: r.to_dict(with_user=True))
    return ok(result)


@bp.post("/leaves")
@require_login()
def create_leave():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    start_time = parse_dt(data.get("start_time"))
    end_time = parse_dt(data.get("end_time"))
    if not start_time or not end_time:
        return fail(400, "起止时间格式不正确")
    if end_time < start_time:
        return fail(400, "结束时间不能早于开始时间")
    leave = LeaveRequest(
        applicant_id=user.id,
        type=data.get("type", "事假"),
        start_time=start_time,
        end_time=end_time,
        reason=data.get("reason", ""),
        attachment_path=data.get("attachment_path"),
        status="pending",
    )
    db.session.add(leave)
    db.session.commit()
    return ok(leave.to_dict(with_user=True), msg="请假已提交", http=201)


@bp.put("/leaves/<int:leave_id>/approve")
@require_permission("leave:approve")
def approve_leave(leave_id):
    leave = db.session.get(LeaveRequest, leave_id)
    if not leave:
        return fail(404, "请假记录不存在")
    if leave.status != "pending":
        return fail(400, "仅待审批状态可审批")
    user = get_current_user()
    leave.status = "approved"
    leave.approver_id = user.id
    leave.approve_comment = (request.get_json(silent=True) or {}).get("comment", "")
    db.session.commit()
    return ok(leave.to_dict(with_user=True), msg="已通过")


@bp.put("/leaves/<int:leave_id>/reject")
@require_permission("leave:approve")
def reject_leave(leave_id):
    leave = db.session.get(LeaveRequest, leave_id)
    if not leave:
        return fail(404, "请假记录不存在")
    if leave.status != "pending":
        return fail(400, "仅待审批状态可审批")
    user = get_current_user()
    leave.status = "rejected"
    leave.approver_id = user.id
    leave.approve_comment = (request.get_json(silent=True) or {}).get("comment", "")
    db.session.commit()
    return ok(leave.to_dict(with_user=True), msg="已驳回")


@bp.put("/leaves/<int:leave_id>/cancel")
@require_login()
def cancel_leave(leave_id):
    user = get_current_user()
    leave = db.session.get(LeaveRequest, leave_id)
    if not leave:
        return fail(404, "请假记录不存在")
    if leave.applicant_id != user.id:
        return forbidden("只能取消自己的请假")
    if leave.status != "pending":
        return fail(400, "仅待审批状态可取消")
    leave.status = "cancelled"
    db.session.commit()
    return ok(leave.to_dict(with_user=True), msg="已取消")


# 发布人（申请人）或班主任可编辑自己的请假（已通过/驳回后不可再由本人改，需班主任处理）
@bp.put("/leaves/<int:leave_id>")
@require_login()
def update_leave(leave_id):
    user = get_current_user()
    leave = db.session.get(LeaveRequest, leave_id)
    if not leave:
        return fail(404, "请假记录不存在")
    if not (is_teacher(user) or leave.applicant_id == user.id):
        return forbidden("只能修改自己的请假")
    # 非班主任仅可在待审批/已取消状态下编辑
    if not is_teacher(user) and leave.status not in ("pending", "cancelled"):
        return fail(400, "该请假已审批，无法修改")

    data = request.get_json(silent=True) or {}
    start_time = parse_dt(data.get("start_time")) or leave.start_time
    end_time = parse_dt(data.get("end_time")) or leave.end_time
    if end_time < start_time:
        return fail(400, "结束时间不能早于开始时间")
    leave.type = data.get("type", leave.type)
    leave.start_time = start_time
    leave.end_time = end_time
    leave.reason = data.get("reason", leave.reason)
    db.session.commit()
    return ok(leave.to_dict(with_user=True), msg="已更新")


# 发布人（申请人）或班主任可删除请假（已通过的请假仅班主任可删）
@bp.delete("/leaves/<int:leave_id>")
@require_login()
def delete_leave(leave_id):
    user = get_current_user()
    leave = db.session.get(LeaveRequest, leave_id)
    if not leave:
        return fail(404, "请假记录不存在")
    if not (is_teacher(user) or leave.applicant_id == user.id):
        return forbidden("只能删除自己的请假")
    if not is_teacher(user) and leave.status == "approved":
        return fail(400, "已通过的请假需由班主任删除")
    db.session.delete(leave)
    db.session.commit()
    return ok(msg="已删除")
