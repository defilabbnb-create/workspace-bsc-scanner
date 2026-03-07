---
name: security-hardening
description: "安全加固：API 密钥管理、敏感数据加密、访问控制、依赖漏洞扫描。适用于任何需要提升安全性的项目。"
---

# 安全加固 (Security Hardening)

提升系统安全性，保护敏感数据和防止攻击。

## 何时触发
- API 密钥管理
- 依赖漏洞扫描
- 访问控制审计
- 敏感数据保护
- 用户说"安全"、"加固"、"审计"

---

## 一、可直接执行的脚本
- `scripts/check_secret_patterns.py`：对 tracked 生产路径做基础 secret pattern 检查，默认排除 `skills/`、`memory/`、`docs/` 示例与历史文本
- 用法：`python3 skills/security-hardening/scripts/check_secret_patterns.py`

---

## 二、Secrets 管理

### 环境变量管理
```python
# src/secrets_manager.py
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

class SecretsManager:
    """Secrets 管理器"""
    
    def __init__(self, env_file: str = ".env"):
        self.env_file = Path(env_file)
        if self.env_file.exists():
            load_dotenv(self.env_file)
    
    def get_secret(self, key: str, required: bool = True) -> Optional[str]:
        """获取 secret"""
        value = os.environ.get(key)
        
        if required and not value:
            raise RuntimeError(f"Required secret not configured: {key}")
        
        return value
    
    def validate_required_secrets(self, required_keys: list[str]) -> dict:
        """验证必需的 secrets"""
        results = {}
        
        for key in required_keys:
            value = os.environ.get(key)
            results[key] = {
                "configured": bool(value),
                "length": len(value) if value else 0
            }
        
        missing = [k for k, v in results.items() if not v["configured"]]
        
        if missing:
            print(f"❌ 缺少必需的 secrets: {', '.join(missing)}")
        else:
            print("✅ 所有必需的 secrets 已配置")
        
        return results
    
    def check_gitignore(self):
        """检查 .gitignore 是否忽略敏感文件"""
        gitignore = Path(".gitignore")
        if not gitignore.exists():
            print("⚠️  .gitignore 不存在")
            return False
        
        content = gitignore.read_text()
        required_patterns = [
            ".env",
            "*.key",
            "*.pem",
            "secrets.json",
            "config.local.py"
        ]
        
        missing = [p for p in required_patterns if p not in content]
        
        if missing:
            print(f"⚠️  .gitignore 缺少模式: {', '.join(missing)}")
            return False
        
        print("✅ .gitignore 已正确配置")
        return True

# 使用示例
if __name__ == "__main__":
    secrets = SecretsManager()
    
    # 验证 secrets
    required = [
        "TG_BOT_TOKEN",
        "TG_CHAT_ID",
        "ETHERSCAN_API_KEY",
        "OPENAI_API_KEY"
    ]
    secrets.validate_required_secrets(required)
    
    # 检查 .gitignore
    secrets.check_gitignore()
```

### .env 模板
```bash
# .env.example
# 复制此文件为 .env 并填入实际值

# Telegram
TG_BOT_TOKEN=your_bot_token_here
TG_CHAT_ID=your_chat_id_here

# Blockchain APIs
ETHERSCAN_API_KEY=your_etherscan_key
BSCSCAN_API_KEY=your_bscscan_key
INFURA_API_KEY=your_infura_key

# AI APIs
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key

# Database
DATABASE_URL=sqlite:///data/scanner.db
REDIS_URL=redis://localhost:6379/0

# Security
ENCRYPTION_KEY=generate_a_strong_key_here
JWT_SECRET=generate_another_strong_key_here
```

---

## 二、敏感数据加密

