"""
勒索病毒模拟器 - 弹窗界面
全屏置顶显示勒索信息，增加课堂演示的真实感和紧迫感

退出方式: 连续快速按 Ctrl+Shift+Q 三次（培训专用安全退出）
"""
import sys
import json
import time
import hashlib
import platform
from pathlib import Path
from datetime import datetime, timedelta

try:
    import tkinter as tk
    from tkinter import font as tkfont
except ImportError:
    print("[错误] 需要 tkinter，请安装 Python 时勾选 tcl/tk")
    sys.exit(1)

from config import POPUP_CONFIG, generate_victim_id, generate_decrypt_key


class RansomPopup:
    """勒索弹窗界面"""

    def __init__(self):
        self.victim_id = generate_victim_id()
        self.file_count = 0
        self.decrypt_key = generate_decrypt_key(self.victim_id)
        self._load_config()
        self.exit_count = 0
        self.last_exit_press = 0
        self.countdown_end = datetime.now() + timedelta(hours=POPUP_CONFIG["countdown_hours"])
        self._build_gui()

    def _load_config(self):
        """从配置文件加载（由加密器写入）"""
        cfg_path = Path(__file__).parent / "popup_config.json"
        if cfg_path.exists():
            try:
                data = json.loads(cfg_path.read_text(encoding='utf-8'))
                self.victim_id = data.get("victim_id", self.victim_id)
                self.file_count = data.get("file_count", self.file_count)
                self.decrypt_key = data.get("decrypt_key", self.decrypt_key)
            except:
                pass

    def _build_gui(self):
        """构建弹窗界面"""
        cfg = POPUP_CONFIG
        self.root = tk.Tk()
        self.root.title(cfg["title"])
        self.root.geometry(f"{cfg['width']}x{cfg['height']}")
        self.root.configure(bg=cfg["bg_color"])
        self.root.resizable(False, False)

        # 置顶 + 全屏
        self.root.attributes('-topmost', True)
        try:
            self.root.state('zoomed')
        except:
            self.root.attributes('-fullscreen', True)

        # 禁止关闭
        self.root.protocol("WM_DELETE_WINDOW", lambda: None)

        # 主容器
        main = tk.Frame(self.root, bg=cfg["bg_color"])
        main.pack(fill='both', expand=True, padx=30, pady=20)

        # ===== 标题区 =====
        header = tk.Frame(main, bg=cfg["bg_color"])
        header.pack(fill='x', pady=(10, 15))

        skull = tk.Label(header, text="☠️", font=('Segoe UI Emoji', 60),
                         bg=cfg["bg_color"], fg=cfg["fg_color"])
        skull.pack()

        title = tk.Label(header, text="YOUR FILES HAVE BEEN ENCRYPTED",
                         font=('Consolas', 28, 'bold'),
                         bg=cfg["bg_color"], fg=cfg["fg_color"])
        title.pack(pady=(5, 0))

        subtitle = tk.Label(header, text="你的文件已被加密",
                            font=('Microsoft YaHei', 16),
                            bg=cfg["bg_color"], fg="#ff6666")
        subtitle.pack()

        # ===== 警告框 =====
        warn_frame = tk.Frame(main, bg="#330000", highlightbackground="#ff0000",
                              highlightthickness=2)
        warn_frame.pack(fill='x', pady=10, padx=20)

        warn_text = (
            "⚠️  WARNING / 警告  ⚠️\n\n"
            "你的重要文件（文档、图片、数据库等）已被加密。\n"
            "加密算法: AES-256 + RSA-2048\n\n"
            "Your important files have been encrypted.\n"
            "Do NOT restart your computer or try to decrypt files yourself!"
        )
        tk.Label(warn_frame, text=warn_text,
                 font=('Consolas', 12), bg="#330000", fg="#ffffff",
                 justify='center', wraplength=700).pack(pady=15, padx=15)

        # ===== 倒计时 =====
        countdown_frame = tk.Frame(main, bg=cfg["bg_color"])
        countdown_frame.pack(fill='x', pady=10)

        tk.Label(countdown_frame, text="TIME REMAINING / 剩余时间",
                 font=('Consolas', 14, 'bold'),
                 bg=cfg["bg_color"], fg=cfg["accent_color"]).pack()

        self.countdown_label = tk.Label(countdown_frame, text="72:00:00",
                                        font=('Consolas', 48, 'bold'),
                                        bg=cfg["bg_color"], fg=cfg["fg_color"])
        self.countdown_label.pack(pady=5)

        tk.Label(countdown_frame,
                 text="超时后赎金翻倍，7天后密钥将被永久删除",
                 font=('Microsoft YaHei', 11),
                 bg=cfg["bg_color"], fg="#ff8888").pack()

        # ===== 信息区 =====
        info_frame = tk.Frame(main, bg="#1a1a1a", highlightbackground="#444",
                              highlightthickness=1)
        info_frame.pack(fill='x', pady=10, padx=20)

        info_items = [
            ("Victim ID / 受害者ID", self.victim_id),
            ("Encrypted Files / 已加密文件", f"{self.file_count} files"),
            ("Ransom / 赎金", "10 BTC (~$350,000 USD)"),
            ("Bitcoin Address", "bc1q" + hashlib.md5(self.victim_id.encode()).hexdigest()[:32]),
        ]

        for label, value in info_items:
            row = tk.Frame(info_frame, bg="#1a1a1a")
            row.pack(fill='x', padx=15, pady=3)
            tk.Label(row, text=f"{label}:", font=('Consolas', 11),
                     bg="#1a1a1a", fg="#888", width=28, anchor='w').pack(side='left')
            tk.Label(row, text=value, font=('Consolas', 11, 'bold'),
                     bg="#1a1a1a", fg=cfg["accent_color"], anchor='w').pack(side='left')

        # ===== 支付说明 =====
        pay_frame = tk.Frame(main, bg="#220000", highlightbackground="#ff0000",
                             highlightthickness=1)
        pay_frame.pack(fill='x', pady=10, padx=20)

        pay_text = (
            "HOW TO PAY / 如何支付:\n"
            "1. 购买 10 BTC\n"
            "2. 转账到上方比特币地址\n"
            "3. 发送交易截图到: decrypt@protonmail.com\n"
            "4. 24小时内收到解密工具"
        )
        tk.Label(pay_frame, text=pay_text, font=('Consolas', 11),
                 bg="#220000", fg="#ffaaaa", justify='left').pack(pady=12, padx=15)

        # ===== 底部状态栏 =====
        footer = tk.Frame(self.root, bg="#0a0a0a")
        footer.pack(fill='x', side='bottom')

        tk.Label(footer,
                 text=f"Hostname: {platform.node()}  |  "
                      f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  |  "
                      f"ID: {self.victim_id}",
                 font=('Consolas', 9), bg="#0a0a0a", fg="#444").pack(side='left', padx=10, pady=5)

        tk.Label(footer,
                 text=POPUP_CONFIG["decrypt_hint"],
                 font=('Consolas', 9), bg="#0a0a0a", fg="#333").pack(side='right', padx=10, pady=5)

        # ===== 安全退出快捷键 =====
        self.root.bind('<Control-Shift-Q>', self._exit_attempt)
        self.root.bind('<Control-Shift-q>', self._exit_attempt)
        self.root.bind('<Control-Shift-X>', self._exit_attempt)
        self.root.bind('<Control-Shift-x>', self._exit_attempt)

        # 启动倒计时更新
        self._update_countdown()

    def _update_countdown(self):
        """更新倒计时显示"""
        remaining = self.countdown_end - datetime.now()
        if remaining.total_seconds() <= 0:
            self.countdown_label.config(text="00:00:00", fg="#ff0000")
            return
        hours, rem = divmod(int(remaining.total_seconds()), 3600)
        minutes, seconds = divmod(rem, 60)
        time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        self.countdown_label.config(text=time_str)
        # 最后24小时变红
        if remaining.total_seconds() < 86400:
            self.countdown_label.config(fg="#ff0000")
        self.root.after(1000, self._update_countdown)

    def _exit_attempt(self, event=None):
        """安全退出机制：3秒内按3次Ctrl+Shift+Q"""
        now = time.time()
        if now - self.last_exit_press > 2.0:
            self.exit_count = 0
        self.last_exit_press = now
        self.exit_count += 1
        if self.exit_count >= 3:
            self.root.destroy()
        else:
            # 显示提示
            remaining = 3 - self.exit_count
            self.countdown_label.config(
                text=f"Exit: press {remaining} more time(s)",
                fg="#ffcc00"
            )

    def run(self):
        """启动弹窗"""
        self.root.mainloop()


def main():
    popup = RansomPopup()
    popup.run()


if __name__ == "__main__":
    main()
