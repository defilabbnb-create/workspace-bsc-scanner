---
name: backup-recovery
description: "数据备份恢复：保护关键数据，快速恢复。适用于任何需要数据保护的项目。"
---

# 数据备份恢复 (Backup & Recovery)

保护关键数据，确保灾难恢复能力。

## 何时触发
- 定期自动备份
- 部署前手动备份
- 数据迁移
- 灾难恢复
- 用户说"备份"、"恢复"、"迁移"

---

## 一、可直接执行的脚本
- `scripts/backup_scanner_db.py`：为当前项目的 `data/scanner.db` 创建时间戳备份到 `backups/`
- 用法：`python3 skills/backup-recovery/scripts/backup_scanner_db.py`

---

## 二、数据库备份

### SQLite 备份脚本
```python
# scripts/backup_db.py
import sqlite3
import shutil
from pathlib import Path
from datetime import datetime
import gzip

class DatabaseBackup:
    """数据库备份管理"""
    
    def __init__(self, db_path: str, backup_dir: str = "backups"):
        self.db_path = Path(db_path)
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(exist_ok=True)
    
    def create_backup(self, compress: bool = True) -> Path:
        """创建备份"""
        if not self.db_path.exists():
            raise FileNotFoundError(f"Database not found: {self.db_path}")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{self.db_path.stem}_{timestamp}.db"
        backup_path = self.backup_dir / backup_name
        
        # 使用 SQLite 的 backup API（安全，不会损坏）
        source = sqlite3.connect(str(self.db_path))
        dest = sqlite3.connect(str(backup_path))
        
        with dest:
            source.backup(dest)
        
        source.close()
        dest.close()
        
        print(f"✅ 备份创建: {backup_path}")
        
        # 压缩
        if compress:
            compressed_path = self.compress_backup(backup_path)
            backup_path.unlink()  # 删除未压缩版本
            return compressed_path
        
        return backup_path
    
    def compress_backup(self, backup_path: Path) -> Path:
        """压缩备份"""
        compressed_path = backup_path.with_suffix('.db.gz')
        
        with open(backup_path, 'rb') as f_in:
            with gzip.open(compressed_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        original_size = backup_path.stat().st_size / (1024 * 1024)
        compressed_size = compressed_path.stat().st_size / (1024 * 1024)
        ratio = (1 - compressed_size / original_size) * 100
        
        print(f"✅ 压缩完成: {original_size:.2f}MB → {compressed_size:.2f}MB ({ratio:.1f}% 减少)")
        
        return compressed_path
    
    def list_backups(self) -> list:
        """列出所有备份"""
        backups = sorted(self.backup_dir.glob(f"{self.db_path.stem}_*.db*"))
        
        result = []
        for backup in backups:
            size_mb = backup.stat().st_size / (1024 * 1024)
            result.append({
                "path": backup,
                "size_mb": round(size_mb, 2),
                "created": datetime.fromtimestamp(backup.stat().st_mtime)
            })
        
        return result
    
    def restore_backup(self, backup_path: Path, target_path: Path = None):
        """恢复备份"""
        if not backup_path.exists():
            raise FileNotFoundError(f"Backup not found: {backup_path}")
        
        target = target_path or self.db_path
        
        # 如果是压缩文件，先解压
        if backup_path.suffix == '.gz':
            temp_path = backup_path.with_suffix('')
            with gzip.open(backup_path, 'rb') as f_in:
                with open(temp_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            backup_path = temp_path
        
        # 备份当前数据库
        if target.exists():
            backup_current = target.with_suffix('.db.before_restore')
            shutil.copy2(target, backup_current)
            print(f"✅ 当前数据库已备份到: {backup_current}")
        
        # 恢复
        shutil.copy2(backup_path, target)
        print(f"✅ 数据库已恢复: {target}")
        
        # 清理临时文件
        if backup_path.suffix == '':
            backup_path.unlink()
    
    def cleanup_old_backups(self, keep_days: int = 30):
        """清理旧备份"""
        cutoff = datetime.now().timestamp() - (keep_days * 86400)
        
        deleted = 0
        for backup in self.backup_dir.glob(f"{self.db_path.stem}_*.db*"):
            if backup.stat().st_mtime < cutoff:
                backup.unlink()
                deleted += 1
        
        print(f"✅ 清理了 {deleted} 个旧备份（保留 {keep_days} 天）")

# 使用示例
if __name__ == "__main__":
    backup = DatabaseBackup("data/scanner.db")
    
    # 创建备份
    backup_path = backup.create_backup(compress=True)
    
    # 列出备份
    backups = backup.list_backups()
    print(f"\n当前备份 ({len(backups)} 个):")
    for b in backups[-5:]:  # 最近 5 个
        print(f"  {b['path'].name} - {b['size_mb']}MB - {b['created']}")
    
    # 清理旧备份
    backup.cleanup_old_backups(keep_days=30)
```

