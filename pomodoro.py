#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桌面番茄钟 - Pomodoro Timer
拟物风格 / Skeuomorphic Design
单文件可运行，仅依赖 Python 内置 tkinter
"""

import tkinter as tk
from tkinter import messagebox
import math
import sys
import threading

# ---------- 平台相关提示音 ----------
def play_beep():
    """尝试播放提示音，兼容 Windows / macOS / Linux"""
    if sys.platform == "win32":
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except Exception:
            pass
    else:
        # 打印响铃字符，部分终端会响铃
        print('\a', end='', flush=True)


# ---------- 配置常量 ----------
THEME = {
    "bg": "#F2F2F2",               # 窗口背景
    "clock_face": "#FFFFFF",       # 表盘面
    "clock_border": "#E0E0E0",     # 表盘外圈
    "shadow": "#D0D0D0",           # 阴影
    "progress_work": "#FF6B6B",    # 工作进度色（番茄红）
    "progress_short": "#4ECDC4",   # 短休息色（青绿）
    "progress_long": "#45B7D1",    # 长休息色（天蓝）
    "text_main": "#333333",        # 主文字
    "text_secondary": "#777777",   # 次要文字
    "button_bg": "#FFFFFF",
    "button_active": "#F0F0F0",
    "button_border": "#CCCCCC",
}

MODES = {
    "work":     {"label": "专注工作", "minutes": 25, "color": THEME["progress_work"]},
    "short":    {"label": "短休息",   "minutes": 5,  "color": THEME["progress_short"]},
    "long":     {"label": "长休息",   "minutes": 15, "color": THEME["progress_long"]},
}


class PomodoroTimer:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("番茄钟")
        self.root.geometry("420x580")
        self.root.resizable(False, False)
        self.root.configure(bg=THEME["bg"])

        # 状态
        self.current_mode = "work"
        self.remaining_seconds = MODES["work"]["minutes"] * 60
        self.is_running = False
        self.timer_id = None

        self._build_ui()
        self._draw_clock()

    # ---------- UI 构建 ----------
    def _build_ui(self):
        # 顶部标题
        self.title_label = tk.Label(
            self.root,
            text="番茄钟",
            font=("Microsoft YaHei", 20, "bold"),
            bg=THEME["bg"],
            fg=THEME["text_main"],
        )
        self.title_label.pack(pady=(20, 5))

        # 模式标签
        self.mode_label = tk.Label(
            self.root,
            text=MODES[self.current_mode]["label"],
            font=("Microsoft YaHei", 14),
            bg=THEME["bg"],
            fg=MODES[self.current_mode]["color"],
        )
        self.mode_label.pack(pady=(0, 10))

        # Canvas 表盘区域
        self.canvas = tk.Canvas(
            self.root,
            width=340,
            height=340,
            bg=THEME["bg"],
            highlightthickness=0,
        )
        self.canvas.pack(pady=10)

        # 绑定点击事件（点击表盘可开始/暂停）
        self.canvas.bind("<Button-1>", lambda e: self.toggle_timer())

        # 控制按钮区
        btn_frame = tk.Frame(self.root, bg=THEME["bg"])
        btn_frame.pack(pady=15)

        self.btn_toggle = tk.Button(
            btn_frame,
            text="开始",
            font=("Microsoft YaHei", 12),
            width=8,
            bg=THEME["button_bg"],
            activebackground=THEME["button_active"],
            fg=THEME["text_main"],
            relief="flat",
            bd=1,
            highlightbackground=THEME["button_border"],
            cursor="hand2",
            command=self.toggle_timer,
        )
        self.btn_toggle.pack(side=tk.LEFT, padx=8)

        self.btn_reset = tk.Button(
            btn_frame,
            text="重置",
            font=("Microsoft YaHei", 12),
            width=8,
            bg=THEME["button_bg"],
            activebackground=THEME["button_active"],
            fg=THEME["text_main"],
            relief="flat",
            bd=1,
            highlightbackground=THEME["button_border"],
            cursor="hand2",
            command=self.reset_timer,
        )
        self.btn_reset.pack(side=tk.LEFT, padx=8)

        # 模式切换区
        mode_frame = tk.Frame(self.root, bg=THEME["bg"])
        mode_frame.pack(pady=10)

        for key in ["work", "short", "long"]:
            btn = tk.Button(
                mode_frame,
                text=MODES[key]["label"],
                font=("Microsoft YaHei", 10),
                width=8,
                bg=THEME["button_bg"],
                activebackground=THEME["button_active"],
                fg=MODES[key]["color"],
                relief="flat",
                bd=1,
                highlightbackground=THEME["button_border"],
                cursor="hand2",
                command=lambda k=key: self.switch_mode(k),
            )
            btn.pack(side=tk.LEFT, padx=5)

        # 底部提示
        tip = tk.Label(
            self.root,
            text="点击表盘或按钮开始计时",
            font=("Microsoft YaHei", 9),
            bg=THEME["bg"],
            fg=THEME["text_secondary"],
        )
        tip.pack(pady=(10, 20))

    # ---------- 绘制表盘 ----------
    def _draw_clock(self):
        self.canvas.delete("all")
        cx, cy = 170, 170
        radius = 140

        # 1. 底层阴影（拟物感）
        self.canvas.create_oval(
            cx - radius + 4, cy - radius + 4,
            cx + radius + 4, cy + radius + 4,
            fill=THEME["shadow"], outline=""
        )

        # 2. 外圈边框
        self.canvas.create_oval(
            cx - radius, cy - radius,
            cx + radius, cy + radius,
            fill=THEME["clock_border"], outline="#BBBBBB", width=2
        )

        # 3. 表盘面
        inner_r = radius - 12
        self.canvas.create_oval(
            cx - inner_r, cy - inner_r,
            cx + inner_r, cy + inner_r,
            fill=THEME["clock_face"], outline="#E8E8E8", width=1
        )

        # 4. 刻度线（拟物时钟细节）
        tick_r_outer = inner_r - 10
        tick_r_inner = tick_r_outer - 8
        for i in range(60):
            angle = math.radians(i * 6 - 90)
            x1 = cx + tick_r_inner * math.cos(angle)
            y1 = cy + tick_r_inner * math.sin(angle)
            x2 = cx + tick_r_outer * math.cos(angle)
            y2 = cy + tick_r_outer * math.sin(angle)
            width = 2 if i % 5 == 0 else 1
            color = "#AAAAAA" if i % 5 == 0 else "#CCCCCC"
            self.canvas.create_line(x1, y1, x2, y2, fill=color, width=width)

        # 5. 进度环
        total_seconds = MODES[self.current_mode]["minutes"] * 60
        progress = self.remaining_seconds / total_seconds if total_seconds > 0 else 0
        color = MODES[self.current_mode]["color"]

        # 背景进度环（灰色底）
        self._draw_arc(cx, cy, inner_r - 25, 0, 360, "#EEEEEE", 12)
        # 实际进度环
        extent = progress * 360
        self._draw_arc(cx, cy, inner_r - 25, 90, -extent, color, 12)

        # 6. 中心时间文字
        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        time_str = f"{minutes:02d}:{seconds:02d}"

        self.canvas.create_text(
            cx, cy - 10,
            text=time_str,
            font=("Consolas", 42, "bold"),
            fill=THEME["text_main"],
        )

        # 7. 状态小字
        status_text = "进行中" if self.is_running else "已暂停"
        if self.remaining_seconds == total_seconds and not self.is_running:
            status_text = "准备开始"
        self.canvas.create_text(
            cx, cy + 35,
            text=status_text,
            font=("Microsoft YaHei", 12),
            fill=THEME["text_secondary"],
        )

        # 8. 中心小圆点装饰
        self.canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=color, outline="")

    def _draw_arc(self, cx, cy, r, start, extent, color, width):
        """用多段线模拟圆弧，比 create_arc 更平滑可控"""
        if abs(extent) < 0.5:
            return
        points = []
        steps = max(int(abs(extent) * 1.5), 10)
        for i in range(steps + 1):
            angle = math.radians(start + extent * i / steps)
            x = cx + r * math.cos(angle)
            y = cy + r * math.sin(angle)
            points.extend([x, y])
        self.canvas.create_line(points, fill=color, width=width, capstyle=tk.ROUND, smooth=True)

    # ---------- 计时逻辑 ----------
    def toggle_timer(self):
        if self.is_running:
            self.pause_timer()
        else:
            self.start_timer()

    def start_timer(self):
        if self.remaining_seconds <= 0:
            self.remaining_seconds = MODES[self.current_mode]["minutes"] * 60
        self.is_running = True
        self.btn_toggle.config(text="暂停")
        self._draw_clock()
        self._schedule_tick()

    def pause_timer(self):
        self.is_running = False
        self.btn_toggle.config(text="开始")
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
        self._draw_clock()

    def reset_timer(self):
        self.pause_timer()
        self.remaining_seconds = MODES[self.current_mode]["minutes"] * 60
        self.btn_toggle.config(text="开始")
        self._draw_clock()

    def _schedule_tick(self):
        if not self.is_running:
            return
        self.timer_id = self.root.after(1000, self._tick)

    def _tick(self):
        if not self.is_running:
            return
        self.remaining_seconds -= 1
        self._draw_clock()

        if self.remaining_seconds <= 0:
            self._on_complete()
        else:
            self._schedule_tick()

    def _on_complete(self):
        self.is_running = False
        self.btn_toggle.config(text="开始")
        self.remaining_seconds = 0
        self._draw_clock()

        # 提示音（后台线程避免阻塞 UI）
        threading.Thread(target=play_beep, daemon=True).start()

        # 弹窗提示
        mode_info = MODES[self.current_mode]
        messagebox.showinfo(
            "时间到！",
            f"【{mode_info['label']}】结束了。\n\n休息一下吧，你做得很好！"
        )

        # 重置为下一周期准备
        self.remaining_seconds = mode_info["minutes"] * 60
        self._draw_clock()

    # ---------- 模式切换 ----------
    def switch_mode(self, mode_key: str):
        self.pause_timer()
        self.current_mode = mode_key
        self.remaining_seconds = MODES[mode_key]["minutes"] * 60
        self.mode_label.config(text=MODES[mode_key]["label"], fg=MODES[mode_key]["color"])
        self._draw_clock()


# ---------- 主入口 ----------
def main():
    root = tk.Tk()
    # Windows 高分屏适配
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    app = PomodoroTimer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
