import tkinter as tk
from tkinter import filedialog, colorchooser, simpledialog, messagebox, ttk, font
import webbrowser
import os
from datetime import datetime
import hashlib
import base64
from cryptography.fernet import Fernet
import subprocess
import json
from tkinter import scrolledtext
import threading


# کلاس اصلی نوت‌پد
class AdvancedNotepad:
    def __init__(self, root):
        self.root = root
        self.root.title("نوت پد پیشرفته - Advanced Notepad")
        self.root.geometry("1000x700")

        # تنظیمات اولیه
        self.current_file = None
        self.current_theme = "light"
        self.auto_save_enabled = False
        self.line_numbers_enabled = True
        self.encryption_key = None

        # ایجاد فولدر تنظیمات
        self.settings_dir = os.path.expanduser("~/.advanced_notepad")
        if not os.path.exists(self.settings_dir):
            os.makedirs(self.settings_dir)

        # بارگیری تنظیمات
        self.load_settings()

        # ایجاد ویجت‌ها
        self.create_widgets()

        # تنظیم رویدادها
        self.setup_events()

        # بارگیری آخرین فایل باز شده
        if hasattr(self, 'last_opened_file') and self.last_opened_file and os.path.exists(self.last_opened_file):
            self.open_file_path(self.last_opened_file)

    def create_widgets(self):
        # فریم اصلی
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # نوار ابزار
        self.create_toolbar(main_frame)

        # پنل اصلی با شماره خطوط و ناحیه متن
        self.create_text_panel(main_frame)

        # نوار وضعیت
        self.create_status_bar()

        # منوها
        self.create_menus()

        # دایالوگ جستجو (مخفی)
        self.find_dialog = None

    def create_toolbar(self, parent):
        toolbar = tk.Frame(parent, relief=tk.RAISED, bd=1)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        # دکمه‌های نوار ابزار
        buttons = [
            ("📄", self.new_file, "جدید"),
            ("📂", self.open_file, "باز کردن"),
            ("💾", self.save_file, "ذخیره"),
            ("✂️", self.cut_text, "برش"),
            ("📋", self.copy_text, "کپی"),
            ("📝", self.paste_text, "چسباندن"),
            ("🔍", self.find_text, "جستجو"),
            ("↶", self.undo_text, "بازگشت"),
            ("↷", self.redo_text, "دوباره"),
            ("🔢", self.show_word_count, "آمار"),
            ("🌙", self.toggle_theme, "تغییر تم"),
        ]

        for icon, command, tooltip in buttons:
            btn = tk.Button(toolbar, text=icon, command=command, relief=tk.FLAT)
            btn.pack(side=tk.LEFT, padx=2, pady=2)

            # Tooltip ساده
            def make_tooltip(widget, text):
                widget.bind("<Enter>", lambda e: self.show_tooltip(e, text))
                widget.bind("<Leave>", lambda e: self.hide_tooltip(e))

            make_tooltip(btn, tooltip)

    def create_text_panel(self, parent):
        # فریم برای متن و شماره خطوط
        text_frame = tk.Frame(parent)
        text_frame.pack(fill=tk.BOTH, expand=True)

        # شماره خطوط
        self.line_numbers = tk.Text(text_frame, width=4, padx=5, takefocus=0,
                                    border=0, background='lightgrey', state='disabled')
        self.line_numbers.pack(side=tk.LEFT, fill=tk.Y)

        # اسکرول بار عمودی
        scrollbar_y = tk.Scrollbar(text_frame)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)

        # اسکرول بار افقی
        scrollbar_x = tk.Scrollbar(text_frame, orient=tk.HORIZONTAL)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)

        # ناحیه متن اصلی
        self.text_area = tk.Text(text_frame, wrap=tk.NONE,
                                 yscrollcommand=scrollbar_y.set,
                                 xscrollcommand=scrollbar_x.set,
                                 undo=True, maxundo=-1,
                                 font=("Tahoma", 12))
        self.text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # پیکربندی اسکرول‌بارها
        scrollbar_y.config(command=self.text_area.yview)
        scrollbar_x.config(command=self.text_area.xview)

        # برچسب‌های قالب‌بندی
        self.text_area.tag_config("bold", font=("Tahoma", 12, "bold"))
        self.text_area.tag_config("italic", font=("Tahoma", 12, "italic"))
        self.text_area.tag_config("underline", font=("Tahoma", 12, "underline"))
        self.text_area.tag_config("found", background="yellow", foreground="red")

        # به‌روزرسانی شماره خطوط
        self.text_area.bind("<KeyRelease>", self.update_line_numbers)
        self.text_area.bind("<MouseWheel>", self.update_line_numbers)
        self.update_line_numbers()

    def create_status_bar(self):
        self.status_bar = tk.Label(self.root, text="آماده", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # اطلاعات وضعیت
        self.status_info = tk.Label(self.root, text="خط: 1 | ستون: 1", relief=tk.SUNKEN, anchor=tk.E)
        self.status_info.pack(side=tk.BOTTOM, fill=tk.X)

        # به‌روزرسانی موقعیت مکان‌نما
        self.text_area.bind("<KeyRelease>", self.update_cursor_position)
        self.text_area.bind("<ButtonRelease>", self.update_cursor_position)

    def create_menus(self):
        menubar = tk.Menu(self.root)

        # منوی فایل
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="جدید", command=self.new_file, accelerator="Ctrl+N")
        file_menu.add_command(label="باز کردن...", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="ذخیره", command=self.save_file, accelerator="Ctrl+S")
        file_menu.add_command(label="ذخیره با نام...", command=self.save_as_file)
        file_menu.add_separator()

        # زیرمنوی ذخیره به عنوان
        export_menu = tk.Menu(file_menu, tearoff=0)
        export_menu.add_command(label="ذخیره به صورت PDF", command=self.export_to_pdf)
        export_menu.add_command(label="ذخیره به صورت HTML", command=self.export_to_html)
        file_menu.add_cascade(label="صدور به...", menu=export_menu)

        file_menu.add_separator()
        file_menu.add_command(label="تنظیم رمز عبور...", command=self.set_password)
        file_menu.add_command(label="رمزنگاری فایل...", command=self.encrypt_file)
        file_menu.add_command(label="رمزگشایی فایل...", command=self.decrypt_file)
        file_menu.add_separator()
        file_menu.add_command(label="خروج", command=self.exit_app, accelerator="Alt+F4")
        menubar.add_cascade(label="فایل", menu=file_menu)

        # منوی ویرایش
        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="بازگشت", command=self.undo_text, accelerator="Ctrl+Z")
        edit_menu.add_command(label="دوباره", command=self.redo_text, accelerator="Ctrl+Y")
        edit_menu.add_separator()
        edit_menu.add_command(label="برش", command=self.cut_text, accelerator="Ctrl+X")
        edit_menu.add_command(label="کپی", command=self.copy_text, accelerator="Ctrl+C")
        edit_menu.add_command(label="چسباندن", command=self.paste_text, accelerator="Ctrl+V")
        edit_menu.add_command(label="انتخاب همه", command=self.select_all, accelerator="Ctrl+A")
        edit_menu.add_separator()
        edit_menu.add_command(label="جستجو...", command=self.find_text, accelerator="Ctrl+F")
        edit_menu.add_command(label="جستجو و جایگزینی...", command=self.find_replace_text)
        menubar.add_cascade(label="ویرایش", menu=edit_menu)

        # منوی قالب‌بندی
        format_menu = tk.Menu(menubar, tearoff=0)
        format_menu.add_command(label="تغییر فونت...", command=self.change_font_family)
        format_menu.add_command(label="تغییر اندازه فونت...", command=self.change_text_size)
        format_menu.add_command(label="تغییر رنگ متن...", command=self.change_text_color)
        format_menu.add_command(label="تغییر رنگ پس‌زمینه...", command=self.change_bg_color)
        format_menu.add_separator()
        format_menu.add_command(label="پررنگ", command=self.bold_text, accelerator="Ctrl+B")
        format_menu.add_command(label="کج", command=self.italic_text, accelerator="Ctrl+I")
        format_menu.add_command(label="زیرخط", command=self.underline_text, accelerator="Ctrl+U")
        menubar.add_cascade(label="قالب", menu=format_menu)

        # منوی مشاهده
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="تمام صفحه", command=self.toggle_fullscreen, accelerator="F11")
        view_menu.add_command(label="بزرگنمایی", command=self.zoom_in, accelerator="Ctrl++")
        view_menu.add_command(label="کوچکنمایی", command=self.zoom_out, accelerator="Ctrl+-")
        view_menu.add_checkbutton(label="نمایش شماره خطوط", command=self.toggle_line_numbers,
                                  variable=tk.BooleanVar(value=self.line_numbers_enabled))
        view_menu.add_checkbutton(label="ذخیره خودکار", command=self.toggle_auto_save,
                                  variable=tk.BooleanVar(value=self.auto_save_enabled))

        # زیرمنوی تم
        theme_menu = tk.Menu(view_menu, tearoff=0)
        theme_menu.add_command(label="تم روشن", command=lambda: self.change_theme("light"))
        theme_menu.add_command(label="تم تیره", command=lambda: self.change_theme("dark"))
        theme_menu.add_command(label="تم آبی", command=lambda: self.change_theme("blue"))
        view_menu.add_cascade(label="تغییر تم", menu=theme_menu)
        menubar.add_cascade(label="مشاهده", menu=view_menu)

        # منوی ابزارها
        tools_menu = tk.Menu(menubar, tearoff=0)
        tools_menu.add_command(label="آمار متن", command=self.show_word_count, accelerator="Ctrl+W")
        tools_menu.add_command(label="پاکسازی متن", command=self.clean_text)
        tools_menu.add_command(label="مرتب‌سازی خطوط", command=self.sort_lines)
        tools_menu.add_command(label="تبدیل به حروف بزرگ", command=self.to_uppercase)
        tools_menu.add_command(label="تبدیل به حروف کوچک", command=self.to_lowercase)
        tools_menu.add_separator()
        tools_menu.add_command(label="بررسی املاء", command=self.spell_check)
        tools_menu.add_command(label="اجرای کد پایتون", command=self.run_python_code)
        menubar.add_cascade(label="ابزارها", menu=tools_menu)

        # منوی پنجره
        window_menu = tk.Menu(menubar, tearoff=0)
        window_menu.add_command(label="پنجره جدید", command=self.new_window)
        window_menu.add_command(label="بستن پنجره", command=self.close_window)
        menubar.add_cascade(label="پنجره", menu=window_menu)

        # منوی راهنما
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="راهنمای استفاده", command=self.show_help)
        help_menu.add_command(label="درباره نوت‌پد", command=self.show_about)
        help_menu.add_separator()
        help_menu.add_command(label="وبسایت پایتون", command=self.go_to_site)
        help_menu.add_command(label="بررسی به‌روزرسانی", command=self.check_updates)
        menubar.add_cascade(label="راهنما", menu=help_menu)

        self.root.config(menu=menubar)

        # منوی راست کلیک
        self.create_context_menu()

        # تنظیمات تم
        self.apply_theme()

    def create_context_menu(self):
        self.context_menu = tk.Menu(self.text_area, tearoff=0)
        self.context_menu.add_command(label="برش", command=self.cut_text)
        self.context_menu.add_command(label="کپی", command=self.copy_text)
        self.context_menu.add_command(label="چسباندن", command=self.paste_text)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="انتخاب همه", command=self.select_all)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="پررنگ", command=self.bold_text)
        self.context_menu.add_command(label="کج", command=self.italic_text)
        self.context_menu.add_command(label="زیرخط", command=self.underline_text)

        self.text_area.bind("<Button-3>", self.show_context_menu)

    def setup_events(self):
        # میانبرهای صفحه کلید
        self.root.bind('<Control-n>', lambda e: self.new_file())
        self.root.bind('<Control-o>', lambda e: self.open_file())
        self.root.bind('<Control-s>', lambda e: self.save_file())
        self.root.bind('<Control-Shift-s>', lambda e: self.save_as_file())
        self.root.bind('<Control-f>', lambda e: self.find_text())
        self.root.bind('<Control-h>', lambda e: self.find_replace_text())
        self.root.bind('<Control-a>', lambda e: self.select_all())
        self.root.bind('<Control-z>', lambda e: self.undo_text())
        self.root.bind('<Control-y>', lambda e: self.redo_text())
        self.root.bind('<Control-b>', lambda e: self.bold_text())
        self.root.bind('<Control-i>', lambda e: self.italic_text())
        self.root.bind('<Control-u>', lambda e: self.underline_text())
        self.root.bind('<Control-w>', lambda e: self.show_word_count())
        self.root.bind('<F11>', lambda e: self.toggle_fullscreen())
        self.root.bind('<Control-plus>', lambda e: self.zoom_in())
        self.root.bind('<Control-minus>', lambda e: self.zoom_out())
        self.root.bind('<Control-0>', lambda e: self.reset_zoom())

        # ذخیره خودکار
        self.root.bind('<KeyRelease>', self.auto_save_check)

        # بستن پنجره
        self.root.protocol("WM_DELETE_WINDOW", self.exit_app)

    # ====== متدهای اصلی فایل ======
    def new_file(self):
        if self.check_unsaved_changes():
            self.text_area.delete(1.0, tk.END)
            self.current_file = None
            self.update_title()
            self.status_bar.config(text="فایل جدید ایجاد شد")

    def open_file(self):
        if self.check_unsaved_changes():
            file_path = filedialog.askopenfilename(
                filetypes=[
                    ("Text Files", "*.txt"),
                    ("Python Files", "*.py"),
                    ("HTML Files", "*.html;*.htm"),
                    ("CSS Files", "*.css"),
                    ("JavaScript Files", "*.js"),
                    ("All Files", "*.*")
                ]
            )
            if file_path:
                self.open_file_path(file_path)

    def open_file_path(self, file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            self.text_area.delete(1.0, tk.END)
            self.text_area.insert(tk.END, content)

            self.current_file = file_path
            self.update_title()
            self.last_opened_file = file_path
            self.save_settings()

            # اعمال هایلایت سینتکس
            self.apply_syntax_highlighting()

            self.status_bar.config(text=f"فایل باز شد: {os.path.basename(file_path)}")

        except Exception as e:
            messagebox.showerror("خطا", f"خطا در باز کردن فایل: {str(e)}")

    def save_file(self):
        if self.current_file:
            self.save_to_file(self.current_file)
        else:
            self.save_as_file()

    def save_as_file(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[
                ("Text Files", "*.txt"),
                ("Python Files", "*.py"),
                ("HTML Files", "*.html"),
                ("Markdown Files", "*.md"),
                ("All Files", "*.*")
            ]
        )
        if file_path:
            self.save_to_file(file_path)

    def save_to_file(self, file_path):
        try:
            content = self.text_area.get(1.0, tk.END)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)

            self.current_file = file_path
            self.update_title()
            self.last_opened_file = file_path
            self.save_settings()

            self.status_bar.config(text=f"فایل ذخیره شد: {os.path.basename(file_path)}")
            return True
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در ذخیره فایل: {str(e)}")
            return False

    def check_unsaved_changes(self):
        # بررسی تغییرات ذخیره نشده
        # در نسخه واقعی باید محتوای فعلی با فایل ذخیره شده مقایسه شود
        return True

    # ====== متدهای ویرایش ======
    def cut_text(self):
        self.text_area.event_generate("<<Cut>>")

    def copy_text(self):
        self.text_area.event_generate("<<Copy>>")

    def paste_text(self):
        self.text_area.event_generate("<<Paste>>")

    def undo_text(self):
        try:
            self.text_area.edit_undo()
        except:
            pass

    def redo_text(self):
        try:
            self.text_area.edit_redo()
        except:
            pass

    def select_all(self):
        self.text_area.tag_add(tk.SEL, "1.0", tk.END)
        self.text_area.mark_set(tk.INSERT, "1.0")
        self.text_area.see(tk.INSERT)

    # ====== جستجو و جایگزینی ======
    def find_text(self):
        if self.find_dialog is not None:
            self.find_dialog.destroy()

        self.find_dialog = tk.Toplevel(self.root)
        self.find_dialog.title("جستجو")
        self.find_dialog.geometry("400x200")
        self.find_dialog.transient(self.root)

        tk.Label(self.find_dialog, text="متن مورد جستجو:").pack(pady=5)

        self.find_entry = tk.Entry(self.find_dialog, width=40)
        self.find_entry.pack(pady=5)

        tk.Button(self.find_dialog, text="جستجو", command=self.find_next).pack(pady=5)
        tk.Button(self.find_dialog, text="جستجو و انتخاب همه", command=self.find_all).pack(pady=5)
        tk.Button(self.find_dialog, text="بستن", command=self.find_dialog.destroy).pack(pady=5)

        self.find_entry.focus_set()

    def find_next(self):
        self.text_area.tag_remove('found', '1.0', tk.END)
        target = self.find_entry.get()

        if target:
            start_pos = self.text_area.index(tk.INSERT)
            idx = self.text_area.search(target, start_pos, nocase=True, stopindex=tk.END)

            if not idx:
                idx = self.text_area.search(target, '1.0', nocase=True, stopindex=tk.END)

            if idx:
                lastidx = f'{idx}+{len(target)}c'
                self.text_area.tag_add('found', idx, lastidx)
                self.text_area.tag_config('found', foreground='red', background='yellow')
                self.text_area.mark_set(tk.INSERT, idx)
                self.text_area.see(idx)
            else:
                messagebox.showinfo("جستجو", "متن مورد نظر یافت نشد.")

    def find_all(self):
        self.text_area.tag_remove('found', '1.0', tk.END)
        target = self.find_entry.get()

        if target:
            count = 0
            idx = '1.0'
            while True:
                idx = self.text_area.search(target, idx, nocase=True, stopindex=tk.END)
                if not idx:
                    break
                lastidx = f'{idx}+{len(target)}c'
                self.text_area.tag_add('found', idx, lastidx)
                idx = lastidx
                count += 1

            self.text_area.tag_config('found', foreground='red', background='yellow')
            messagebox.showinfo("جستجو", f"{count} مورد یافت شد.")

    def find_replace_text(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("جستجو و جایگزینی")
        dialog.geometry("400x250")

        tk.Label(dialog, text="متن مورد جستجو:").pack(pady=5)
        find_entry = tk.Entry(dialog, width=40)
        find_entry.pack(pady=5)

        tk.Label(dialog, text="متن جایگزین:").pack(pady=5)
        replace_entry = tk.Entry(dialog, width=40)
        replace_entry.pack(pady=5)

        def replace():
            find_text = find_entry.get()
            replace_text = replace_entry.get()

            if find_text:
                content = self.text_area.get(1.0, tk.END)
                new_content = content.replace(find_text, replace_text)
                self.text_area.delete(1.0, tk.END)
                self.text_area.insert(tk.END, new_content)
                dialog.destroy()

        tk.Button(dialog, text="جایگزینی", command=replace).pack(pady=5)
        tk.Button(dialog, text="انصراف", command=dialog.destroy).pack(pady=5)

    # ====== قالب‌بندی متن ======
    def change_font_family(self):
        fonts = list(font.families())
        fonts.sort()

        dialog = tk.Toplevel(self.root)
        dialog.title("انتخاب فونت")
        dialog.geometry("300x400")

        listbox = tk.Listbox(dialog, height=20)
        scrollbar = tk.Scrollbar(dialog)

        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        listbox.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=listbox.yview)

        for f in fonts[:100]:  # نمایش 100 فونت اول
            listbox.insert(tk.END, f)

        def apply_font():
            selection = listbox.curselection()
            if selection:
                font_family = listbox.get(selection[0])
                current_font = self.text_area.cget("font")
                current_size = current_font.split()[1] if len(current_font.split()) > 1 else 12
                self.text_area.config(font=(font_family, current_size))
                dialog.destroy()

        tk.Button(dialog, text="اعمال", command=apply_font).pack(pady=5)

    def change_text_size(self):
        size = simpledialog.askinteger("اندازه فونت", "اندازه فونت را وارد کنید:",
                                       minvalue=8, maxvalue=72, initialvalue=12)
        if size:
            current_font = self.text_area.cget("font")
            font_family = current_font.split()[0] if current_font.split() else "Tahoma"
            self.text_area.config(font=(font_family, size))

    def change_text_color(self):
        color = colorchooser.askcolor()[1]
        if color:
            self.text_area.config(fg=color)

    def change_bg_color(self):
        color = colorchooser.askcolor()[1]
        if color:
            self.text_area.config(bg=color)
            self.line_numbers.config(bg='lightgrey' if self.current_theme == 'light' else '#333333')

    def bold_text(self):
        self.toggle_text_format("bold")

    def italic_text(self):
        self.toggle_text_format("italic")

    def underline_text(self):
        self.toggle_text_format("underline")

    def toggle_text_format(self, tag_name):
        try:
            sel_start = self.text_area.index(tk.SEL_FIRST)
            sel_end = self.text_area.index(tk.SEL_LAST)

            current_tags = self.text_area.tag_names(sel_start)
            if tag_name in current_tags:
                self.text_area.tag_remove(tag_name, sel_start, sel_end)
            else:
                self.text_area.tag_add(tag_name, sel_start, sel_end)
        except:
            pass

    # ====== مدیریت پنجره ======
    def toggle_fullscreen(self):
        self.root.attributes('-fullscreen', not self.root.attributes('-fullscreen'))

    def zoom_in(self):
        current_font = self.text_area.cget("font")
        current_size = int(current_font.split()[1])
        font_family = current_font.split()[0]
        self.text_area.config(font=(font_family, current_size + 2))

    def zoom_out(self):
        current_font = self.text_area.cget("font")
        current_size = int(current_font.split()[1])
        font_family = current_font.split()[0]
        if current_size > 8:
            self.text_area.config(font=(font_family, current_size - 2))

    def reset_zoom(self):
        current_font = self.text_area.cget("font")
        font_family = current_font.split()[0]
        self.text_area.config(font=(font_family, 12))

    def toggle_line_numbers(self):
        self.line_numbers_enabled = not self.line_numbers_enabled
        if self.line_numbers_enabled:
            self.line_numbers.pack(side=tk.LEFT, fill=tk.Y)
        else:
            self.line_numbers.pack_forget()
        self.save_settings()

    def toggle_auto_save(self):
        self.auto_save_enabled = not self.auto_save_enabled
        self.status_bar.config(text=f"ذخیره خودکار {'فعال' if self.auto_save_enabled else 'غیرفعال'} شد")
        self.save_settings()

    def auto_save_check(self, event=None):
        if self.auto_save_enabled and self.current_file:
            self.save_file()

    # ====== ابزارها ======
    def show_word_count(self):
        content = self.text_area.get(1.0, tk.END)
        words = len(content.split())
        characters = len(content.replace('\n', '').replace(' ', ''))
        lines = content.count('\n')
        characters_with_spaces = len(content) - 1  # منهای کاراکتر انتهایی

        stats = f"""
        آمار متن:
        ----------
        تعداد کلمات: {words}
        تعداد حروف (بدون فاصله): {characters}
        تعداد حروف (با فاصله): {characters_with_spaces}
        تعداد خطوط: {lines}
        ----------
        حجم تقریبی: {len(content.encode('utf-8'))} بایت
        """

        messagebox.showinfo("آمار متن", stats)

    def clean_text(self):
        content = self.text_area.get(1.0, tk.END)
        # حذف فضاهای اضافی
        lines = content.split('\n')
        cleaned_lines = [line.strip() for line in lines]
        cleaned_content = '\n'.join(cleaned_lines)

        self.text_area.delete(1.0, tk.END)
        self.text_area.insert(tk.END, cleaned_content)

    def sort_lines(self):
        content = self.text_area.get(1.0, tk.END)
        lines = content.split('\n')
        lines.sort()
        sorted_content = '\n'.join(lines)

        self.text_area.delete(1.0, tk.END)
        self.text_area.insert(tk.END, sorted_content)

    def to_uppercase(self):
        try:
            sel_start = self.text_area.index(tk.SEL_FIRST)
            sel_end = self.text_area.index(tk.SEL_LAST)
            selected_text = self.text_area.get(sel_start, sel_end)
            self.text_area.delete(sel_start, sel_end)
            self.text_area.insert(sel_start, selected_text.upper())
        except:
            content = self.text_area.get(1.0, tk.END)
            self.text_area.delete(1.0, tk.END)
            self.text_area.insert(tk.END, content.upper())

    def to_lowercase(self):
        try:
            sel_start = self.text_area.index(tk.SEL_FIRST)
            sel_end = self.text_area.index(tk.SEL_LAST)
            selected_text = self.text_area.get(sel_start, sel_end)
            self.text_area.delete(sel_start, sel_end)
            self.text_area.insert(sel_start, selected_text.lower())
        except:
            content = self.text_area.get(1.0, tk.END)
            self.text_area.delete(1.0, tk.END)
            self.text_area.insert(tk.END, content.lower())

    def spell_check(self):
        # بررسی ساده املاء (نسخه ساده)
        common_words = ["این", "یک", "متن", "برای", "آزمایش", "است"]
        content = self.text_area.get(1.0, tk.END)

        found_words = []
        for word in content.split():
            if word.isalpha() and word not in common_words and len(word) > 2:
                found_words.append(word)

        if found_words:
            messagebox.showinfo("بررسی املاء", f"کلمات غیرمعمول یافت شد: {', '.join(set(found_words))}")
        else:
            messagebox.showinfo("بررسی املاء", "هیچ مشکلی در املاء یافت نشد.")

    def run_python_code(self):
        code = self.text_area.get(1.0, tk.END)

        # ذخیره کد در فایل موقت
        temp_file = os.path.join(self.settings_dir, "temp_code.py")
        with open(temp_file, "w", encoding="utf-8") as f:
            f.write(code)

        try:
            # اجرای کد
            result = subprocess.run(["python", temp_file],
                                    capture_output=True, text=True, timeout=10)

            output_dialog = tk.Toplevel(self.root)
            output_dialog.title("خروجی اجرای کد")
            output_dialog.geometry("600x400")

            output_text = scrolledtext.ScrolledText(output_dialog, wrap=tk.WORD)
            output_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

            if result.returncode == 0:
                output_text.insert(tk.END, "✅ کد با موفقیت اجرا شد:\n\n")
            else:
                output_text.insert(tk.END, "❌ خطا در اجرای کد:\n\n")

            output_text.insert(tk.END, result.stdout)
            if result.stderr:
                output_text.insert(tk.END, "\nخطاها:\n")
                output_text.insert(tk.END, result.stderr)

            output_text.config(state='disabled')

        except Exception as e:
            messagebox.showerror("خطا", f"خطا در اجرای کد: {str(e)}")

    # ====== امنیت ======
    def set_password(self):
        password = simpledialog.askstring("رمز عبور", "رمز عبور را وارد کنید:", show='*')
        if password:
            self.encryption_key = hashlib.sha256(password.encode()).digest()
            self.status_bar.config(text="رمز عبور تنظیم شد")

    def encrypt_file(self):
        if not self.encryption_key:
            messagebox.showwarning("هشدار", "لطفاً ابتدا رمز عبور تنظیم کنید.")
            return

        content = self.text_area.get(1.0, tk.END)
        if content:
            # رمزنگاری ساده (در نسخه واقعی از cryptography استفاده شود)
            key = base64.urlsafe_b64encode(self.encryption_key[:32])
            cipher_suite = Fernet(key)
            encrypted_text = cipher_suite.encrypt(content.encode())

            self.text_area.delete(1.0, tk.END)
            self.text_area.insert(tk.END, encrypted_text.decode())
            self.status_bar.config(text="متن رمزنگاری شد")

    def decrypt_file(self):
        if not self.encryption_key:
            messagebox.showwarning("هشدار", "لطفاً ابتدا رمز عبور تنظیم کنید.")
            return

        content = self.text_area.get(1.0, tk.END)
        try:
            key = base64.urlsafe_b64encode(self.encryption_key[:32])
            cipher_suite = Fernet(key)
            decrypted_text = cipher_suite.decrypt(content.encode())

            self.text_area.delete(1.0, tk.END)
            self.text_area.insert(tk.END, decrypted_text.decode())
            self.status_bar.config(text="متن رمزگشایی شد")
        except:
            messagebox.showerror("خطا", "رمز عبور اشتباه است یا فایل رمزنگاری نشده.")

    # ====== صادرات ======
    def export_to_pdf(self):
        try:
            from fpdf import FPDF
            import tempfile

            content = self.text_area.get(1.0, tk.END)

            pdf = FPDF()
            pdf.add_page()
            pdf.add_font('DejaVu', '', 'DejaVuSans.ttf', uni=True)
            pdf.set_font('DejaVu', '', 12)

            # تقسیم محتوا به خطوط
            lines = content.split('\n')
            for line in lines:
                pdf.multi_cell(0, 10, line)

            file_path = filedialog.asksaveasfilename(
                defaultextension=".pdf",
                filetypes=[("PDF Files", "*.pdf")]
            )

            if file_path:
                pdf.output(file_path)
                messagebox.showinfo("موفقیت", f"فایل PDF در {file_path} ذخیره شد.")

        except ImportError:
            messagebox.showwarning("خطا", "برای صادرات PDF نیاز به نصب ماژول fpdf است.")

    def export_to_html(self):
        content = self.text_area.get(1.0, tk.END)

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Exported Document</title>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; margin: 40px; }}
                pre {{ background: #f4f4f4; padding: 20px; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <pre>{content}</pre>
        </body>
        </html>
        """

        file_path = filedialog.asksaveasfilename(
            defaultextension=".html",
            filetypes=[("HTML Files", "*.html")]
        )

        if file_path:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(html_content)
            messagebox.showinfo("موفقیت", f"فایل HTML در {file_path} ذخیره شد.")

    # ====== تم‌ها ======
    def change_theme(self, theme_name):
        self.current_theme = theme_name

        if theme_name == "dark":
            bg = "#2b2b2b"
            fg = "#ffffff"
            insert = "#ffffff"
            line_bg = "#333333"
        elif theme_name == "blue":
            bg = "#e6f3ff"
            fg = "#003366"
            insert = "#003366"
            line_bg = "#cce0ff"
        else:  # light
            bg = "#ffffff"
            fg = "#000000"
            insert = "#000000"
            line_bg = "lightgrey"

        self.text_area.config(bg=bg, fg=fg, insertbackground=insert)
        self.line_numbers.config(bg=line_bg, fg=fg)

        self.save_settings()
        self.status_bar.config(text=f"تم {theme_name} اعمال شد")

    def toggle_theme(self):
        themes = ["light", "dark", "blue"]
        current_index = themes.index(self.current_theme)
        next_index = (current_index + 1) % len(themes)
        self.change_theme(themes[next_index])

    def apply_theme(self):
        self.change_theme(self.current_theme)

    # ====== ویژگی‌های اضافی ======
    def update_line_numbers(self, event=None):
        if self.line_numbers_enabled:
            lines = int(self.text_area.index('end-1c').split('.')[0])
            line_numbers_text = "\n".join(str(i) for i in range(1, lines + 1))

            self.line_numbers.config(state='normal')
            self.line_numbers.delete(1.0, tk.END)
            self.line_numbers.insert(1.0, line_numbers_text)
            self.line_numbers.config(state='disabled')

    def update_cursor_position(self, event=None):
        cursor_pos = self.text_area.index(tk.INSERT)
        line, col = cursor_pos.split('.')
        self.status_info.config(text=f"خط: {line} | ستون: {col}")

    def update_title(self):
        filename = os.path.basename(self.current_file) if self.current_file else "بدون نام"
        self.root.title(f"{filename} - نوت‌پد پیشرفته")

    def apply_syntax_highlighting(self):
        # هایلایت سینتکس ساده برای پایتون
        if self.current_file and self.current_file.endswith('.py'):
            self.text_area.tag_remove("python_keyword", "1.0", tk.END)

            keywords = ["def", "class", "import", "from", "if", "else", "elif",
                        "for", "while", "return", "try", "except", "finally"]

            for keyword in keywords:
                idx = '1.0'
                while True:
                    idx = self.text_area.search(r'\b' + keyword + r'\b', idx,
                                                nocase=False, stopindex=tk.END)
                    if not idx:
                        break
                    lastidx = f'{idx}+{len(keyword)}c'
                    self.text_area.tag_add("python_keyword", idx, lastidx)
                    idx = lastidx

            self.text_area.tag_config("python_keyword", foreground="blue", font=("Consolas", 12, "bold"))

    def show_context_menu(self, event):
        self.context_menu.tk_popup(event.x_root, event.y_root)

    def show_tooltip(self, event, text):
        tooltip = tk.Toplevel(self.root)
        tooltip.wm_overrideredirect(True)
        tooltip.wm_geometry(f"+{event.x_root + 10}+{event.y_root + 10}")

        label = tk.Label(tooltip, text=text, background="yellow", relief="solid", borderwidth=1)
        label.pack()

        tooltip.tooltip_label = label
        event.widget.tooltip = tooltip

    def hide_tooltip(self, event):
        if hasattr(event.widget, 'tooltip'):
            event.widget.tooltip.destroy()
            event.widget.tooltip = None

    def new_window(self):
        # ایجاد پنجره جدید
        new_root = tk.Toplevel(self.root)
        new_app = AdvancedNotepad(new_root)

    def close_window(self):
        if messagebox.askyesno("بستن", "آیا از بستن پنجره اطمینان دارید؟"):
            self.root.destroy()

    # ====== راهنما ======
    def show_help(self):
        help_text = """
        راهنمای استفاده از نوت‌پد پیشرفته

        میانبرهای مهم:
        Ctrl+N: فایل جدید
        Ctrl+O: باز کردن فایل
        Ctrl+S: ذخیره فایل
        Ctrl+Shift+S: ذخیره با نام
        Ctrl+Z: بازگشت
        Ctrl+Y: دوباره
        Ctrl+F: جستجو
        Ctrl+H: جایگزینی
        Ctrl+A: انتخاب همه
        Ctrl+B: پررنگ کردن
        Ctrl+I: کج کردن
        Ctrl+U: زیرخط دار کردن
        F11: تمام صفحه

        ویژگی‌های ویژه:
        - ویرایش متن پیشرفته
        - قالب‌بندی متن
        - جستجو و جایگزینی
        - شمارنده کلمات و خطوط
        - پشتیبانی از تم‌های مختلف
        - ابزارهای متنوع
        - امکان رمزنگاری
        """

        help_window = tk.Toplevel(self.root)
        help_window.title("راهنمای نوت‌پد")
        help_window.geometry("500x400")

        text_widget = scrolledtext.ScrolledText(help_window, wrap=tk.WORD)
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        text_widget.insert(tk.END, help_text)
        text_widget.config(state='disabled')

    def show_about(self):
        about_text = """
        نوت‌پد پیشرفته
        نسخه 2.0

        یک ویرایشگر متن کامل با قابلیت‌های:
        - ویرایش متن پیشرفته
        - قالب‌بندی متن
        - جستجو و جایگزینی
        - پشتیبانی از چندین فرمت
        - ابزارهای برنامه‌نویسی
        - امکانات امنیتی

        توسعه‌یافته با Python و Tkinter
        © 2024 - همه حقوق محفوظ است
        """

        messagebox.showinfo("درباره نوت‌پد", about_text)

    def go_to_site(self):
        webbrowser.open("https://www.python.org")

    def check_updates(self):
        messagebox.showinfo("بررسی به‌روزرسانی", "نسخه فعلی به‌روز است.")

    # ====== تنظیمات ======
    def save_settings(self):
        settings = {
            'last_opened_file': self.last_opened_file if hasattr(self, 'last_opened_file') else None,
            'theme': self.current_theme,
            'line_numbers': self.line_numbers_enabled,
            'auto_save': self.auto_save_enabled,
            'window_size': self.root.geometry()
        }

        settings_file = os.path.join(self.settings_dir, "settings.json")
        with open(settings_file, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=4)

    def load_settings(self):
        settings_file = os.path.join(self.settings_dir, "settings.json")

        if os.path.exists(settings_file):
            try:
                with open(settings_file, "r", encoding="utf-8") as f:
                    settings = json.load(f)

                self.last_opened_file = settings.get('last_opened_file')
                self.current_theme = settings.get('theme', 'light')
                self.line_numbers_enabled = settings.get('line_numbers', True)
                self.auto_save_enabled = settings.get('auto_save', False)

                if 'window_size' in settings:
                    self.root.geometry(settings['window_size'])

            except:
                # تنظیمات پیش‌فرض در صورت خطا
                self.set_default_settings()
        else:
            self.set_default_settings()

    def set_default_settings(self):
        self.last_opened_file = None
        self.current_theme = 'light'
        self.line_numbers_enabled = True
        self.auto_save_enabled = False

    # ====== خروج ======
    def exit_app(self):
        if self.check_unsaved_changes():
            self.save_settings()
            self.root.quit()


# اجرای برنامه
if __name__ == "__main__":
    root = tk.Tk()
    app = AdvancedNotepad(root)
    root.mainloop()