---

## 二、配置文件备份

### 配置备份脚本
```python
# scripts/backup_config.py
import json
import shutil
from pathlib import Path
from datetime import datetime

class ConfigBackup:
    """配置文件备份"""
    
    def __init__(self, backup_dir: str = "backups/config"):
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # 需要备份的配置文件
        self.config_files = [
            ".env",
            "config.json",
            "config.yaml",
            "requirements.txt",
            "foundry.toml"
        ]
    
    def create_backup(self) -> Path:
        """创建配置备份"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"config_{timestamp}"
        backup_path = self.backup_dir / backup_name
        backup_path.mkdir(exist_ok=True)
        
        backed_up = []
        for config_file in self.config_files:
            source = Path(config_file)
            if source.exists():
                dest = backup_path / source.name
                shutil.copy2(source, dest)
                backed_up.append(config_file)
        
        # 创建备份清单
        manifest = {
            "timestamp": timestamp,
            "files": backed_up,
            "git_commit": self.get_git_commit()
        }
        
        with open(backup_path / "manifest.json", 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"✅ 配置备份创建: {backup_path}")
        print(f"   备份文件: {', '.join(backed_up)}")
        
        return backup_path
    
    def get_git_commit(self) -> str:
        """获取当前 Git commit"""
        import subprocess
        try:
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.stdout.strip()
        except:
            return "unknown"
    
    def restore_backup(self, backup_path: Path):
        """恢复配置备份"""
        if not backup_path.exists():
            raise FileNotFoundError(f"Backup not found: {backup_path}")
        
        # 读取清单
        manifest_path = backup_path / "manifest.json"
        if not manifest_path.exists():
            raise FileNotFoundError("Backup manifest not found")
        
        with open(manifest_path) as f:
            manifest = json.load(f)
        
        # 恢复文件
        for config_file in manifest["files"]:
            source = backup_path / Path(config_file).name
            dest = Path(config_file)
            
            # 备份当前文件
            if dest.exists():
                backup_current = dest.with_suffix(dest.suffix + '.before_restore')
                shutil.copy2(dest, backup_current)
            
            shutil.copy2(source, dest)
            print(f"✅ 恢复: {config_file}")
        
        print(f"\n✅ 配置已恢复 (Git commit: {manifest['git_commit']})")

# 使用示例
if __name__ == "__main__":
    backup = ConfigBackup()
    
    # 创建备份
    backup_path = backup.create_backup()
    
    # 恢复备份（示例）
    # backup.restore_backup(backup_path)
```

---

## 三、云存储备份

### S3/OSS 上传
```python
# scripts/upload_to_cloud.py
import boto3
from pathlib import Path
from datetime import datetime

class CloudBackup:
    """云存储备份"""
    
    def __init__(self, bucket_name: str, region: str = "us-east-1"):
        self.s3 = boto3.client('s3', region_name=region)
        self.bucket_name = bucket_name
    
    def upload_file(self, local_path: Path, remote_key: str = None):
        """上传文件到 S3"""
        if not local_path.exists():
            raise FileNotFoundError(f"File not found: {local_path}")
        
        if remote_key is None:
            timestamp = datetime.now().strftime("%Y%m%d")
            remote_key = f"backups/{timestamp}/{local_path.name}"
        
        print(f"⬆️  上传: {local_path} → s3://{self.bucket_name}/{remote_key}")
        
        self.s3.upload_file(
            str(local_path),
            self.bucket_name,
            remote_key,
            ExtraArgs={'StorageClass': 'STANDARD_IA'}  # 低频访问存储
        )
        
        print(f"✅ 上传完成")
        return remote_key
    
    def download_file(self, remote_key: str, local_path: Path):
        """从 S3 下载文件"""
        print(f"⬇️  下载: s3://{self.bucket_name}/{remote_key} → {local_path}")
        
        self.s3.download_file(
            self.bucket_name,
            remote_key,
            str(local_path)
        )
        
        print(f"✅ 下载完成")
    
    def list_backups(self, prefix: str = "backups/") -> list:
        """列出云端备份"""
        response = self.s3.list_objects_v2(
            Bucket=self.bucket_name,
            Prefix=prefix
        )
        
        backups = []
        for obj in response.get('Contents', []):
            backups.append({
                "key": obj['Key'],
                "size_mb": obj['Size'] / (1024 * 1024),
                "last_modified": obj['LastModified']
            })
        
        return backups
    
    def cleanup_old_backups(self, prefix: str = "backups/", keep_days: int = 90):
        """清理旧备份"""
        from datetime import timedelta
        
        cutoff = datetime.now() - timedelta(days=keep_days)
        
        backups = self.list_backups(prefix)
        deleted = 0
        
        for backup in backups:
            if backup['last_modified'].replace(tzinfo=None) < cutoff:
                self.s3.delete_object(
                    Bucket=self.bucket_name,
                    Key=backup['key']
                )
                deleted += 1
        
        print(f"✅ 清理了 {deleted} 个旧备份（保留 {keep_days} 天）")

# 使用示例
if __name__ == "__main__":
    import os
    
    # 需要配置 AWS credentials
    cloud = CloudBackup(
        bucket_name=os.environ.get("S3_BUCKET", "my-backups"),
        region="us-east-1"
    )
    
    # 上传备份
    local_backup = Path("backups/scanner_20260307_120000.db.gz")
    if local_backup.exists():
        cloud.upload_file(local_backup)
    
    # 列出云端备份
    backups = cloud.list_backups()
    print(f"\n云端备份 ({len(backups)} 个):")
    for b in backups[-5:]:
        print(f"  {b['key']} - {b['size_mb']:.2f}MB - {b['last_modified']}")
```

