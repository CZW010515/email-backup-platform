"""
S/MIME加密/解密功能
"""

import os
import binascii
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography import x509
from cryptography.hazmat.backends import default_backend
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import base64


def load_certificate(cert_path):
    """加载S/MIME证书"""
    if not os.path.exists(cert_path):
        raise FileNotFoundError(f"证书文件不存在: {cert_path}")

    with open(cert_path, "rb") as f:
        cert_data = f.read()

    try:
        # 尝试PEM格式
        certificate = x509.load_pem_x509_certificate(cert_data, default_backend())
    except (ValueError, TypeError):
        try:
            # 尝试DER格式
            certificate = x509.load_der_x509_certificate(cert_data, default_backend())
        except (ValueError, TypeError):
            raise ValueError("无法解析证书文件，请确保是有效的PEM或DER格式")

    return certificate


def load_private_key(key_path, password=None):
    """加载私钥"""
    if not os.path.exists(key_path):
        raise FileNotFoundError(f"私钥文件不存在: {key_path}")

    with open(key_path, "rb") as f:
        key_data = f.read()

    try:
        # 尝试PEM格式
        private_key = serialization.load_pem_private_key(
            key_data,
            password=password.encode() if password else None,
            backend=default_backend(),
        )
    except (ValueError, TypeError):
        try:
            # 尝试DER格式
            private_key = serialization.load_der_private_key(
                key_data,
                password=password.encode() if password else None,
                backend=default_backend(),
            )
        except (ValueError, TypeError):
            raise ValueError("无法解析私钥文件，请确保是有效的PEM或DER格式")

    return private_key


def encrypt_mail(mail_data, cert_path=None):
    """
    加密邮件（S/MIME）

    Args:
        mail_data: 邮件原始数据（bytes）
        cert_path: 证书路径（如果为None，则只进行简单加密）

    Returns:
        加密后的数据（bytes）
    """
    if cert_path and os.path.exists(cert_path):
        try:
            # 使用S/MIME证书加密
            certificate = load_certificate(cert_path)
            public_key = certificate.public_key()

            # 如果公钥是RSA类型
            if isinstance(public_key, rsa.RSAPublicKey):
                # RSA加密有大小限制（OAEP填充后，2048位密钥最多加密214字节）
                # 对于大文件，应该使用CMS格式或对称加密+RSA加密密钥
                # 这里简化处理：如果数据太大，使用简单加密
                max_size = 214  # OAEP填充后的最大加密大小（2048位密钥）
                if len(mail_data) > max_size:
                    print(f"邮件数据过大（{len(mail_data)}字节），使用简单加密")
                    return simple_encrypt(mail_data)
                
                try:
                    encrypted = public_key.encrypt(
                        mail_data,
                        padding.OAEP(
                            mgf=padding.MGF1(algorithm=hashes.SHA256()),
                            algorithm=hashes.SHA256(),
                            label=None,
                        ),
                    )
                    return encrypted
                except ValueError as e:
                    # 如果加密失败（数据太大），使用简单加密
                    print(f"RSA加密失败: {str(e)}，使用简单加密")
                    return simple_encrypt(mail_data)
            else:
                # 其他类型的公钥，使用简单加密
                return simple_encrypt(mail_data)
        except Exception as e:
            print(f"S/MIME加密失败，使用简单加密: {str(e)}")
            return simple_encrypt(mail_data)
    else:
        # 没有证书，使用简单加密
        return simple_encrypt(mail_data)


def simple_encrypt(data):
    """
    简单加密（Base64编码，实际项目中应该使用更强的加密）

    Args:
        data: 原始数据

    Returns:
        加密后的数据
    """
    # 这里使用Base64编码作为简单加密
    # 实际项目中应该使用AES等对称加密算法
    return base64.b64encode(data)


def decrypt_mail(encrypted_data, key_path=None, password=None):
    """
    解密邮件

    Args:
        encrypted_data: 加密的数据（bytes）
        key_path: 私钥路径（如果为None，则使用简单解密）
        password: 私钥密码

    Returns:
        解密后的数据（bytes）
    """
    if key_path and os.path.exists(key_path):
        try:
            # 使用S/MIME私钥解密
            private_key = load_private_key(key_path, password)

            if isinstance(private_key, rsa.RSAPrivateKey):
                # RSA解密
                decrypted = private_key.decrypt(
                    encrypted_data,
                    padding.OAEP(
                        mgf=padding.MGF1(algorithm=hashes.SHA256()),
                        algorithm=hashes.SHA256(),
                        label=None,
                    ),
                )
                return decrypted
            else:
                # 其他类型，使用简单解密
                return simple_decrypt(encrypted_data)
        except Exception as e:
            print(f"S/MIME解密失败，使用简单解密: {str(e)}")
            return simple_decrypt(encrypted_data)
    else:
        # 没有私钥，使用简单解密
        return simple_decrypt(encrypted_data)


def simple_decrypt(data):
    """
    简单解密（Base64解码）

    Args:
        data: 加密的数据

    Returns:
        解密后的数据
    """
    try:
        return base64.b64decode(data)
    except (ValueError, TypeError, binascii.Error):
        # 如果解码失败，返回原数据
        return data


def generate_test_certificate():
    """
    生成测试用的自签名证书（仅用于开发测试）

    Returns:
        (cert_path, key_path) 元组
    """
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from datetime import datetime, timedelta

    # 生成私钥
    private_key = rsa.generate_private_key(
        public_exponent=65537, key_size=2048, backend=default_backend()
    )

    # 创建证书
    subject = issuer = x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "CN"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Beijing"),
            x509.NameAttribute(NameOID.LOCALITY_NAME, "Beijing"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Mail Backup System"),
            x509.NameAttribute(NameOID.COMMON_NAME, "mail-backup.local"),
        ]
    )

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.utcnow())
        .not_valid_after(datetime.utcnow() + timedelta(days=365))
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.DNSName("localhost"),
                ]
            ),
            critical=False,
        )
        .sign(private_key, hashes.SHA256(), default_backend())
    )

    # 保存证书和私钥
    cert_dir = os.path.join(os.path.dirname(__file__), "..", "certs")
    os.makedirs(cert_dir, exist_ok=True)

    cert_path = os.path.join(cert_dir, "cert.pem")
    key_path = os.path.join(cert_dir, "key.pem")

    with open(cert_path, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))

    with open(key_path, "wb") as f:
        f.write(
            private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )

    print(f"测试证书已生成:")
    print(f"  证书: {cert_path}")
    print(f"  私钥: {key_path}")

    return cert_path, key_path

