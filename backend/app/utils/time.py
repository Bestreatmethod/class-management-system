from datetime import datetime, timezone


def utcnow():
    """返回 naive 的 UTC 时间，避免 datetime.utcnow 在 3.12+ 的弃用告警，且兼容 MySQL DATETIME。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_dt(value):
    """解析 ISO 8601 时间字符串（兼容末尾 Z），失败返回 None。"""
    if not value:
        return None
    s = str(value).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
        return dt
    except ValueError:
        return None