---

## 四、自动备份任务

### Cron 定时备份
```bash
# crontab -e

# 每天凌晨 2 点备份数据库
0 2 * * * cd /home/user/bsc-scanner && /home/user/bsc-scanner/venv/bin/python scripts/backup_db.py

# 每周日凌晨 3 点备份配置
0 3 * * 0 cd /home/user/bsc-scanner && /home/user/bsc-scanner/venv/bin/python scripts/backup_config.py

# 每天凌晨 4 点上传到云端
0 4 * * * cd /home/user/bsc-scanner && /home/user/bsc-scanner/venv/bin/python scripts/upload_to_cloud.py

# 每月 1 号清理旧备份
0 5 1 * * cd /home/user/bsc-scanner && /home/user/bsc-scanner/venv/bin/python scripts/cleanup_backups.py
```

### Python 定时任务
```python
# scripts/scheduled_backup.py
import schedule
import time
from backup_db import DatabaseBackup
from backup_config import ConfigBackup
from upload_to_cloud import CloudBackup

def daily_backup():
    """每日备份"""
    print(f"\n{'='*50}")
    print(f"开始每日备份 - {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*50}\n")
    
    # 备份数据库
    db_backup = DatabaseBackup("data/scanner.db")
    backup_path = db_backup.create_backup(compress=True)
    
    # 上传到云端
    try:
        cloud = CloudBackup("my-backups")
        cloud.upload_file(backup_path)
    except Exception as e:
        print(f"⚠️  云端上传失败: {e}")
    
    # 清理旧备份
    db_backup.cleanup_old_backups(keep_days=30)
    
    print(f"\n✅ 每日备份完成\n")

def weekly_backup():
    """每周备份"""
    print(f"\n{'='*50}")
    print(f"开始每周备份 - {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*50}\n")
    
    # 备份配置
    config_backup = ConfigBackup()
    config_backup.create_backup()
    
    print(f"\n✅ 每周备份完成\n")

# 配置定时任务
schedule.every().day.at("02:00").do(daily_backup)
schedule.every().sunday.at("03:00").do(weekly_backup)

if __name__ == "__main__":
    print("🚀 备份调度器已启动")
    print("  - 每日备份: 02:00")
    print("  - 每周备份: 周日 03:00")
    
    while True:
        schedule.run_pending()
        time.sleep(60)
```

---

## 五、灾难恢复演练

### 恢复测试脚本
```python
# scripts/test_recovery.py
import tempfile
import shutil
from pathlib import Path
from backup_db import DatabaseBackup

def test_recovery():
    """测试恢复流程"""
    print("🧪 开始恢复测试\n")
    
    # 1. 创建临时目录
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # 2. 复制当前数据库到临时目录
        original_db = Path("data/scanner.db")
        test_db = temp_path / "test.db"
        shutil.copy2(original_db, test_db)
        
        print(f"✅ 1. 创建测试环境: {test_db}")
        
        # 3. 创建备份
        backup = DatabaseBackup(str(test_db), str(temp_path / "backups"))
        backup_path = backup.create_backup(compress=False)
        
        print(f"✅ 2. 创建备份: {backup_path}")
        
        # 4. 模拟数据损坏
        test_db.unlink()
        print(f"✅ 3. 模拟数据损坏（删除数据库）")
        
        # 5. 恢复备份
        backup.restore_backup(backup_path, test_db)
        print(f"✅ 4. 恢复备份")
        
        # 6. 验证数据
        import sqlite3
        conn = sqlite3.connect(str(test_db))
        cursor = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
        table_count = cursor.fetchone()[0]
        conn.close()
        
        print(f"✅ 5. 验证数据: {table_count} 个表")
        
        if table_count > 0:
            print(f"\n🎉 恢复测试成功！")
            return True
        else:
            print(f"\n❌ 恢复测试失败：数据不完整")
            return False

if __name__ == "__main__":
    success = test_recovery()
    exit(0 if success else 1)
```

