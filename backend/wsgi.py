"""生产 WSGI 入口。

本地开发：python run.py（debug=True，5000）
生产环境：gunicorn -c deploy/gunicorn.conf.py wsgi:app
"""

from app import app  # noqa: F401  — app 工厂在 app/__init__.py 中已实例化

if __name__ == "__main__":
    # 仅用于临时手工验证（不要用于生产）；生产请用 Gunicorn。
    app.run(host="127.0.0.1", port=8000, debug=False)
