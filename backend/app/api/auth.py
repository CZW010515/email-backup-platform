"""
认证相关API蓝图
"""

from flask import Blueprint, request, jsonify
from app import db
from app.models import User
from app.utils.jwt_auth import (
    generate_token,
    verify_token,
    get_token_from_request,
    login_required,
)

# 创建蓝图
auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/login", methods=["POST"])
def login():
    """用户登录"""
    data = request.get_json(force=True) or {}
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return (
            jsonify({"code": 400, "message": "用户名和密码不能为空", "data": None}),
            400,
        )

    # 查询用户
    user = User.query.filter_by(username=username).first()

    if not user:
        return jsonify({"code": 401, "message": "用户名或密码错误", "data": None}), 401

    # 验证密码：优先 bcrypt，兼容历史 sha256
    import hashlib
    import bcrypt

    if user.password_hash.startswith("$2b$") or user.password_hash.startswith("$2a$"):
        if not bcrypt.checkpw(password.encode(), user.password_hash.encode()):
            return (
                jsonify({"code": 401, "message": "用户名或密码错误", "data": None}),
                401,
            )
    else:
        legacy = hashlib.sha256(password.encode()).hexdigest()
        if user.password_hash != legacy:
            return (
                jsonify({"code": 401, "message": "用户名或密码错误", "data": None}),
                401,
            )

    # 生成JWT token
    token = generate_token(user.id, user.username, user.role)

    return jsonify(
        {
            "code": 200,
            "message": "登录成功",
            "data": {
                "token": token,
                "user": user.to_dict(),
            },
        }
    )


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """用户登出"""
    # TODO: 实现登出逻辑（如清除token等）
    return jsonify({"code": 200, "message": "登出成功", "data": None})


@auth_bp.route("/me", methods=["GET"])
@login_required
def get_current_user(current_user=None):
    """获取当前登录用户信息"""
    # 从数据库获取用户信息
    user = User.query.get(current_user.get("user_id"))

    if not user:
        return jsonify({"code": 404, "message": "用户不存在", "data": None}), 404

    return jsonify(
        {
            "code": 200,
            "message": "success",
            "data": user.to_dict(),
        }
    )


@auth_bp.route("/me", methods=["PUT"])
@login_required
def update_profile(current_user=None):
    """修改当前用户资料（用户名）"""
    import bcrypt

    data = request.get_json(force=True) or {}
    username = (data.get("username") or "").strip()

    if not username:
        return (
            jsonify({"code": 400, "message": "用户名不能为空", "data": None}),
            400,
        )

    if len(username) < 2 or len(username) > 50:
        return (
            jsonify({"code": 400, "message": "用户名长度需在 2～50 个字符之间", "data": None}),
            400,
        )

    user = User.query.get(current_user.get("user_id"))
    if not user:
        return jsonify({"code": 404, "message": "用户不存在", "data": None}), 404

    # 检查新用户名是否已被其他用户占用
    existing = User.query.filter(User.username == username, User.id != user.id).first()
    if existing:
        return (
            jsonify({"code": 400, "message": "该用户名已被使用", "data": None}),
            400,
        )

    user.username = username
    db.session.commit()

    return jsonify(
        {
            "code": 200,
            "message": "修改成功",
            "data": user.to_dict(),
        }
    )


@auth_bp.route("/password", methods=["PUT"])
@login_required
def change_password(current_user=None):
    """修改当前用户密码"""
    import bcrypt

    data = request.get_json(force=True) or {}
    old_password = data.get("old_password") or ""
    new_password = data.get("new_password") or ""

    if not old_password or not new_password:
        return (
            jsonify({"code": 400, "message": "当前密码和新密码不能为空", "data": None}),
            400,
        )

    if len(new_password) < 6:
        return (
            jsonify({"code": 400, "message": "新密码长度至少 6 位", "data": None}),
            400,
        )

    user = User.query.get(current_user.get("user_id"))
    if not user:
        return jsonify({"code": 404, "message": "用户不存在", "data": None}), 404

    # 验证当前密码
    import hashlib

    if user.password_hash.startswith("$2b$") or user.password_hash.startswith("$2a$"):
        if not bcrypt.checkpw(old_password.encode(), user.password_hash.encode()):
            return (
                jsonify({"code": 400, "message": "当前密码错误", "data": None}),
                400,
            )
    else:
        legacy = hashlib.sha256(old_password.encode()).hexdigest()
        if user.password_hash != legacy:
            return (
                jsonify({"code": 400, "message": "当前密码错误", "data": None}),
                400,
            )

    # 使用 bcrypt 存储新密码
    user.password_hash = bcrypt.hashpw(
        new_password.encode(), bcrypt.gensalt()
    ).decode()
    db.session.commit()

    return jsonify(
        {
            "code": 200,
            "message": "密码修改成功，请重新登录",
            "data": None,
        }
    )