---

## 六、备份验证

### 备份完整性检查
```python
# scripts/verify_backup.py
import sqlite3
import gzip
from pathlib import Path

def verify_backup(backup_path: Path) -> bool:
    """验证备份完整性"""
    print(f"🔍 验证备份: {backup_path}")
    
    if not backup_path.exists():
        print(f"❌ 备份文件不存在")
        return False
    
    # 解压（如果需要）
    if backup_path.suffix == '.gz':
        temp_path = backup_path.with_suffix('')
        try:
            with gzip.open(backup_path, 'rb') as f_in:
                with open(temp_path, 'wb') as f_out:
                    f_out.write(f_in.read())
            backup_path = temp_path
        except Exception as e:
            print(f"❌ 解压失败: {e}")
            return False
    
    # 验证 SQLite 数据库
    try:
        conn = sqlite3.connect(str(backup_path))
        
        # 完整性检查
        cursor = conn.execute("PRAGMA integrity_check")
        result = cursor.fetchone()[0]
        
        if result != "ok":
            print(f"❌ 完整性检查失败: {result}")
            conn.close()
            return False
        
        # 统计表数量
        cursor = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
        table_count = cursor.fetchone()[0]
        
        # 统计总行数
        cursor = conn.execute("""
            SELECT SUM(cnt) FROM (
                SELECT COUNT(*) as cnt FROM contracts
                UNION ALL
                SELECT COUNT(*) FROM findings
            )
        """)
        total_rows = cursor.fetchone()[0] or 0
        
        conn.close()
        
        print(f"✅ 备份有效")
        print(f"   表数量: {table_count}")
        print(f"   总行数: {total_rows}")
        
        # 清理临时文件
        if backup_path.suffix == '':
            backup_path.unlink()
        
        return True
        
    except Exception as e:
        print(f"❌ 验证失败: {e}")
        return False

# 使用示例
if __name__ == "__main__":
    from backup_db import DatabaseBackup
    
    backup = DatabaseBackup("data/scanner.db")
    backups = backup.list_backups()
    
    if backups:
        latest = backups[-1]["path"]
        verify_backup(latest)
    else:
        print("❌ 没有找到备份文件")
```

---

## 七、快速恢复指南

### 完全恢复流程
```bash
#!/bin/bash
# scripts/full_recovery.sh

set -e

echo "🚨 开始灾难恢复流程"

# 1. 停止服务
echo "1. 停止服务..."
sudo systemctl stop scanner

# 2. 备份当前状态（如果存在）
if [ -f "data/scanner.db" ]; then
    echo "2. 备份当前状态..."
    cp data/scanner.db data/scanner.db.before_recovery
fi

# 3. 恢复数据库
echo "3. 恢复数据库..."
python scripts/backup_db.py --restore backups/scanner_latest.db.gz

# 4. 恢复配置
echo "4. 恢复配置..."
python scripts/backup_config.py --restore backups/config_latest/

# 5. 验证数据
echo "5. 验证数据..."
python scripts/verify_backup.py data/scanner.db

# 6. 启动服务
echo "6. 启动服务..."
sudo systemctl start scanner

# 7. 健康检查
echo "7. 健康检查..."
sleep 5
curl -f http://localhost:8080/health || exit 1

echo "✅ 恢复完成！"
```

---

## 八、备份策略建议

### 3-2-1 备份策略
- **3** 份副本（原始 + 2 份备份）
- **2** 种不同介质（本地 + 云端）
- **1** 份异地备份（云存储）

### 保留策略
- **每日备份**: 保留 30 天
- **每周备份**: 保留 90 天
- **每月备份**: 保留 1 年
- **年度备份**: 永久保留

### 备份检查清单
- [ ] 每日自动备份正常运行
- [ ] 备份文件完整性验证通过
- [ ] 云端备份同步成功
- [ ] 旧备份定期清理
- [ ] 每季度恢复演练

---

## 九、快速部署

```bash
# 1. 创建备份目录
mkdir -p backups/db backups/config

# 2. 配置自动备份
crontab -e
# 添加定时任务（见上文）

# 3. 测试备份
python scripts/backup_db.py
python scripts/backup_config.py

# 4. 测试恢复
python scripts/test_recovery.py

# 5. 配置云端备份（可选）
pip install boto3
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export S3_BUCKET=your_bucket
python scripts/upload_to_cloud.py
```
