from flask import Blueprint

bp = Blueprint("class_members", __name__)

from . import routes  # noqa: E402,F401
