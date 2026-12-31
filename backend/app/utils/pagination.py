def paginate(query, page, page_size, serializer=None):
    """对 SQLAlchemy Query 做分页，返回统一结构。

    serializer: 可选函数，把单条对象转 dict；默认调用 obj.to_dict()。
    """
    page = max(int(page or 1), 1)
    page_size = min(max(int(page_size or 20), 1), 100)
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    items = [(serializer(r) if serializer else r.to_dict()) for r in rows]
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }
