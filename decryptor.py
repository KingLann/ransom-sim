"""
勒索病毒模拟器 - 解密恢复工具
用于恢复被模拟勒索程序加密的文件，并清理所有残留

用法:
  decryptor.exe --target C:\\TestFiles --key <密钥>
  decryptor.exe --target C:\\TestFiles --from-c2 192.168.100.10
  decryptor.exe --target C:\\TestFiles --from-c2 192.168.100.10 --full-cleanup
"""
import os
import sys
import json
import argparse
import logging
from pathlib import Path
from datetime import datetime

from config import (
    MARKER, MARKER_BYTES, MASTER_PASSWORD_BYTES,
    generate_decrypt_key, derive_fernet_key,
)

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)
log = logging.getLogger("DECRYPTOR")


def fetch_key_from_c2(c2_host: str, c2_port: int, victim_id: str) -> str:
    """从C2服务器自动获取解密密钥"""
    import urllib.request
    url = f"http://{c2_host}:{c2_port}/api/key/{victim_id}"
    log.info(f"正在从C2获取密钥: {url}")
    try:
        req = urllib.request.Request(url)
        resp = urllib.request.urlopen(req, timeout=10)
        data = json.loads(resp.read().decode())
        if "decrypt_key" in data:
            log.info(f"密钥获取成功: {data['decrypt_key'][:8]}...")
            return data["decrypt_key"]
        else:
            log.error(f"C2返回错误: {data}")
            return None
    except Exception as e:
        log.error(f"无法连接C2服务器: {e}")
        return None


def read_victim_id(target_dir: Path) -> str:
    """从多个来源自动查找 victim_id"""
    # 来源1: .encrypted 文件头
    marker_len = len(MARKER_BYTES)
    for f in target_dir.rglob("*.encrypted"):
        try:
            data = f.read_bytes()
            if data[:marker_len] == MARKER_BYTES:
                vid = data[marker_len:marker_len + 16].decode('ascii')
                log.info(f"从加密文件 {f.name} 读取到 victim_id: {vid}")
                return vid
        except:
            continue
    # 来源2: 标记文件 %TEMP%\RANSOMSIM_MARKER\identity.json
    marker_file = Path(os.environ.get("TEMP", "C:\\Windows\\Temp")) / "RANSOMSIM_MARKER" / "identity.json"
    if marker_file.exists():
        try:
            data = json.loads(marker_file.read_text(encoding='utf-8'))
            vid = data.get("victim_id", "")
            if vid:
                log.info(f"从标记文件读取到 victim_id: {vid}")
                return vid
        except:
            pass
    # 来源3: 遥测文件
    tel_file = target_dir / "ransom_sim_telemetry.json"
    if tel_file.exists():
        try:
            data = json.loads(tel_file.read_text(encoding='utf-8'))
            vid = data.get("victim_id", "")
            if vid:
                log.info(f"从遥测文件读取到 victim_id: {vid}")
                return vid
        except:
            pass
    # 来源4: 勒索信
    for name in ["README_FOR_DECRYPT.txt", "HOW_TO_DECRYPT.txt"]:
        note_file = target_dir / name
        if note_file.exists():
            try:
                content = note_file.read_text(encoding='utf-8')
                for line in content.split('\n'):
                    if 'Victim ID' in line or '受害者ID' in line:
                        vid = line.split(':')[-1].strip()
                        if vid and len(vid) == 16:
                            log.info(f"从勒索信 {name} 读取到 victim_id: {vid}")
                            return vid
            except:
                pass
    return None


class RansomwareDecryptor:
    """解密恢复工具"""

    def __init__(self, target_dir: str, decrypt_key: str):
        self.target_dir = Path(target_dir).resolve()
        self.decrypt_key = decrypt_key
        self.restored = 0
        self.failed = 0
        self.cleaned = False

    def run(self, full_cleanup: bool = False):
        """执行完整恢复流程"""
        self.full_cleanup = full_cleanup
        self._print_banner()
        self._restore_files()
        if full_cleanup:
            self._full_cleanup()
        self._print_summary()

    def _print_banner(self):
        print(f"""
[DECRYPTOR] Ransomware Simulator - Decryptor
  Target : {self.target_dir}
  Key    : {self.decrypt_key[:8]}...{self.decrypt_key[-4:]}
  Cleanup: {self.full_cleanup}
""")

    # ============================================================
    # 文件恢复
    # ============================================================
    def _restore_files(self):
        """扫描并恢复所有 .encrypted 文件"""
        log.info(f"开始扫描加密文件: {self.target_dir}")
        encrypted_files = list(self.target_dir.rglob("*.encrypted"))
        log.info(f"发现 {len(encrypted_files)} 个加密文件")
        if not encrypted_files:
            log.info("没有找到加密文件，无需恢复")
            return
        for fp in encrypted_files:
            self._restore_single(fp)
        log.info(f"恢复完成: 成功 {self.restored}, 失败 {self.failed}")

    def _restore_single(self, filepath: Path) -> bool:
        """恢复单个文件"""
        try:
            data = filepath.read_bytes()
            # 验证文件头
            marker_len = len(MARKER_BYTES)
            if data[:marker_len] != MARKER_BYTES:
                log.warning(f"跳过非模拟加密文件: {filepath.name}")
                self.failed += 1
                return False
            # 提取 victim_id(16B) + salt(16B) + encrypted_data
            victim_id = data[marker_len:marker_len + 16].decode('ascii')
            salt = data[marker_len + 16:marker_len + 32]
            encrypted = data[marker_len + 32:]
            # 用 victim_id + decrypt_key 派生密钥并解密
            fernet = derive_fernet_key(salt, victim_id, self.decrypt_key)
            decrypted = fernet.decrypt(encrypted)
            # 恢复原始文件
            original_path = filepath.with_suffix("")
            original_path.write_bytes(decrypted)
            # 删除加密文件
            os.remove(filepath)
            self.restored += 1
            log.info(f"已恢复: {original_path.name}")
            return True
        except Exception as e:
            log.error(f"恢复失败 {filepath.name}: {e}")
            self.failed += 1
            return False

    # ============================================================
    # 完整清理
    # ============================================================
    def _full_cleanup(self):
        """清理所有模拟残留"""
        log.info("开始完整清理...")
        if sys.platform == 'win32':
            self._cleanup_registry()
            self._cleanup_scheduled_task()
        self._cleanup_ransom_notes()
        self._cleanup_telemetry()
        self._cleanup_marker()
        self.cleaned = True
        log.info("完整清理完成")

    def _cleanup_registry(self):
        cmd = ('reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run"'
               ' /v "WindowsUpdateService" /f')
        rc = os.system(cmd)
        log.info(f"注册表清理: {'成功' if rc == 0 else '未找到或已清理'}")

    def _cleanup_scheduled_task(self):
        cmd = 'schtasks /delete /tn "Microsoft\\Windows\\UpdateService" /f'
        rc = os.system(cmd)
        log.info(f"计划任务清理: {'成功' if rc == 0 else '未找到或已清理'}")

    def _cleanup_ransom_notes(self):
        patterns = ["README_FOR_DECRYPT.txt", "HOW_TO_DECRYPT.txt"]
        desktop = Path.home() / "Desktop"
        removed = 0
        for loc in [self.target_dir, desktop]:
            for pattern in patterns:
                for f in loc.glob(pattern):
                    try:
                        f.unlink()
                        removed += 1
                        log.info(f"已删除勒索信: {f}")
                    except:
                        pass
        log.info(f"勒索信清理: 删除 {removed} 个文件")

    def _cleanup_telemetry(self):
        tel = self.target_dir / "ransom_sim_telemetry.json"
        if tel.exists():
            tel.unlink()
            log.info(f"已删除遥测数据: {tel}")

    def _cleanup_marker(self):
        """删除身份标记文件"""
        import shutil
        marker_dir = Path(os.environ.get("TEMP", "C:\\Windows\\Temp")) / "RANSOMSIM_MARKER"
        if marker_dir.exists():
            shutil.rmtree(marker_dir, ignore_errors=True)
            log.info(f"已删除标记目录: {marker_dir}")

    def _print_summary(self):
        print(f"""
[RESULT] Restored : {self.restored}
[RESULT] Failed   : {self.failed}
[RESULT] Cleaned  : {self.cleaned}
""")


def main():
    parser = argparse.ArgumentParser(
        description="Ransomware Simulator - Decryptor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  decryptor.exe --target C:\\TestFiles --key ABCD1234...
  decryptor.exe --target C:\\TestFiles --from-c2 192.168.100.10
  decryptor.exe --target C:\\TestFiles --from-c2 192.168.100.10 --full-cleanup
        """
    )
    parser.add_argument("--target", "-t", required=True, help="Target directory")
    parser.add_argument("--key", "-k", default=None, help="Decrypt key (manual)")
    parser.add_argument("--victim-id", default=None, help="Victim ID (manual, use with --from-c2)")
    parser.add_argument("--from-c2", default=None, metavar="C2_HOST",
                        help="Auto fetch key from C2 server (e.g. 192.168.100.10)")
    parser.add_argument("--c2-port", type=int, default=8443, help="C2 server port (default 8443)")
    parser.add_argument("--full-cleanup", action="store_true",
                        help="Also clean registry, scheduled tasks, ransom notes")

    args = parser.parse_args()
    decrypt_key = args.key

    # 自动从C2获取密钥
    if not decrypt_key and args.from_c2:
        target = Path(args.target).resolve()
        # 优先用 --victim-id，否则从文件读取
        victim_id = args.victim_id
        if not victim_id:
            victim_id = read_victim_id(target)
        if not victim_id:
            print("[ERROR] Cannot determine victim_id")
            print("  Options:")
            print("    1. Specify --victim-id <ID> (use --list-keys to see available IDs)")
            print("    2. Specify --key <KEY> directly")
            print("    3. Run from the directory containing .encrypted files")
            sys.exit(1)
        decrypt_key = fetch_key_from_c2(args.from_c2, args.c2_port, victim_id)
        if not decrypt_key:
            print(f"[ERROR] Failed to fetch key for victim_id: {victim_id}")
            print("  Use --list-keys to see all available keys")
            sys.exit(1)

    if not decrypt_key:
        print("[ERROR] No decrypt key. Use --key or --from-c2")
        parser.print_help()
        sys.exit(1)

    decryptor = RansomwareDecryptor(args.target, decrypt_key)
    decryptor.run(full_cleanup=args.full_cleanup)


if __name__ == "__main__":
    main()
