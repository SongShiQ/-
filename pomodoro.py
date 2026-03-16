import tkinter as tk
from tkinter import ttk, messagebox
from plyer import notification
import math
import threading
import pystray
from PIL import Image, ImageDraw

class PomodoroTimer:
    def __init__(self, root):
        self.root = root
        self.root.title("防久坐 / 番茄钟")
        self.root.geometry("600x675")     # 使用你调大后的尺寸
        self.root.resizable(True, True)   
        
        # 拦截窗口右上角的 "X" 关闭按钮事件
        self.root.protocol('WM_DELETE_WINDOW', self.hide_to_tray)
        
        # --- 核心状态变量 ---
        self.is_running = False        
        self.is_paused = False         
        self.is_work_time = True       
        self.time_left = 0             
        self.timer_id = None           
        self.tray_icon = None          # 存放托盘图标对象
        
        self.work_mins = 25
        self.rest_mins = 5
        
        self.setup_ui()
        self.reset_timer() 

    def setup_ui(self):
        """初始化图形界面"""
        mode_frame = ttk.LabelFrame(self.root, text="选择模式", padding=(10, 5))
        mode_frame.pack(fill="x", padx=15, pady=10)

        self.mode_var = tk.IntVar(value=1)
        ttk.Radiobutton(mode_frame, text="标准番茄钟 (25分学习 / 5分休息)", variable=self.mode_var, value=1, command=self.update_mode).pack(anchor="w", pady=2)
        ttk.Radiobutton(mode_frame, text="深度学习 (45分学习 / 15分休息)", variable=self.mode_var, value=2, command=self.update_mode).pack(anchor="w", pady=2)
        ttk.Radiobutton(mode_frame, text="自定义时间", variable=self.mode_var, value=3, command=self.update_mode).pack(anchor="w", pady=2)

        self.custom_frame = tk.Frame(mode_frame)
        self.custom_frame.pack(anchor="w", pady=2)
        tk.Label(self.custom_frame, text="学习(分):").pack(side="left")
        self.work_entry = ttk.Entry(self.custom_frame, width=5, state="disabled")
        self.work_entry.pack(side="left", padx=(0, 10))
        tk.Label(self.custom_frame, text="休息(分):").pack(side="left")
        self.rest_entry = ttk.Entry(self.custom_frame, width=5, state="disabled")
        self.rest_entry.pack(side="left")

        display_frame = tk.Frame(self.root)
        display_frame.pack(pady=15)
        
        self.status_label = tk.Label(display_frame, text="准备开始", font=("Helvetica", 14, "bold"), fg="#333333")
        self.status_label.pack()
        
        self.time_label = tk.Label(display_frame, text="25:00", font=("Helvetica", 48, "bold"), fg="#2196F3")
        self.time_label.pack()

        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10)
        
        self.start_btn = ttk.Button(btn_frame, text="开始", command=self.start_timer)
        self.start_btn.grid(row=0, column=0, padx=5)
        
        self.pause_btn = ttk.Button(btn_frame, text="暂停", command=self.pause_timer, state="disabled")
        self.pause_btn.grid(row=0, column=1, padx=5)
        
        self.reset_btn = ttk.Button(btn_frame, text="重置", command=self.reset_timer)
        self.reset_btn.grid(row=0, column=2, padx=5)

    def update_mode(self):
        mode = self.mode_var.get()
        if mode == 1:
            self.work_mins, self.rest_mins = 25, 5
            self.work_entry.config(state="disabled")
            self.rest_entry.config(state="disabled")
        elif mode == 2:
            self.work_mins, self.rest_mins = 45, 15
            self.work_entry.config(state="disabled")
            self.rest_entry.config(state="disabled")
        elif mode == 3:
            self.work_entry.config(state="normal")
            self.rest_entry.config(state="normal")
            
        if not self.is_running and not self.is_paused:
            self.reset_timer()

    def get_custom_times(self):
        try:
            w = int(self.work_entry.get())
            r = int(self.rest_entry.get())
            if w <= 0 or r <= 0: raise ValueError
            return w, r
        except ValueError:
            messagebox.showerror("输入错误", "请输入有效的正整数分钟数！")
            return None, None

    def start_timer(self):
        if self.mode_var.get() == 3:
            w, r = self.get_custom_times()
            if w is None: return
            self.work_mins, self.rest_mins = w, r

        if not self.is_running and not self.is_paused:
            self.time_left = self.work_mins * 60 if self.is_work_time else self.rest_mins * 60

        self.is_running = True
        self.is_paused = False
        self.start_btn.config(state="disabled")
        self.pause_btn.config(state="normal")
        
        self.status_label.config(text="专注学习中..." if self.is_work_time else "休息放松中...", 
                                 fg="#FF5722" if self.is_work_time else "#4CAF50")
        self.countdown()

    def pause_timer(self):
        if self.is_running:
            self.is_running = False
            self.is_paused = True
            if self.timer_id: self.root.after_cancel(self.timer_id)
            self.start_btn.config(state="normal", text="继续")
            self.pause_btn.config(state="disabled")
            self.status_label.config(text="已暂停", fg="#9E9E9E")

    def reset_timer(self):
        self.is_running = False
        self.is_paused = False
        self.is_work_time = True
        if self.timer_id: self.root.after_cancel(self.timer_id)
            
        self.start_btn.config(state="normal", text="开始")
        self.pause_btn.config(state="disabled")
        self.status_label.config(text="准备开始", fg="#333333")
        self.time_label.config(fg="#2196F3")
        
        mins = self.work_mins if self.mode_var.get() != 3 else (int(self.work_entry.get()) if self.work_entry.get().isdigit() else 0)
        self.time_left = mins * 60
        self.update_display(self.time_left)

    def countdown(self):
        if self.is_running:
            if self.time_left > 0:
                self.update_display(self.time_left)
                self.time_left -= 1
                self.timer_id = self.root.after(1000, self.countdown)
            else:
                self.update_display(0)
                self.switch_phase()

    def update_display(self, seconds):
        mins = math.floor(seconds / 60)
        secs = seconds % 60
        self.time_label.config(text=f"{mins:02d}:{secs:02d}")

    def switch_phase(self):
        self.is_running = False
        self.is_work_time = not self.is_work_time 
        self.root.bell()
        
        if self.is_work_time:
            title = "休息结束！"
            message = "休息时间到，准备好继续学习了吗？"
            self.time_left = self.work_mins * 60
        else:
            title = "辛苦了，该休息啦！"
            message = "学习时间结束！请站起来活动一下，喝口水，做做拉伸吧。"
            self.time_left = self.rest_mins * 60

        notification.notify(title=title, message=message, app_name="番茄钟", timeout=10)
        messagebox.showinfo(title, message)
        
        self.is_paused = False
        self.start_btn.config(state="normal", text="开始")
        self.pause_btn.config(state="disabled")
        self.status_label.config(text="准备开始", fg="#333333")
        self.update_display(self.time_left)

    # ================= 新增：系统托盘相关功能 =================

    def create_icon_image(self):
        """用代码画一个简单的蓝色方块图标，省去下载图片的麻烦"""
        image = Image.new('RGB', (64, 64), color="#2196F3")
        draw = ImageDraw.Draw(image)
        draw.rectangle((16, 16, 48, 48), fill="white")
        return image

    def hide_to_tray(self):
        """点击右上角 X 时执行：隐藏主窗口，并在右下角生成托盘图标"""
        self.root.withdraw() # 瞬间隐藏 Tkinter 窗口
        
        # 配置右下角图标的右键菜单
        menu = pystray.Menu(
            pystray.MenuItem('显示主界面', self.show_from_tray),
            pystray.MenuItem('完全退出', self.quit_app)
        )
        
        # 创建并运行托盘图标
        self.tray_icon = pystray.Icon("pomodoro", self.create_icon_image(), "我的番茄钟", menu)
        
        # 必须把托盘扔到新线程里运行，否则会让整个程序卡死
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def show_from_tray(self, icon, item):
        """从托盘菜单点击恢复时执行"""
        self.tray_icon.stop() # 关掉右下角的图标
        # 必须用 after 把恢复窗口的命令塞回主线程，否则会闪退
        self.root.after(0, self.root.deiconify) 

    def quit_app(self, icon, item):
        """真正的完全退出程序"""
        self.tray_icon.stop()
        self.root.after(0, self.root.destroy) # 销毁窗口，结束 Python 进程

if __name__ == "__main__":
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass
        
    root = tk.Tk()
    app = PomodoroTimer(root)
    root.mainloop()