### 对称加密
```python
# src/encryption.py
from cryptography.fernet import Fernet
import base64
import os
from pathlib import Path

class EncryptionManager:
    """加密管理器"""
    
    def __init__(self, key: str = None):
        if key:
            self.key = key.encode() if isinstance(key, str) else key
        else:
            # 从环境变量获取
            env_key = os.environ.get("ENCRYPTION_KEY")
            if env_key:
                self.key = env_key.encode()
            else:
                # 生成新 key（仅用于测试）
                self.key = Fernet.generate_key()
                print("⚠️  使用临时加密 key，请配置 ENCRYPTION_KEY")
        
        self.fernet = Fernet(self.key)
    
    @staticmethod
    def generate_key() -> str:
        """生成新的加密 key"""
        return Fernet.generate_key().decode()
    
    def encrypt(self, data: str) -> str:
        """加密字符串"""
        encrypted = self.fernet.encrypt(data.encode())
        return encrypted.decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """解密字符串"""
        decrypted = self.fernet.decrypt(encrypted_data.encode())
        return decrypted.decode()
    
    def encrypt_file(self, file_path: str, output_path: str = None):
        """加密文件"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        data = path.read_bytes()
        encrypted = self.fernet.encrypt(data)
        
        output = output_path or f"{file_path}.encrypted"
        Path(output).write_bytes(encrypted)
        
        print(f"✅ 文件已加密: {output}")
    
    def decrypt_file(self, encrypted_path: str, output_path: str = None):
        """解密文件"""
        path = Path(encrypted_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {encrypted_path}")
        
        encrypted_data = path.read_bytes()
        decrypted = self.fernet.decrypt(encrypted_data)
        
        if output_path:
            output = output_path
        else:
            output = str(path).replace('.encrypted', '')
        
        Path(output).write_bytes(decrypted)
        print(f"✅ 文件已解密: {output}")

# 使用示例
if __name__ == "__main__":
    # 生成 key
    new_key = EncryptionManager.generate_key()
    print(f"新加密 key: {new_key}")
    
    # 使用加密
    encryptor = EncryptionManager(new_key)
    
    secret = "my_api_key_12345"
    encrypted = encryptor.encrypt(secret)
    print(f"加密: {encrypted}")
    
    decrypted = encryptor.decrypt(encrypted)
    print(f"解密: {decrypted}")
```

---

## 三、依赖漏洞扫描

### Python 依赖扫描
```bash
# 安装工具
pip install safety pip-audit bandit

# 检查已知漏洞
pip-audit
safety check

# 生成报告
pip-audit --format json > reports/pip_audit.json
safety check --json > reports/safety.json
```

