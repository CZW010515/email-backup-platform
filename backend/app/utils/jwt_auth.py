"""
JWT认证工具
"""
import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify
from app.config import Config


def generate_token(user_id, username, role):
    """
    生成JWT token
    
    Args:
        user_id: 用户ID
        username: 用户名
        role: 角色
        
    Returns:
        token字符串
    """
    payload = {
        'user_id': user_id,
        'username': username,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=24),  # 24小时过期
        'iat': datetime.utcnow()
    }
    
    token = jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm='HS256')
    return token


def verify_token(token):
    """
    验证JWT token
    
    Args:
        token: token字符串
        
    Returns:
        (is_valid, payload) 元组
    """
    try:
        payload = jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=['HS256'])
        return True, payload
    except jwt.ExpiredSignatureError:
        return False, {'error': 'Token已过期'}
    except jwt.InvalidTokenError:
        return False, {'error': 'Token无效'}


def get_token_from_request():
    """从请求中获取token"""
    auth_header = request.headers.get('Authorization')
    if auth_header:
        try:
            # 格式: "Bearer <token>"
            token = auth_header.split(' ')[1]
            return token
        except:
            return None
    return None


def login_required(f):
    """登录验证装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = get_token_from_request()
        
        if not token:
            return jsonify({
                'code': 401,
                'message': '未提供认证token',
                'data': None
            }), 401
        
        is_valid, payload = verify_token(token)
        
        if not is_valid:
            return jsonify({
                'code': 401,
                'message': payload.get('error', 'Token验证失败'),
                'data': None
            }), 401
        
        # 将用户信息添加到kwargs
        kwargs['current_user'] = payload
        
        return f(*args, **kwargs)
    
    return decorated_function


def admin_required(f):
    """管理员权限验证装饰器"""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        current_user = kwargs.get('current_user')
        
        if not current_user or current_user.get('role') != 'admin':
            return jsonify({
                'code': 403,
                'message': '需要管理员权限',
                'data': None
            }), 403
        
        return f(*args, **kwargs)
    
    return decorated_function


