from flask import jsonify


def ok(data=None, msg="ok", http=200):
    """业务成功：code=0。"""
    return jsonify({"code": 0, "msg": msg, "data": data}), http


def fail(code, msg, http=400):
    """业务失败：code 非 0；http 为真实 HTTP 状态码（401/403 等）。"""
    return jsonify({"code": code, "msg": msg, "data": None}), http


def unauthorized(msg="未登录或登录已失效"):
    return fail(401, msg, 401)


def forbidden(msg="无权限执行该操作"):
    return fail(403, msg, 403)
