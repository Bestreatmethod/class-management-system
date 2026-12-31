import io

import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db as _db
from app.models.user import User


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def users(app):
    with app.app_context():
        teacher = User(student_no="T1", name="班主任", system_role="teacher", role_in_class="member")
        teacher.set_password("123456")
        monitor = User(student_no="M1", name="班长", system_role="student", role_in_class="monitor")
        monitor.set_password("123456")
        secretary = User(student_no="L1", name="团支书", system_role="student", role_in_class="league_secretary")
        secretary.set_password("123456")
        study = User(student_no="S1", name="学习委员", system_role="student", role_in_class="study_committee")
        study.set_password("123456")
        student = User(student_no="U1", name="学生", system_role="student", role_in_class="member")
        student.set_password("123456")
        _db.session.add_all([teacher, monitor, secretary, study, student])
        _db.session.commit()
        return {
            "teacher": teacher, "monitor": monitor, "secretary": secretary,
            "study": study, "student": student,
        }


def login(client, no, pwd="123456"):
    r = client.post("/api/v1/auth/login", json={"student_no": no, "password": pwd})
    assert r.status_code == 200, r.get_json()
    return r.get_json()["data"]["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


# ---------- 认证 ----------
def test_login_and_me(client, users):
    tok = login(client, "U1")
    r = client.get("/api/v1/auth/me", headers=auth(tok))
    assert r.status_code == 200
    assert r.get_json()["data"]["name"] == "学生"


def test_wrong_password(client, users):
    r = client.post("/api/v1/auth/login", json={"student_no": "U1", "password": "wrong"})
    assert r.status_code == 401


def test_register_and_auto_login(client, users):
    # 重复学号拦截
    r = client.post("/api/v1/auth/register", json={
        "student_no": "U1", "name": "重复", "password": "abcdef", "confirm_password": "abcdef"})
    assert r.status_code == 400

    # 密码过短
    r = client.post("/api/v1/auth/register", json={
        "student_no": "R1", "name": "新生", "password": "123", "confirm_password": "123"})
    assert r.status_code == 400

    # 两次密码不一致
    r = client.post("/api/v1/auth/register", json={
        "student_no": "R1", "name": "新生", "password": "abcdef", "confirm_password": "xyzxyz"})
    assert r.status_code == 400

    # 正常注册 → 201 且返回 token，可直接登录态
    r = client.post("/api/v1/auth/register", json={
        "student_no": "R1", "name": "新生", "password": "abcdef", "confirm_password": "abcdef"})
    assert r.status_code == 201
    d = r.get_json()["data"]
    assert d["user"]["system_role"] == "student"
    assert d["user"]["role_in_class"] == "member"
    assert d["user"]["is_active"] is True
    tok = d["access_token"]
    # 用注册返回的 token 访问受保护接口
    r = client.get("/api/v1/auth/me", headers=auth(tok))
    assert r.status_code == 200
    assert r.get_json()["data"]["student_no"] == "R1"


# ---------- 班级与成员权限 ----------
def test_member_manage_only_teacher(client, users):
    mon_tok = login(client, "M1")
    r = client.post("/api/v1/class/members", headers=auth(mon_tok),
                    json={"student_no": "N1", "name": "新人", "role_in_class": "member"})
    assert r.status_code == 403  # 班长无 member:manage

    t_tok = login(client, "T1")
    r = client.post("/api/v1/class/members", headers=auth(t_tok),
                    json={"student_no": "N1", "name": "新人", "role_in_class": "member"})
    assert r.status_code == 201


# ---------- 公告权限（含团支书团务补全）----------
def test_announcement_create_permission(client, users):
    s_tok = login(client, "U1")
    # 所有登录成员均可发布通知（普通成员不再 403）
    r = client.post("/api/v1/announcements", headers=auth(s_tok),
                    json={"title": "学生发布的通知", "category": "班务"})
    assert r.status_code == 201

    m_tok = login(client, "M1")
    r = client.post("/api/v1/announcements", headers=auth(m_tok),
                    json={"title": "班务公告", "category": "班务"})
    assert r.status_code == 201
    ann_id = r.get_json()["data"]["id"]

    # 学生不能改他人的公告
    r = client.put(f"/api/v1/announcements/{ann_id}", headers=auth(s_tok),
                   json={"title": "改"})
    assert r.status_code == 403
    # 班长能改任意
    r = client.put(f"/api/v1/announcements/{ann_id}", headers=auth(m_tok),
                   json={"title": "改2"})
    assert r.status_code == 200

    # 编辑后清除全部已读记录：学生读 -> 已读；再编辑 -> 重新未读
    r = client.post(f"/api/v1/announcements/{ann_id}/read", headers=auth(s_tok))
    assert r.status_code == 200
    r = client.get("/api/v1/announcements?page=1&page_size=50", headers=auth(s_tok))
    item = next(i for i in r.get_json()["data"]["items"] if i["id"] == ann_id)
    assert item["is_read"] is True
    r = client.put(f"/api/v1/announcements/{ann_id}", headers=auth(m_tok),
                   json={"title": "改3"})
    assert r.status_code == 200
    r = client.get("/api/v1/announcements?page=1&page_size=50", headers=auth(s_tok))
    item = next(i for i in r.get_json()["data"]["items"] if i["id"] == ann_id)
    assert item["is_read"] is False


def test_secretary_can_edit_团务_announcement(client, users):
    m_tok = login(client, "M1")
    r = client.post("/api/v1/announcements", headers=auth(m_tok),
                    json={"title": "团务公告", "category": "团务"})
    ann_id = r.get_json()["data"]["id"]

    s_tok = login(client, "U1")
    r = client.put(f"/api/v1/announcements/{ann_id}", headers=auth(s_tok), json={"title": "x"})
    assert r.status_code == 403  # 普通学生不可

    l_tok = login(client, "L1")
    r = client.put(f"/api/v1/announcements/{ann_id}", headers=auth(l_tok), json={"title": "团务改"})
    assert r.status_code == 200  # 团支书可改团务类


# ---------- 文件修改四条规则（含团支书团务）----------
def upload_file(client, token, title, category, content=b"hello"):
    data = {
        "title": title,
        "category": category,
        "file": (io.BytesIO(content), "f.txt"),
    }
    return client.post("/api/v1/files", headers=auth(token), data=data)


def test_file_modify_rules(client, users):
    s_tok = login(client, "U1")
    r = upload_file(client, s_tok, "学习资料A", "学习资料")
    fid = r.get_json()["data"]["id"]

    # 学生不能改他人文件
    u2_tok = login(client, "U1")  # 同一学生其实能改自己的；换个学生
    # 用学习委员号 S1 登录（非上传者）
    study_tok = login(client, "S1")
    r = client.put(f"/api/v1/files/{fid}", headers=auth(study_tok), json={"title": "x"})
    assert r.status_code == 200  # 学习委员可改"学习资料"

    # 团支书不能改学习资料
    l_tok = login(client, "L1")
    r = client.put(f"/api/v1/files/{fid}", headers=auth(l_tok), json={"title": "x"})
    assert r.status_code == 403

    # 班长可改任意
    m_tok = login(client, "M1")
    r = client.put(f"/api/v1/files/{fid}", headers=auth(m_tok), json={"title": "班长改"})
    assert r.status_code == 200

    # 团支书可改"团务文件"（此处由团支书本人的文件验证其自身可改）
    r = upload_file(client, l_tok, "团务文件A", "团务文件")
    fid2 = r.get_json()["data"]["id"]
    r = client.put(f"/api/v1/files/{fid2}", headers=auth(l_tok), json={"title": "团支书改"})
    assert r.status_code == 200
    # 普通学生（非上传者、非团支书）不能改团务文件
    r = client.put(f"/api/v1/files/{fid2}", headers=auth(s_tok), json={"title": "x"})
    assert r.status_code == 403


# ---------- 投票唯一约束 ----------
def test_vote_duplicate_prevention(client, users):
    m_tok = login(client, "M1")
    r = client.post("/api/v1/votes", headers=auth(m_tok),
                    json={"title": "投票1", "options": ["A", "B"]})
    vid = r.get_json()["data"]["id"]
    opt_id = r.get_json()["data"]["options"][0]["id"]

    s_tok = login(client, "U1")
    r = client.post(f"/api/v1/votes/{vid}/submit", headers=auth(s_tok),
                    json={"option_ids": [opt_id]})
    assert r.status_code == 200
    r = client.post(f"/api/v1/votes/{vid}/submit", headers=auth(s_tok),
                    json={"option_ids": [opt_id]})
    assert r.status_code == 400  # 重复投同一项被拒


# ---------- 请假状态机 ----------
def test_leave_state_machine(client, users):
    s_tok = login(client, "U1")
    r = client.post("/api/v1/leaves", headers=auth(s_tok),
                    json={"type": "事假", "start_time": "2026-11-01T08:00:00",
                          "end_time": "2026-11-01T10:00:00", "reason": "事"})
    lid = r.get_json()["data"]["id"]

    # 学生无审批权
    r = client.put(f"/api/v1/leaves/{lid}/approve", headers=auth(s_tok))
    assert r.status_code == 403

    m_tok = login(client, "M1")
    r = client.put(f"/api/v1/leaves/{lid}/approve", headers=auth(m_tok), json={"comment": "准"})
    assert r.status_code == 200
    assert r.get_json()["data"]["status"] == "approved"

    # 审批后不能再取消
    r = client.put(f"/api/v1/leaves/{lid}/cancel", headers=auth(s_tok))
    assert r.status_code == 400


# ---------- 请假发布人编辑/删除 ----------
def test_leave_edit_delete_by_owner(client, users):
    s_tok = login(client, "U1")
    r = client.post("/api/v1/leaves", headers=auth(s_tok),
                    json={"type": "事假", "start_time": "2026-11-02T08:00:00",
                          "end_time": "2026-11-02T10:00:00", "reason": "事"})
    lid = r.get_json()["data"]["id"]

    # 发布人可编辑自己的待审批请假
    r = client.put(f"/api/v1/leaves/{lid}", headers=auth(s_tok),
                   json={"type": "病假", "start_time": "2026-11-02T09:00:00",
                         "end_time": "2026-11-02T11:00:00", "reason": "病"})
    assert r.status_code == 200
    assert r.get_json()["data"]["type"] == "病假"

    # 其他学生不能编辑/删除他人的请假
    u2_tok = login(client, "S1")
    r = client.put(f"/api/v1/leaves/{lid}", headers=auth(u2_tok), json={"type": "x"})
    assert r.status_code == 403
    r = client.delete(f"/api/v1/leaves/{lid}", headers=auth(u2_tok))
    assert r.status_code == 403

    # 审批通过后，发布人不可再编辑
    m_tok = login(client, "M1")
    r = client.put(f"/api/v1/leaves/{lid}/approve", headers=auth(m_tok))
    assert r.status_code == 200
    r = client.put(f"/api/v1/leaves/{lid}", headers=auth(s_tok), json={"type": "x"})
    assert r.status_code == 400
    # 审批通过的请假，发布人不可删除，但班主任可以
    r = client.delete(f"/api/v1/leaves/{lid}", headers=auth(s_tok))
    assert r.status_code == 400
    t_tok = login(client, "T1")
    r = client.delete(f"/api/v1/leaves/{lid}", headers=auth(t_tok))
    assert r.status_code == 200


# ---------- 活动报名唯一约束 ----------
def test_activity_signup_unique(client, users):
    m_tok = login(client, "M1")
    r = client.post("/api/v1/activities", headers=auth(m_tok),
                    json={"title": "活动1", "max_participants": 5})
    aid = r.get_json()["data"]["id"]

    s_tok = login(client, "U1")
    r = client.post(f"/api/v1/activities/{aid}/signup", headers=auth(s_tok))
    assert r.status_code == 200
    r = client.post(f"/api/v1/activities/{aid}/signup", headers=auth(s_tok))
    assert r.status_code == 400  # 重复报名被拒

    # 名单仅班委可见
    r = client.get(f"/api/v1/activities/{aid}/signups", headers=auth(s_tok))
    assert r.status_code == 403
    r = client.get(f"/api/v1/activities/{aid}/signups", headers=auth(m_tok))
    assert r.status_code == 200