### 自动化扫描脚本
```python
# scripts/security_scan.py
import subprocess
import json
from pathlib import Path

class SecurityScanner:
    """安全扫描器"""
    
    def __init__(self):
        self.report_dir = Path("reports/security")
        self.report_dir.mkdir(parents=True, exist_ok=True)
    
    def run_pip_audit(self) -> dict:
        """运行 pip-audit"""
        try:
            result = subprocess.run(
                ["pip-audit", "--format", "json"],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.stdout:
                vulnerabilities = json.loads(result.stdout)
            else:
                vulnerabilities = []
            
            report_path = self.report_dir / "pip_audit.json"
            with open(report_path, 'w') as f:
                json.dump(vulnerabilities, f, indent=2)
            
            return {
                "tool": "pip-audit",
                "vulnerabilities": len(vulnerabilities),
                "report": report_path
            }
        except Exception as e:
            return {"tool": "pip-audit", "error": str(e)}
    
    def run_bandit(self, target: str = "src/") -> dict:
        """运行 Bandit 静态分析"""
        try:
            result = subprocess.run(
                ["bandit", "-r", target, "-f", "json"],
                capture_output=True,
                text=True,
                timeout=120
            )
            
            data = json.loads(result.stdout) if result.stdout else {}
            issues = data.get("results", [])
            
            report_path = self.report_dir / "bandit.json"
            with open(report_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            return {
                "tool": "bandit",
                "issues": len(issues),
                "report": report_path,
                "high": len([i for i in issues if i.get("issue_severity") == "HIGH"]),
                "medium": len([i for i in issues if i.get("issue_severity") == "MEDIUM"]),
                "low": len([i for i in issues if i.get("issue_severity") == "LOW"])
            }
        except Exception as e:
            return {"tool": "bandit", "error": str(e)}
    
    def check_secrets_in_git(self) -> dict:
        """检查 git 历史中的 secrets"""
        patterns = [
            r'sk-[a-zA-Z0-9]{48}',  # OpenAI key
            r'AKIA[0-9A-Z]{16}',     # AWS access key
            r'[0-9]+:[A-Za-z0-9_-]{35}',  # Telegram bot token
            r'-----BEGIN (RSA |EC )?PRIVATE KEY-----'
        ]
        
        issues = []
        for pattern in patterns:
            result = subprocess.run(
                ["git", "grep", "-n", pattern, "HEAD"],
                capture_output=True,
                text=True
            )
            
            if result.stdout:
                issues.extend(result.stdout.strip().split('\n'))
        
        return {
            "tool": "git-secrets-check",
            "issues": len(issues),
            "matches": issues[:10]  # 只显示前 10 个
        }
    
    def run_all(self):
        """运行所有安全扫描"""
        print("🔍 开始安全扫描...\n")
        
        results = [
            self.run_pip_audit(),
            self.run_bandit(),
            self.check_secrets_in_git()
        ]
        
        print("安全扫描结果:")
        for result in results:
            if "error" in result:
                print(f"  ❌ {result['tool']}: {result['error']}")
            else:
                print(f"  ✅ {result['tool']}: {result}")
        
        return results

# 使用示例
if __name__ == "__main__":
    scanner = SecurityScanner()
    scanner.run_all()
```

---

## 四、访问控制

### API 认证
```python
# src/auth.py
from functools import wraps
from flask import request, jsonify
import jwt
import os
from datetime import datetime, timedelta

class AuthManager:
    """认证管理器"""
    
    def __init__(self):
        self.secret = os.environ.get("JWT_SECRET", "change-me-in-production")
    
    def generate_token(self, user_id: str, expires_hours: int = 24) -> str:
        """生成 JWT token"""
        payload = {
            "user_id": user_id,
            "exp": datetime.utcnow() + timedelta(hours=expires_hours),
            "iat": datetime.utcnow()
        }
        
        return jwt.encode(payload, self.secret, algorithm="HS256")
    
    def verify_token(self, token: str) -> dict:
        """验证 JWT token"""
        try:
            payload = jwt.decode(token, self.secret, algorithms=["HS256"])
            return {"valid": True, "payload": payload}
        except jwt.ExpiredSignatureError:
            return {"valid": False, "error": "Token expired"}
        except jwt.InvalidTokenError:
            return {"valid": False, "error": "Invalid token"}

# Flask 装饰器

def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({"error": "No authorization header"}), 401
        
        try:
            token = auth_header.split(" ")[1]  # Bearer <token>
        except:
            return jsonify({"error": "Invalid authorization header"}), 401
        
        auth = AuthManager()
        result = auth.verify_token(token)
        
        if not result["valid"]:
            return jsonify({"error": result["error"]}), 401
        
        request.user = result["payload"]
        return f(*args, **kwargs)
    
    return decorated

# 使用示例
# @app.route('/api/scan')
# @require_auth
# def scan_contract():
#     return jsonify({"user": request.user})
```

