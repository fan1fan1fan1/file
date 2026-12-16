# -*- coding: utf-8 -*-
"""独立解密脚本（不依赖图形界面，作为保险备用）。

用途：当图形软件打不开时，用它把 .enc 文件还原。

用法：
    python decrypt_cli.py 被加密的文件.enc [输出文件]

    - 运行后会提示输入密钥（输入时不回显，防偷看）。
    - 输出文件默认是去掉 .enc 后的名字，也可用第二个参数指定。

仅依赖 cryptography 库（系统 Python 已安装）。
加密格式与本软件的「文件加密」功能完全兼容：
    FCENC1(6字节) + 盐(16字节) + 随机数(12字节) + 密文(AES-256-GCM)
"""

from __future__ import annotations

import os
import sys
import getpass

MAGIC = b"FCENC1"
_ITERATIONS = 600_000


def _derive_key(password: str, salt: bytes) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=_ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def decrypt_file(src: str, dst: str, password: str):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    with open(src, "rb") as f:
        blob = f.read()
    if not blob.startswith(MAGIC):
        raise ValueError("不是本工具加密的文件，或文件已损坏")
    salt = blob[len(MAGIC):len(MAGIC) + 16]
    nonce = blob[len(MAGIC) + 16:len(MAGIC) + 28]
    ct = blob[len(MAGIC) + 28:]
    key = _derive_key(password, salt)
    try:
        data = AESGCM(key).decrypt(nonce, ct, None)
    except Exception:  # noqa: BLE001
        raise ValueError("密钥错误，解密失败")
    with open(dst, "wb") as f:
        f.write(data)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    src = sys.argv[1]
    if not os.path.exists(src):
        print(f"文件不存在：{src}")
        sys.exit(1)

    if len(sys.argv) >= 3:
        dst = sys.argv[2]
    else:
        dst = src[:-4] if src.lower().endswith(".enc") else src + ".dec"

    password = getpass.getpass("请输入密钥：")
    if not password:
        print("密钥不能为空")
        sys.exit(1)

    try:
        decrypt_file(src, dst, password)
    except Exception as e:  # noqa: BLE001
        print(f"解密失败：{e}")
        sys.exit(1)

    print(f"解密成功：{dst}")


if __name__ == "__main__":
    main()
