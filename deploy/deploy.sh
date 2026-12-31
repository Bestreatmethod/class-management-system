#!/usr/bin/env bash
# 班级事务管理系统 — Linux 一键部署/更新脚本
# 用法（在 Linux 服务器上，项目已放到 /opt/class-management）：
#   sudo bash deploy/deploy.sh
# 可用环境变量覆盖默认路径：APP_ROOT=/your/path sudo -E bash deploy/deploy.sh
#
# 脚本做：建 venv → 装生产依赖 → 构建前端 → 建库迁移/建班主任 → 装 systemd/Nginx → 启动并验证
# 幂等：重复执行只会更新代码并重启服务，不会重复建库或覆盖 .env。

set -euo pipefail

APP_ROOT="${APP_ROOT:-/opt/class-management}"
SERVICE_NAME="class-management"
NGINX_SITE="class-management"
BACKEND="$APP_ROOT/backend"
FRONTEND="$APP_ROOT/frontend"
DEPLOY_DIR="$APP_ROOT/deploy"
VENV="$BACKEND/.venv"

log() { echo -e "\n\033[1;34m[deploy]\033[0m $*"; }
die() { echo -e "\033[1;31m[error]\033[0m $*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || die "请用 root 或 sudo 运行本脚本"

command -v python3 >/dev/null || die "未找到 python3"
command -v nginx   >/dev/null || die "未找到 nginx，请先 apt install nginx / yum install nginx"
[ -d "$BACKEND" ]   || die "后端目录不存在：$BACKEND"
[ -d "$FRONTEND" ]  || die "前端目录不存在：$FRONTEND"

# ---------- 1. 后端：venv + 生产依赖 ----------
log "1/7 创建虚拟环境并安装生产依赖"
if [ ! -x "$VENV/bin/python" ]; then
  python3 -m venv "$VENV"
fi
"$VENV/bin/pip" install --upgrade pip -q
"$VENV/bin/pip" install -r "$BACKEND/requirements-prod.txt" -q

# ---------- 2. 前端：构建 dist ----------
log "2/7 构建前端 dist"
command -v npm >/dev/null || die "未找到 npm，请先安装 Node.js 18+"
cd "$FRONTEND"
if [ -f package-lock.json ]; then
  npm ci --silent
else
  npm install --silent
fi
npm run build

# ---------- 3. .env 检查 ----------
log "3/7 检查 .env"
if [ ! -f "$BACKEND/.env" ]; then
  cp "$BACKEND/.env.example" "$BACKEND/.env"
  echo "  已从 .env.example 生成 .env —— 请先填写真实的数据库口令与密钥，再重跑本脚本！"
  exit 1
fi
# 运行用户 www-data 需要读取 .env（含数据库口令），收紧权限
chmod 640 "$BACKEND/.env"
chown root:www-data "$BACKEND/.env" 2>/dev/null || chown root:root "$BACKEND/.env"

# ---------- 4. 建库迁移 + 班主任账号 ----------
log "4/7 数据库迁移与班主任账号"
cd "$BACKEND"
set +e
"$VENV/bin/python" -m flask db upgrade
UP_rc=$?
set -e
if [ "$UP_rc" -ne 0 ]; then
  echo "  迁移失败：请确认 MySQL 已启动、库 class_management 已建、且 .env 的 DATABASE_URL 正确。"
  echo "  建库 SQL 见项目进度.md §9.1。修好后重跑本脚本。"
  exit 1
fi
# 幂等：账号存在则重置密码；密码取 .env 的 TEACHER_INIT_PASSWORD，未设则随机生成并打印
"$VENV/bin/python" -m flask seed-teacher --student-no 100001 --name 张老师

# ---------- 5. systemd 服务 ----------
log "5/7 安装 systemd 服务"
mkdir -p /var/log/class-management /run/class-management
chown -R www-data:www-data /var/log/class-management /run/class-management
cp "$DEPLOY_DIR/class-management.service" "/etc/systemd/system/$SERVICE_NAME.service"
systemctl daemon-reload
systemctl enable "$SERVICE_NAME" >/dev/null

# ---------- 6. Nginx 站点 ----------
log "6/7 安装 Nginx 站点配置"
cp "$DEPLOY_DIR/nginx.conf" "/etc/nginx/sites-available/$NGINX_SITE"
ln -sfn "/etc/nginx/sites-available/$NGINX_SITE" "/etc/nginx/sites-enabled/$NGINX_SITE"
# 若默认站点占用 80 端口，禁用它（可按需保留）
if [ -e /etc/nginx/sites-enabled/default ]; then
  rm -f /etc/nginx/sites-enabled/default
fi
nginx -t

# ---------- 7. 启动并验证 ----------
log "7/7 启动服务并验证"
systemctl restart "$SERVICE_NAME"
systemctl reload nginx

# 等待后端就绪（最多 15 秒）
for i in $(seq 1 15); do
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
  echo "  后端健康检查：OK"
else
  echo "  后端未就绪，请查看日志：journalctl -u $SERVICE_NAME -n 50"
  exit 1
fi

if curl -fsS http://127.0.0.1/ >/dev/null 2>&1; then
  echo "  前端首页：OK"
else
  echo "  前端未就绪，请查看 Nginx 日志：/var/log/nginx/error.log"
  exit 1
fi

log "部署完成！浏览器访问 http://<服务器IP>/"
echo "  班主任：100001 / 密码见 .env 的 TEACHER_INIT_PASSWORD（未设则为上方打印的随机密码）"
echo "  服务状态：systemctl status $SERVICE_NAME"
echo "  后端日志：journalctl -u $SERVICE_NAME -f"