### IP 白名单
```python
# src/ip_whitelist.py
from flask import request, jsonify
import os

class IPWhitelist:
    """IP 白名单"""
    
    def __init__(self):
        whitelist_str = os.environ.get("IP_WHITELIST", "127.0.0.1,::1")
        self.whitelist = [ip.strip() for ip in whitelist_str.split(',')]
    
    def is_allowed(self, ip: str) -> bool:
        """检查 IP 是否允许"""
        return ip in self.whitelist
    
    def check_request(self) -> tuple[bool, str]:
        """检查当前请求"""
        ip = request.remote_addr
        if not self.is_allowed(ip):
            return False, f"IP not whitelisted: {ip}"
        return True, "ok"

def require_ip_whitelist(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        whitelist = IPWhitelist()
        allowed, message = whitelist.check_request()
        
        if not allowed:
            return jsonify({"error": message}), 403
        
        return f(*args, **kwargs)
    
    return decorated
```

---

## 五、日志脱敏

### 敏感信息过滤
```python
# src/log_sanitizer.py
import re
import logging

class SensitiveDataFilter(logging.Filter):
    """敏感数据过滤器"""
    
    PATTERNS = [
        # API keys
        (r'sk-[a-zA-Z0-9]{48}', 'sk-***'),
        (r'AKIA[0-9A-Z]{16}', 'AKIA***'),
        (r'[0-9]+:[A-Za-z0-9_-]{35}', '***:***'),  # Telegram token
        
        # Email
        (r'[\w\.-]+@[\w\.-]+\.\w+', '***@***.***'),
        
        # IP addresses (保留最后一段)
        (r'\b(\d+\.\d+\.\d+)\.\d+\b', r'\1.***'),
        
        # Private keys
        (r'-----BEGIN .* PRIVATE KEY-----.*?-----END .* PRIVATE KEY-----',
         '-----BEGIN PRIVATE KEY-----***-----END PRIVATE KEY-----'),
    ]
    
    def filter(self, record):
        """过滤日志记录"""
        if hasattr(record, 'msg'):
            msg = str(record.msg)
            for pattern, replacement in self.PATTERNS:
                msg = re.sub(pattern, replacement, msg, flags=re.DOTALL)
            record.msg = msg
        return True

# 使用示例
logger = logging.getLogger(__name__)
logger.addFilter(SensitiveDataFilter())

# 现在这条日志会自动脱敏
logger.info("Using API key: sk-1234567890abcdef...")
```

---

## 六、安全检查清单

### Secrets
- [ ] 所有 API keys 都在环境变量中
- [ ] .env 已加入 .gitignore
- [ ] 无 hardcoded secrets
- [ ] 生产环境使用不同的 secrets
- [ ] 定期轮换关键 secrets

### 依赖
- [ ] 每月运行 pip-audit
- [ ] 每周更新依赖
- [ ] 无已知高危漏洞
- [ ] requirements.txt 已锁定版本

### 代码
- [ ] subprocess 不使用 shell=True
- [ ] SQL 使用参数化查询
- [ ] 文件路径已验证
- [ ] 日志已脱敏
- [ ] 错误信息不泄露内部细节

### 访问控制
- [ ] 敏感 API 需要认证
- [ ] 管理接口有 IP 白名单
- [ ] JWT secret 足够强
- [ ] token 有过期时间

---

## 七、快速扫描命令

```bash
# 1. 扫描 Python 依赖漏洞
pip-audit
safety check

# 2. 扫描代码安全问题
bandit -r src/

# 3. 检查 secrets
python scripts/security_scan.py

# 4. 检查 .env 是否泄露
find . -name ".env" -not -path "./.git/*"

# 5. 检查 git 历史中的 secrets
git grep -n "sk-\|AKIA\|-----BEGIN.*PRIVATE KEY-----" HEAD
```

---

## 八、快速部署

```bash
# 1. 安装依赖
pip install cryptography python-dotenv pyjwt safety pip-audit bandit

# 2. 生成加密 key
python -c "from src.encryption import EncryptionManager; print(EncryptionManager.generate_key())"

# 3. 配置 .env
cp .env.example .env
# 编辑 .env 填入实际值

# 4. 运行安全扫描
python scripts/security_scan.py

# 5. 验证 secrets
python src/secrets_manager.py
```
