from flask import Flask
from .extensions import db, migrate, jwt, cors
from .config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})

    # JWT 身份加载
    from .models.user import User

    @jwt.user_lookup_loader
    def user_lookup(_jwt_header, jwt_data):
        identity = jwt_data.get("sub")
        if identity is None:
            return None
        return db.session.get(User, int(identity))

    # 注册蓝图
    from .auth import bp as auth_bp
    from .modules.class_members import bp as class_bp
    from .modules.announcements import bp as announcements_bp
    from .modules.files import bp as files_bp
    from .modules.leaves import bp as leaves_bp
    from .modules.votes import bp as votes_bp
    from .modules.activities import bp as activities_bp

    api_prefix = "/api/v1"
    app.register_blueprint(auth_bp, url_prefix=api_prefix)
    app.register_blueprint(class_bp, url_prefix=api_prefix)
    app.register_blueprint(announcements_bp, url_prefix=api_prefix)
    app.register_blueprint(files_bp, url_prefix=api_prefix)
    app.register_blueprint(leaves_bp, url_prefix=api_prefix)
    app.register_blueprint(votes_bp, url_prefix=api_prefix)
    app.register_blueprint(activities_bp, url_prefix=api_prefix)

    @app.get("/api/health")
    def health():
        return {"code": 0, "msg": "ok", "data": {"service": "class-management-backend"}}

    return app


app = create_app()
