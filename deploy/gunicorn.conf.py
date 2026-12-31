# Gunicorn 配置（Linux 生产）
# 用法：在 backend/ 目录下执行
#   gunicorn -c ../deploy/gunicorn.conf.py wsgi:app
#
# 说明：
#  - systemd 以 WorkingDirectory=/opt/class-management/backend 启动，故 chdir 可省略；
#    这里显式写死便于脱离 systemd 手工排障。
#  - 绑定 127.0.0.1:8000，仅本机可见，由 Nginx 反代对外。

import os

# 应用根目录（按实际部署路径修改，或与 systemd 的 Environment=APP_ROOT 保持一致）
APP_ROOT = os.environ.get("APP_ROOT", "/opt/class-management")

bind = "127.0.0.1:8000"
chdir = os.path.join(APP_ROOT, "backend")

# worker 数：单班系统并发很低，2 个足够；CPU 核数多可取 2*core+1
workers = 2
worker_class = "sync"
worker_connections = 1000
threads = 1

# 文件上传最大 50MB，超时放宽避免大文件被误杀
timeout = 120
graceful_timeout = 30
keepalive = 5

# 日志（目录由 deploy.sh 创建并 chown 给运行用户）
accesslog = "/var/log/class-management/gunicorn-access.log"
errorlog = "/var/log/class-management/gunicorn-error.log"
loglevel = "info"

# pid 文件（使用 systemd 的 RuntimeDirectory=/run/class-management）
pidfile = "/run/class-management/gunicorn.pid"
