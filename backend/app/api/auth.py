"""
认证相关API
"""

from flask_restful import Resource, reqparse
from flask import request
from app import db
from app.models import User
from app.utils.jwt_auth import generate_token, verify_token, get_token_from_request
import hashlib
import bcrypt


class Login(Resource):
    """用户登录API"""

    def post(self):
        """用户登录"""
        # 直接从请求中获取JSON数据
        data = request.get_json(force=True) or {}
        username = data.get("username")
        password = data.get("password")
        
        if not username or not password:
            return {"code": 400, "message": "用户名和密码不能为空", "data": None}, 400

        # 查询用户
        user = User.query.filter_by(username=username).first()

        if not user:
            return {"code": 401, "message": "用户名或密码错误", "data": None}, 401

        # 验证密码：优先 bcrypt，兼容历史 sha256
        if user.password_hash.startswith("$2b$") or user.password_hash.startswith("$2a$"):
            if not bcrypt.checkpw(password.encode(), user.password_hash.encode()):
                return {"code": 401, "message": "用户名或密码错误", "data": None}, 401
        else:
            legacy = hashlib.sha256(password.encode()).hexdigest()
            if user.password_hash != legacy:
                return {"code": 401, "message": "用户名或密码错误", "data": None}, 401

        # 生成JWT token
        token = generate_token(user.id, user.username, user.role)

        return {
            "code": 200,
            "message": "登录成功",
            "data": {
                "token": token,
                "user": user.to_dict(),
            },
        }


class Logout(Resource):
    """用户登出API"""

    def post(self):
        """用户登出"""
        # TODO: 实现登出逻辑（如清除token等）
        return {"code": 200, "message": "登出成功", "data": None}


class CurrentUser(Resource):
    """获取当前用户信息API"""

    def get(self):
        """获取当前登录用户信息"""
        token = get_token_from_request()

        if not token:
            return {"code": 401, "message": "未提供认证token", "data": None}, 401

        is_valid, payload = verify_token(token)

        if not is_valid:
            return {
                "code": 401,
                "message": payload.get("error", "Token验证失败"),
                "data": None,
            }, 401

        # 从数据库获取用户信息
        user = User.query.get(payload.get("user_id"))

        if not user:
            return {"code": 404, "message": "用户不存在", "data": None}, 404

        return {
            "code": 200,
            "message": "success",
            "data": user.to_dict(),
        }
