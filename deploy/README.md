# 部署说明（Linux 生产）

## 架构

```
浏览器 ──80──> Nginx
                 ├─ /            → 静态托管 frontend/dist（Vue history 回退 index.html）
                 └─ /api/        → 反代 Gunicorn 127.0.0.1:8000
                                      └─ wsgi:app（Flask）
                                           └─ MySQL 8.0 (127.0.0.1:3306)
systemd 托管 Gunicorn（开机自启、崩溃重启）
```

## 前置条件

1. Linux 服务器（Ubuntu 22.04 / CentOS 7+ 均可），有 sudo/root。
2. Python 3.10+、Node.js 18+、Nginx、MySQL 8.0 已安装并启动。
3. MySQL 已建库与专用用户（SQL 见 `../项目进度.md` §9.1）：
   ```sql
   CREATE DATABASE class_management CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'classmgr'@'localhost' IDENTIFIED WITH mysql_native_password BY '<换成你自己的强密码>';
   GRANT ALL ON class_management.* TO 'classmgr'@'localhost';
   FLUSH PRIVILEGES;
   ```
4. 项目代码放到 `/opt/class-management`（或设 `APP_ROOT` 指向别处）。

## 一键部署

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nginx curl nodejs npm mysql-client

cd /opt/class-management
sudo bash deploy/deploy.sh
```

脚本会：建 venv 并装生产依赖 → `npm ci && npm run build` → 检查 `.env`（首次会生成模板并退出，填好真实口令后重跑）→ `flask db upgrade` + `seed-teacher` → 安装 systemd 服务与 Nginx 站点 → 启动并验证 `/api/health` 与首页。

自定义路径：
```bash
APP_ROOT=/srv/class-management sudo -E bash deploy/deploy.sh
```
注意：自定义路径时需同步改 `deploy/gunicorn.conf.py`、`deploy/*.service`、`deploy/nginx.conf` 里的 `/opt/class-management` 字面量。

## 单独操作

```bash
# 服务
sudo systemctl status class-management
sudo systemctl restart class-management
sudo journalctl -u class-management -f          # 后端日志

# Nginx
sudo nginx -t && sudo systemctl reload nginx
sudo tail -f /var/log/nginx/error.log

# 更新代码后
cd /opt/class-management && sudo bash deploy/deploy.sh
```

## 生产安全清单（上线前务必做）

1. **改密钥**：`.env` 的 `SECRET_KEY` / `JWT_SECRET_KEY` 换成新的随机长串（开发机的值不要用）：
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
2. **改数据库口令**：务必把上面建用户语句里的占位口令换成自己的强密码。
3. **改班主任密码**：脚本已不再写死 `admin123`——把强密码写入 `backend/.env` 的 `TEACHER_INIT_PASSWORD`，`seed-teacher` 会自动读取；留空则每次随机生成并在部署日志打印，请妥善保存。
4. **CORS 收紧**：`app/__init__.py` 目前对 `/api/*` 放行所有来源；生产同域部署可改为：
   ```python
   cors.init_app(app, resources={r"/api/*": {"origins": "https://你的域名"}})
   ```
5. **强制 HTTPS**：配置 certbot，Nginx 增加 80→443 跳转与证书。
6. **关闭调试**：生产用 Gunicorn（非 `run.py` 的 `debug=True`），已由 systemd 保证。

## 常见问题

- **502 Bad Gateway**：后端没起来 —— `systemctl status class-management`、`journalctl -u class-management -n 50`；或 Gunicorn 绑定端口与 Nginx `proxy_pass` 不一致（默认 8000）。
- **上传大文件 413**：`nginx.conf` 的 `client_max_body_size` 需 ≥ 后端 `MAX_CONTENT_LENGTH`（默认 50MB，脚本配 60m）。
- **登录跨域失败**：见安全清单第 4 条，确保同源或 CORS 白名单正确。
- **静态页刷新 404**：`nginx.conf` 的 `location / { try_files ... /index.html; }` 已处理 Vue history 模式，确认未被覆盖。
- **`.env` 读取失败**：systemd 用 `EnvironmentFile=` 加载；文件权限 `640 root:www-data`，路径与 service 中一致。

## Windows 开发机

开发仍用 `python run.py`（5000）+ `npm run dev`（5173），Vite 代理 `/api` 到 5000；`debug` 默认关闭，需热重载时设 `FLASK_DEBUG=1`。同 WiFi 局域网试用（访问 `http://<本机IP>:5173`、管理员放行 5173 防火墙）见 `../项目进度.md` §9.2。
本目录脚本是 **Linux 生产** 方案，Windows 本机不直接运行；WSGI 入口 `backend/wsgi.py` 与开发共用同一个 `app` 工厂，保证线上线下行为一致。
