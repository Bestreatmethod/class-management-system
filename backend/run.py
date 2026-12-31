import os
import secrets

import click
from app import create_app
from app.extensions import db
from app.models.user import User

app = create_app()


@app.cli.command("seed-teacher")
@click.option("--student-no", default="100001", show_default=True, help="班主任登录学号")
@click.option("--name", default="班主任", show_default=True, help="班主任姓名")
@click.option("--password", default=None, help="登录密码；不填则随机生成并打印")
def seed_teacher(student_no, name, password):
    """创建或重置第一个班主任账号（system_role=teacher，拥有系统最高权限）。"""
    with app.app_context():
        from sqlalchemy import inspect

        # 容错：若尚未执行迁移，则确保表已存在
        if not inspect(db.engine).has_table("users"):
            db.create_all()

        user = User.query.filter_by(student_no=student_no).first()
        if user is None:
            raw = password or os.environ.get("TEACHER_INIT_PASSWORD") or secrets.token_urlsafe(10)
            user = User(
                student_no=student_no,
                name=name,
                system_role="teacher",
                role_in_class=None,
                is_active=True,
            )
            user.set_password(raw)
            db.session.add(user)
            db.session.commit()
            print("[OK] 已创建班主任账号")
        else:
            raw = password or os.environ.get("TEACHER_INIT_PASSWORD") or secrets.token_urlsafe(10)
            user.name = name
            user.system_role = "teacher"
            user.role_in_class = None
            user.is_active = True
            user.set_password(raw)
            db.session.commit()
            print(f"[OK] 账号 {student_no} 已存在，已重置为班主任并刷新密码")

        print(f"     学号(student_no): {student_no}")
        print(f"     姓名: {name}")
        print(f"     密码: {raw}")
        print(f"     角色: teacher（最高权限，可管理全班事务）")
        print("\n提示：用该学号 + 密码调用 POST /api/v1/auth/login 即可登录。")


if __name__ == "__main__":
    # 开发期：Vite proxy 将 /api 代理到 http://127.0.0.1:5000
    # 默认关闭 debug（局域网开放时 Werkzeug 调试器有风险）；需要热重载时设 FLASK_DEBUG=1
    app.run(host="0.0.0.0", port=5000,
            debug=os.environ.get("FLASK_DEBUG", "0") == "1")
