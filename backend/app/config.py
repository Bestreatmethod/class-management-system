import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """生产/默认配置：读 .env，数据库默认 MySQL 8.0 (utf8mb4)。"""
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=int(os.environ.get("JWT_EXPIRES_HOURS", 24)))

    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or \
        "mysql+pymysql://root:root@127.0.0.1:3306/class_management?charset=utf8mb4"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # UPLOAD_FOLDER 统一锚定到 backend/ 根目录（BASE_DIR 的上级），避免相对路径
    # 在不同进程/不同 cwd 下解析出 backend/app/uploads 这类错误路径。
    # 若 .env 提供绝对路径则直接使用；相对路径一律相对 backend 根目录解释。
    _upload_raw = os.environ.get("UPLOAD_FOLDER", "")
    if os.path.isabs(_upload_raw):
        UPLOAD_FOLDER = os.path.normpath(_upload_raw)
    else:
        UPLOAD_FOLDER = os.path.normpath(
            os.path.join(BASE_DIR, "..", _upload_raw or "uploads")
        )
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", 50 * 1024 * 1024))
    FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")


class TestConfig(Config):
    """测试配置：使用 SQLite 内存库，跑通逻辑而不依赖 MySQL。"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {
        "poolclass": __import__("sqlalchemy.pool", fromlist=["StaticPool"]).StaticPool,
        "connect_args": {"check_same_thread": False},
    }
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "test_uploads")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    SECRET_KEY = "test-secret-key-for-testing-purposes-only-32"
    JWT_SECRET_KEY = "test-secret-key-for-testing-purposes-only-32"
