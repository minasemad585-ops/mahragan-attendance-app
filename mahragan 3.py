import csv

import json
import shutil
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    from PIL import Image, ImageTk

    PIL_AVAILABLE = True
except ImportError:
    Image = None
    ImageTk = None
    PIL_AVAILABLE = False


APP_DIR = Path(__file__).resolve().parent
DATA_FILE = APP_DIR / "attendance_data.json"
VERSES_FILE = APP_DIR / "verses_external.txt"
PHOTOS_DIR = APP_DIR / "saved_photos"

STATUS_LABELS = {
    "present": "حاضر",
    "absent": "غائب",
    "late": "متأخر",
    "excused": "إذن",
    "unset": "غير مسجل",
}

FILTER_OPTIONS = {
    "كل الحالات": "all",
    "حاضر": "present",
    "غائب": "absent",
    "متأخر": "late",
    "إذن": "excused",
    "غير مسجل": "unset",
}

PHONE_FIELDS = {
    "phone": "رقم هاتف المخدوم",
    "mother_phone": "رقم هاتف الأم",
    "father_phone": "رقم هاتف الأب",
}

STAGE_OPTIONS = ["أولى ثانوي", "تانية ثانوي", "تالتة ثانوي"]
DEFAULT_ACTIVITIES = ["خلوة", "رحلة", "مسابقة"]
DEFAULT_ATTENDANCE_WEIGHTS = {"present": 100, "late": 50, "excused": 75, "absent": 0}
FOLLOWUP_TYPES = ["مكالمة هاتفية", "زيارة منزلية"]
FOLLOWUP_REMINDER_OPTIONS = {"بعد 3 أيام": 3, "بعد 7 أيام": 7, "بعد 14 يوم": 14, "بعد 30 يوم": 30}


class AttendanceApp(tk.Tk):
    def __init__(self):
        # بداية دالة __init__: تهيئة البرنامج وتحميل البيانات وبناء الواجهة.
        super().__init__()
        self.title("نظام إدارة المخدومين")
        self.geometry("1440x840")
        self.minsize(1180, 700)
        self.state("zoomed")

        self.state_data = self.load_data()
        self.selected_person_id = None
        self.selected_family_id = None
        self.selected_activity_name = None
        self.selected_followup_id = None
        self.row_ids = {}
        self.family_row_ids = {}
        self.activity_row_ids = {}
        self.activity_subscription_row_ids = {}
        self.followup_person_ids = {}
        self.followup_people_options = []
        self.followup_row_ids = {}
        self.followup_row_person_ids = {}
        self.detail_photos = []
        self.reminders_shown = False

        self.configure(bg="#eef3f8")
        self.setup_styles()
        self.build_ui()
        self.migrate_existing_photos()
        self.refresh()
        self.after(350, self.show_random_verse)
    # نهاية دالة __init__

    def setup_styles(self):
        # بداية دالة setup_styles: تنفذ جزءًا من منطق البرنامج.
        style = ttk.Style(self)
        style.theme_use("clam")
        base_font = ("Segoe UI", 10)
        title_font = ("Segoe UI", 20, "bold")
        section_font = ("Segoe UI", 12, "bold")

        style.configure(".", font=base_font)
        style.configure("TFrame", background="#ffffff")
        style.configure("Page.TFrame", background="#eef3f8")
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("Sidebar.TFrame", background="#0f172a")
        style.configure("VerseCard.TFrame", background="#fffbeb", relief="flat")
        style.configure("TLabel", background="#ffffff", foreground="#1f2937", font=base_font)
        style.configure("Title.TLabel", background="#0f172a", foreground="#ffffff", font=title_font)
        style.configure("Muted.TLabel", background="#0f172a", foreground="#cbd5e1", font=("Segoe UI", 10))
        style.configure("VerseTitle.TLabel", background="#fffbeb", foreground="#92400e", font=("Segoe UI", 11, "bold"))
        style.configure("VerseText.TLabel", background="#fffbeb", foreground="#1f2937", font=("Segoe UI", 12, "bold"))
        style.configure("Section.TLabel", background="#ffffff", foreground="#0f172a", font=section_font)
        style.configure("Stat.TLabel", background="#ffffff", foreground="#64748b", font=("Segoe UI", 10))
        style.configure("StatNumber.TLabel", background="#ffffff", foreground="#0f766e", font=("Segoe UI", 24, "bold"))

        style.configure("TEntry", fieldbackground="#ffffff", foreground="#111827", padding=(8, 6), bordercolor="#cbd5e1")
        style.configure("TCombobox", fieldbackground="#ffffff", foreground="#111827", padding=(8, 6), bordercolor="#cbd5e1")
        style.map("TEntry", bordercolor=[("focus", "#0f766e")])
        style.map("TCombobox", bordercolor=[("focus", "#0f766e")])

        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=(12, 8), background="#e2e8f0", foreground="#0f172a")
        style.map("TButton", background=[("active", "#cbd5e1")], foreground=[("active", "#0f172a")])
        style.configure("Primary.TButton", background="#0f766e", foreground="#ffffff")
        style.map("Primary.TButton", background=[("active", "#115e59")], foreground=[("active", "#ffffff")])

        style.configure("TNotebook", background="#eef3f8", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 10), background="#dbe4ee", foreground="#334155", font=("Segoe UI", 10, "bold"))
        style.map(
            "TNotebook.Tab",
            background=[("selected", "#ffffff"), ("active", "#e8eef6")],
            foreground=[("selected", "#0f172a"), ("active", "#0f766e")],
        )

        style.configure(
            "Treeview",
            rowheight=36,
            font=("Segoe UI", 10),
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#1f2937",
            bordercolor="#e2e8f0",
            lightcolor="#e2e8f0",
            darkcolor="#e2e8f0",
        )
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#f1f5f9", foreground="#0f172a")
        style.map("Treeview", background=[("selected", "#0f766e")], foreground=[("selected", "#ffffff")])
    # نهاية دالة setup_styles

    def show_random_verse(self, target_date=None):
        # بداية دالة show_random_verse: تعرض معلومات للمستخدم.
        if not VERSES_FILE.exists():
            VERSES_FILE.write_text(
                "# اكتب كل آية في سطر منفصل\n# أي سطر يبدأ بعلامة # لن يظهر في البرنامج\n",
                encoding="utf-8",
            )
            if hasattr(self, "verse_var"):
                self.verse_var.set(f"اكتب الآيات في الملف الخارجي: {VERSES_FILE}")
            return

        verses = [
            line.strip()
            for line in VERSES_FILE.read_text(encoding="utf-8-sig").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        if verses:
            verse_date = target_date or date.today()
            if isinstance(verse_date, str):
                verse_date = datetime.strptime(verse_date, "%Y-%m-%d").date()
            verse_index = verse_date.toordinal() % len(verses)
            self.verse_var.set(verses[verse_index])
        else:
            self.verse_var.set(f"اكتب الآيات في الملف الخارجي: {VERSES_FILE}")
    # نهاية دالة show_random_verse

    def create_scrollable_tab(self, parent):
        # بداية دالة create_scrollable_tab: تنفذ جزءًا من منطق البرنامج.
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)

        canvas = tk.Canvas(parent, bg="#eef3f8", highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        content = ttk.Frame(canvas, padding=16, style="Page.TFrame")
        window_id = canvas.create_window((0, 0), window=content, anchor="nw")

        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=scrollbar.set)

        def update_scroll_region(_event=None):
            # بداية دالة update_scroll_region: تنفذ جزءًا من منطق البرنامج.
            canvas.configure(scrollregion=canvas.bbox("all"))
        # نهاية دالة update_scroll_region

        def fit_content_width(event):
            # بداية دالة fit_content_width: تنفذ جزءًا من منطق البرنامج.
            canvas.itemconfigure(window_id, width=event.width)
        # نهاية دالة fit_content_width

        def on_mousewheel(event):
            # بداية دالة on_mousewheel: تتعامل مع حدث من أحداث الواجهة.
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        # نهاية دالة on_mousewheel

        content.bind("<Configure>", update_scroll_region)
        canvas.bind("<Configure>", fit_content_width)
        content.bind("<Enter>", lambda _event: canvas.bind_all("<MouseWheel>", on_mousewheel))
        content.bind("<Leave>", lambda _event: canvas.unbind_all("<MouseWheel>"))
        return content
    # نهاية دالة create_scrollable_tab

    def build_ui(self):
        # بداية دالة build_ui: تبني جزءًا من واجهة البرنامج.
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        shell = ttk.Frame(self, padding=18, style="Page.TFrame")
        shell.grid(row=0, column=0, sticky="nsew")
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(2, weight=1)

        header = ttk.Frame(shell, style="Sidebar.TFrame", padding=(22, 24))
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="نظام إدارة المخدومين", style="Title.TLabel").grid(row=0, column=0, sticky="e")
        ttk.Label(header, text="ميناس عماد - كنيسة مكسيموس ودوماديوس", style="Muted.TLabel").grid(
            row=1, column=0, sticky="e", pady=(8, 0)
        )

        verse_card = ttk.Frame(shell, style="VerseCard.TFrame", padding=(18, 12))
        verse_card.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        verse_card.columnconfigure(0, weight=1)
        self.verse_var = tk.StringVar(value="")
        ttk.Label(verse_card, text="آية اليوم", style="VerseTitle.TLabel").grid(row=0, column=0, sticky="e")
        ttk.Label(
            verse_card,
            textvariable=self.verse_var,
            style="VerseText.TLabel",
            anchor="e",
            justify="right",
            wraplength=980,
        ).grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.notebook = ttk.Notebook(shell)
        self.notebook.grid(row=2, column=0, sticky="nsew")

        self.attendance_tab_shell = ttk.Frame(self.notebook, style="Page.TFrame")
        self.attendance_tab = self.create_scrollable_tab(self.attendance_tab_shell)
        self.servant_tab = ttk.Frame(self.notebook, padding=16)
        self.family_tab = ttk.Frame(self.notebook, padding=16)
        self.activities_tab_shell = ttk.Frame(self.notebook, style="Page.TFrame")
        self.activities_tab = self.create_scrollable_tab(self.activities_tab_shell)
        self.followup_tab_shell = ttk.Frame(self.notebook, style="Page.TFrame")
        self.followup_tab = self.create_scrollable_tab(self.followup_tab_shell)

        self.notebook.add(self.attendance_tab_shell, text="الحضور")
        self.notebook.add(self.servant_tab, text="تسجيل مخدوم")
        self.notebook.add(self.family_tab, text="الأسر")
        self.notebook.add(self.activities_tab_shell, text="الأنشطة")
        self.notebook.add(self.followup_tab_shell, text="الافتقاد")

        self.build_attendance_tab(self.attendance_tab)
        self.build_servant_form(self.servant_tab)
        self.build_family_section(self.family_tab)
        self.build_activities_section(self.activities_tab)
        self.build_followup_section(self.followup_tab)
    # نهاية دالة build_ui

    def build_servant_form(self, parent):
        # بداية دالة build_servant_form: تبني جزءًا من واجهة البرنامج.
        form_panel = ttk.Frame(parent, padding=(18, 10), style="Card.TFrame")
        form_panel.grid(row=0, column=0, sticky="new")
        parent.columnconfigure(0, weight=1)
        form_panel.columnconfigure(0, weight=1)
        form_panel.columnconfigure(1, weight=1)
        ttk.Label(form_panel, text="إضافة مخدوم", style="Section.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="e", pady=(0, 8)
        )

        self.name_var = tk.StringVar()
        self.group_var = tk.StringVar()
        self.birth_date_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.mother_phone_var = tk.StringVar()
        self.father_phone_var = tk.StringVar()
        self.address_var = tk.StringVar()
        self.person_notes_var = tk.StringVar()
        self.photo_var = tk.StringVar()
        self.photo_status_var = tk.StringVar(value="لم يتم اختيار صورة")
        self.person_family_var = tk.StringVar()

        self.add_form_field(form_panel, 1, 1, "اسم المخدوم", self.name_var)
        self.add_form_field(form_panel, 1, 0, "تاريخ الميلاد", self.birth_date_var)

        family_field = ttk.Frame(form_panel)
        family_field.grid(row=2, column=1, sticky="ew", padx=(8, 0), pady=(0, 8))
        family_field.columnconfigure(0, weight=1)
        ttk.Label(family_field, text="الأسرة").grid(row=0, column=0, sticky="e")
        self.person_family_box = ttk.Combobox(
            family_field,
            textvariable=self.person_family_var,
            values=[],
            state="readonly",
            justify="right",
        )
        self.person_family_box.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        stage_field = ttk.Frame(form_panel)
        stage_field.grid(row=2, column=0, sticky="ew", padx=(8, 8), pady=(0, 8))
        stage_field.columnconfigure(0, weight=1)
        ttk.Label(stage_field, text="السنة الدراسية").grid(row=0, column=0, sticky="e")
        self.stage_box = ttk.Combobox(
            stage_field,
            textvariable=self.group_var,
            values=STAGE_OPTIONS,
            state="readonly",
            justify="right",
        )
        self.stage_box.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self.group_var.set(STAGE_OPTIONS[0])

        self.add_form_field(form_panel, 3, 1, "رقم هاتف المخدوم", self.phone_var)
        self.add_form_field(form_panel, 4, 1, "رقم هاتف الأم", self.mother_phone_var)
        self.add_form_field(form_panel, 4, 0, "رقم هاتف الأب", self.father_phone_var)
        self.add_form_field(form_panel, 5, 1, "ملاحظات", self.person_notes_var)
        self.add_form_field(form_panel, 5, 0, "العنوان", self.address_var)

        photo_row = ttk.Frame(form_panel)
        photo_row.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(2, 8))
        photo_row.columnconfigure(0, weight=1)
        ttk.Label(photo_row, text="الصورة").grid(row=0, column=1, sticky="e", padx=(8, 0))
        ttk.Label(photo_row, textvariable=self.photo_status_var).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ttk.Button(photo_row, text="اختيار", command=self.choose_photo).grid(row=0, column=2)

        ttk.Button(form_panel, text="إضافة المخدوم", style="Primary.TButton", command=self.add_person).grid(
            row=7, column=0, columnspan=2, sticky="ew"
        )
    # نهاية دالة build_servant_form

    def build_day_panel(self, parent, row=0):
        # بداية دالة build_day_panel: تبني جزءًا من واجهة البرنامج.
        day_panel = ttk.Frame(parent, padding=16, style="Card.TFrame")
        day_panel.grid(row=row, column=0, sticky="ew", pady=(12, 0))
        day_panel.columnconfigure(0, weight=1)
        ttk.Label(day_panel, text="إعداد اليوم", style="Section.TLabel").grid(row=0, column=0, sticky="e", pady=(0, 8))

        ttk.Label(day_panel, text="التاريخ بصيغة YYYY-MM-DD", background="#ffffff").grid(row=1, column=0, sticky="e")
        self.date_var = tk.StringVar(value=date.today().isoformat())
        date_entry = ttk.Entry(day_panel, textvariable=self.date_var, justify="center", takefocus=False)
        date_entry.grid(row=2, column=0, sticky="ew", pady=(4, 10))
        date_entry.bind("<Return>", lambda _event: self.change_date())

        ttk.Button(day_panel, text="تغيير التاريخ", command=self.change_date, takefocus=False).grid(row=3, column=0, sticky="ew", pady=(0, 7))
        ttk.Button(day_panel, text="مسح تسجيل اليوم", command=self.clear_today).grid(row=4, column=0, sticky="ew", pady=(0, 7))
        ttk.Button(day_panel, text="أعياد الميلاد", command=self.open_birthdays_by_month).grid(row=5, column=0, sticky="ew", pady=(0, 7))
        ttk.Button(day_panel, text="افتقاد حسب التاريخ", command=self.open_followups_by_date_range).grid(
            row=6, column=0, sticky="ew", pady=(0, 7)
        )
        ttk.Button(day_panel, text="تواريخ الحضور", command=self.open_attendance_dates).grid(
            row=7, column=0, sticky="ew"
        )
    # نهاية دالة build_day_panel

    def build_attendance_tab(self, workspace):
        # بداية دالة build_attendance_tab: تبني جزءًا من واجهة البرنامج.
        workspace.columnconfigure(0, weight=0)
        workspace.columnconfigure(1, weight=1)
        workspace.rowconfigure(0, weight=1)

        side = ttk.Frame(workspace)
        side.grid(row=0, column=0, sticky="nsw", padx=(0, 14))
        side.columnconfigure(0, weight=1)

        main = ttk.Frame(workspace)
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(4, weight=1)

        self.title_var = tk.StringVar()
        self.build_day_panel(side, row=0)
        ttk.Label(main, textvariable=self.title_var, font=("Segoe UI", 18, "bold")).grid(row=0, column=0, sticky="e")

        controls = ttk.Frame(main)
        controls.grid(row=1, column=0, sticky="ew", pady=(12, 12))
        controls.columnconfigure(0, weight=1)

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_args: self.refresh())
        self.search_entry = ttk.Entry(controls, textvariable=self.search_var, justify="right")
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        self.filter_var = tk.StringVar(value="كل الحالات")
        filter_box = ttk.Combobox(
            controls,
            textvariable=self.filter_var,
            values=list(FILTER_OPTIONS.keys()),
            state="readonly",
            width=18,
            justify="right",
        )
        filter_box.grid(row=0, column=1, sticky="e")
        filter_box.bind("<<ComboboxSelected>>", lambda _event: self.refresh())

        self.build_stats(main)
        self.build_people_table(main)
        self.build_actions(main)
    # نهاية دالة build_attendance_tab

    def build_family_section(self, parent):
        # بداية دالة build_family_section: تبني جزءًا من واجهة البرنامج.
        panel = ttk.Frame(parent, padding=18, style="Card.TFrame")
        panel.grid(row=0, column=0, sticky="new", pady=(0, 12))
        parent.columnconfigure(0, weight=1)
        panel.columnconfigure(0, weight=1)
        panel.columnconfigure(3, weight=1)

        ttk.Label(panel, text="الأسر", style="Section.TLabel").grid(row=0, column=4, sticky="e", pady=(0, 8))

        self.family_name_var = tk.StringVar()
        self.family_capacity_var = tk.StringVar()
        self.family_servant_var = tk.StringVar()
        ttk.Label(panel, text="اسم الأسرة").grid(row=1, column=5, sticky="e", padx=(0, 6))
        ttk.Entry(panel, textvariable=self.family_name_var, justify="right").grid(row=1, column=4, sticky="ew", padx=(0, 12))
        capacity_field = ttk.Frame(panel)
        capacity_field.grid(row=1, column=2, columnspan=2, sticky="e", padx=(0, 12))
        ttk.Label(capacity_field, text="العدد").grid(row=0, column=1, sticky="e", padx=(0, 6))
        ttk.Entry(capacity_field, textvariable=self.family_capacity_var, justify="center", width=10).grid(
            row=0, column=0, sticky="e"
        )
        ttk.Button(panel, text="إضافة أسرة", command=self.add_family).grid(row=1, column=1, sticky="ew", padx=(0, 8))
        ttk.Button(panel, text="حذف الأسرة", command=self.delete_selected_family).grid(row=1, column=0, sticky="ew")

        ttk.Label(panel, text="اسم الخادم").grid(row=2, column=5, sticky="e", padx=(0, 6), pady=(10, 0))
        ttk.Entry(panel, textvariable=self.family_servant_var, justify="right").grid(
            row=2, column=4, sticky="ew", padx=(0, 12), pady=(10, 0)
        )
        ttk.Button(panel, text="إضافة خادم للأسرة المحددة", command=self.add_family_servant).grid(
            row=2, column=1, columnspan=3, sticky="ew", padx=(0, 8), pady=(10, 0)
        )
        family_columns = ("name", "capacity", "used", "remaining", "servants")
        self.family_tree = ttk.Treeview(panel, columns=family_columns, show="headings", height=4, selectmode="browse")
        headings = {
            "name": "اسم الأسرة",
            "capacity": "العدد",
            "used": "المضاف",
            "remaining": "المتبقي",
            "servants": "الخدام",
        }
        for column, heading in headings.items():
            self.family_tree.heading(column, text=heading)
            self.family_tree.column(column, width=120, anchor="center")
        self.family_tree.column("name", width=220, anchor="e")
        self.family_tree.grid(row=3, column=0, columnspan=6, sticky="ew", pady=(10, 0))
        self.family_tree.bind("<<TreeviewSelect>>", self.on_family_select)
        self.family_tree.bind("<Double-1>", lambda _event: self.open_family_details())
    # نهاية دالة build_family_section

    def build_activities_section(self, parent):
        # بداية دالة build_activities_section: تبني جزءًا من واجهة البرنامج.
        panel = ttk.Frame(parent, padding=18, style="Card.TFrame")
        panel.grid(row=0, column=0, sticky="new", pady=(0, 12))
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)
        panel.columnconfigure(0, weight=1)

        ttk.Label(panel, text="الأنشطة", style="Section.TLabel").grid(row=0, column=2, sticky="e", pady=(0, 8))

        self.activity_name_var = tk.StringVar()
        ttk.Label(panel, text="اسم النشاط").grid(row=1, column=3, sticky="e", padx=(0, 6))
        ttk.Entry(panel, textvariable=self.activity_name_var, justify="right").grid(
            row=1, column=2, sticky="ew", padx=(0, 12)
        )
        ttk.Button(panel, text="إضافة نشاط", command=self.add_activity).grid(row=1, column=1, sticky="ew", padx=(0, 8))
        ttk.Button(panel, text="حذف النشاط", command=self.delete_selected_activity).grid(row=1, column=0, sticky="ew")

        self.activities_tree = ttk.Treeview(panel, columns=("name",), show="headings", height=8, selectmode="browse")
        self.activities_tree.heading("name", text="اسم النشاط")
        self.activities_tree.column("name", width=260, anchor="e")
        self.activities_tree.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(10, 0))
        self.activities_tree.bind("<<TreeviewSelect>>", self.on_activity_select)

        eligibility_panel = ttk.Frame(parent, padding=18, style="Card.TFrame")
        eligibility_panel.grid(row=1, column=0, sticky="nsew")
        eligibility_panel.columnconfigure(0, weight=1)
        eligibility_panel.rowconfigure(3, weight=1)
        parent.rowconfigure(1, weight=1)

        ttk.Label(eligibility_panel, text="المؤهلين حسب نسبة الحضور", style="Section.TLabel").grid(
            row=0, column=6, sticky="e", pady=(0, 8)
        )

        activities = self.state_data.get("activities", DEFAULT_ACTIVITIES.copy())
        first_activity = activities[0] if activities else ""
        self.eligibility_activity_var = tk.StringVar(value=first_activity)
        self.minimum_percentage_var = tk.StringVar(value=str(self.get_activity_minimum(first_activity)))
        weights = self.state_data.get("attendance_weights", DEFAULT_ATTENDANCE_WEIGHTS.copy())
        self.present_weight_var = tk.StringVar(value=str(weights.get("present", 100)))
        self.late_weight_var = tk.StringVar(value=str(weights.get("late", 50)))
        self.excused_weight_var = tk.StringVar(value=str(weights.get("excused", 75)))
        self.absent_weight_var = tk.StringVar(value=str(weights.get("absent", 0)))

        ttk.Label(eligibility_panel, text="النشاط").grid(row=1, column=7, sticky="e", padx=(0, 6))
        self.eligibility_activity_box = ttk.Combobox(
            eligibility_panel,
            textvariable=self.eligibility_activity_var,
            values=[],
            state="readonly",
            justify="right",
            width=16,
        )
        self.eligibility_activity_box.grid(row=1, column=6, sticky="ew", padx=(0, 10))
        self.eligibility_activity_box.bind("<<ComboboxSelected>>", lambda _event: self.on_eligibility_activity_change())

        ttk.Label(eligibility_panel, text="النسبة الأدنى").grid(row=1, column=5, sticky="e", padx=(0, 6))
        ttk.Entry(eligibility_panel, textvariable=self.minimum_percentage_var, justify="center", width=8).grid(
            row=1, column=4, sticky="ew", padx=(0, 10)
        )
        ttk.Label(eligibility_panel, text="حاضر").grid(row=1, column=3, sticky="e", padx=(0, 6))
        ttk.Entry(eligibility_panel, textvariable=self.present_weight_var, justify="center", width=8).grid(
            row=1, column=2, sticky="ew", padx=(0, 10)
        )
        ttk.Label(eligibility_panel, text="نسبة المتأخر").grid(row=2, column=7, sticky="e", padx=(0, 6), pady=(8, 0))
        ttk.Entry(eligibility_panel, textvariable=self.late_weight_var, justify="center", width=8).grid(
            row=2, column=6, sticky="ew", padx=(0, 10), pady=(8, 0)
        )
        ttk.Label(eligibility_panel, text="نسبة الإذن").grid(row=2, column=5, sticky="e", padx=(0, 6), pady=(8, 0))
        ttk.Entry(eligibility_panel, textvariable=self.excused_weight_var, justify="center", width=8).grid(
            row=2, column=4, sticky="ew", padx=(0, 10), pady=(8, 0)
        )
        ttk.Label(eligibility_panel, text="نسبة الغائب").grid(row=2, column=3, sticky="e", padx=(0, 6), pady=(8, 0))
        ttk.Entry(eligibility_panel, textvariable=self.absent_weight_var, justify="center", width=8).grid(
            row=2, column=2, sticky="ew", padx=(0, 10), pady=(8, 0)
        )
        ttk.Button(eligibility_panel, text="عرض المؤهلين", command=self.refresh_eligible_people).grid(
            row=1, column=0, sticky="nsew", padx=(0, 8)
        )
        ttk.Button(eligibility_panel, text="تصدير CSV", command=self.export_activity_participation_csv).grid(
            row=2, column=0, sticky="nsew", padx=(0, 8), pady=(8, 0)
        )

        eligible_columns = ("name", "activity", "present", "late", "excused", "absent", "percentage", "minimum", "result")
        self.eligible_tree = ttk.Treeview(
            eligibility_panel, columns=eligible_columns, show="headings", height=8, selectmode="browse"
        )
        eligible_headings = {
            "name": "اسم المخدوم",
            "activity": "النشاط",
            "present": "حاضر",
            "late": "عدد المتأخر",
            "excused": "عدد الإذن",
            "absent": "غائب",
            "percentage": "النسبة",
            "minimum": "المطلوب",
            "result": "الحالة",
        }
        for column, heading in eligible_headings.items():
            self.eligible_tree.heading(column, text=heading)
            self.eligible_tree.column(column, width=105, anchor="center")
        self.eligible_tree.column("name", width=180, anchor="e")
        self.eligible_tree.column("activity", width=130, anchor="e")
        self.eligible_tree.grid(row=3, column=0, columnspan=8, sticky="nsew", pady=(12, 0))

        eligible_scrollbar = ttk.Scrollbar(eligibility_panel, orient="vertical", command=self.eligible_tree.yview)
        eligible_scrollbar.grid(row=3, column=8, sticky="ns", pady=(12, 0))
        self.eligible_tree.configure(yscrollcommand=eligible_scrollbar.set)

        subscriptions_panel = ttk.Frame(parent, padding=18, style="Card.TFrame")
        subscriptions_panel.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
        subscriptions_panel.columnconfigure(0, weight=1)
        subscriptions_panel.rowconfigure(3, weight=1)

        ttk.Label(subscriptions_panel, text="اشتراك الأنشطة", style="Section.TLabel").grid(
            row=0, column=6, sticky="e", pady=(0, 8)
        )

        self.subscription_activity_var = tk.StringVar(value=first_activity)
        self.activity_price_var = tk.StringVar(value=str(self.get_activity_price(first_activity)))
        self.activity_subscription_search_var = tk.StringVar()
        self.activity_subscriber_count_var = tk.StringVar(value="العدد: 0")
        self.activity_subscriber_total_var = tk.StringVar(value="الإجمالي: 0")

        ttk.Label(subscriptions_panel, text="النشاط").grid(row=1, column=7, sticky="e", padx=(0, 6))
        self.subscription_activity_box = ttk.Combobox(
            subscriptions_panel,
            textvariable=self.subscription_activity_var,
            values=[],
            state="readonly",
            justify="right",
            width=16,
        )
        self.subscription_activity_box.grid(row=1, column=6, sticky="ew", padx=(0, 10))
        self.subscription_activity_box.bind("<<ComboboxSelected>>", lambda _event: self.on_subscription_activity_change())

        ttk.Label(subscriptions_panel, text="السعر").grid(row=1, column=5, sticky="e", padx=(0, 6))
        ttk.Entry(subscriptions_panel, textvariable=self.activity_price_var, justify="center", width=10).grid(
            row=1, column=4, sticky="ew", padx=(0, 10)
        )
        ttk.Label(subscriptions_panel, text="بحث").grid(row=1, column=3, sticky="e", padx=(0, 6))
        self.activity_subscription_search_var.trace_add("write", lambda *_args: self.refresh_activity_subscription_list())
        ttk.Entry(
            subscriptions_panel,
            textvariable=self.activity_subscription_search_var,
            justify="right",
        ).grid(row=1, column=0, columnspan=3, sticky="ew", padx=(0, 10))

        ttk.Button(subscriptions_panel, text="مشترك", command=lambda: self.set_activity_subscription(True)).grid(
            row=2, column=6, sticky="ew", padx=(0, 8), pady=(8, 0)
        )
        ttk.Button(subscriptions_panel, text="غير مشترك", command=lambda: self.set_activity_subscription(False)).grid(
            row=2, column=5, sticky="ew", padx=(0, 8), pady=(8, 0)
        )
        ttk.Button(subscriptions_panel, text="حفظ السعر", command=self.save_activity_price).grid(
            row=2, column=4, sticky="ew", padx=(0, 8), pady=(8, 0)
        )
        ttk.Label(subscriptions_panel, textvariable=self.activity_subscriber_count_var, style="Section.TLabel").grid(
            row=2, column=2, sticky="e", pady=(8, 0)
        )
        ttk.Label(subscriptions_panel, textvariable=self.activity_subscriber_total_var, style="Section.TLabel").grid(
            row=2, column=0, sticky="e", pady=(8, 0)
        )

        subscription_columns = ("name", "status", "price")
        self.activity_subscription_tree = ttk.Treeview(
            subscriptions_panel, columns=subscription_columns, show="headings", height=10, selectmode="browse"
        )
        subscription_headings = {"name": "اسم المخدوم", "status": "الحالة", "price": "السعر"}
        subscription_widths = {"name": 260, "status": 130, "price": 120}
        for column, heading in subscription_headings.items():
            self.activity_subscription_tree.heading(column, text=heading)
            self.activity_subscription_tree.column(column, width=subscription_widths[column], anchor="center")
        self.activity_subscription_tree.column("name", anchor="e")
        self.activity_subscription_tree.grid(row=3, column=0, columnspan=8, sticky="nsew", pady=(12, 0))

        subscription_scrollbar = ttk.Scrollbar(
            subscriptions_panel, orient="vertical", command=self.activity_subscription_tree.yview
        )
        subscription_scrollbar.grid(row=3, column=8, sticky="ns", pady=(12, 0))
        self.activity_subscription_tree.configure(yscrollcommand=subscription_scrollbar.set)
    # نهاية دالة build_activities_section

    def build_followup_section(self, parent):
        # بداية دالة build_followup_section: تبني جزءًا من واجهة البرنامج.
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)

        form_panel = ttk.Frame(parent, padding=18, style="Card.TFrame")
        form_panel.grid(row=0, column=0, sticky="new", pady=(0, 12))
        form_panel.columnconfigure(0, weight=1)
        form_panel.columnconfigure(1, weight=1)

        ttk.Label(form_panel, text="تسجيل افتقاد", style="Section.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="e", pady=(0, 12)
        )

        self.followup_person_var = tk.StringVar()
        self.followup_type_var = tk.StringVar(value=FOLLOWUP_TYPES[0])
        self.followup_date_var = tk.StringVar(value=date.today().isoformat())
        self.followup_reminder_var = tk.StringVar(value="بعد 7 أيام")

        person_field = ttk.Frame(form_panel)
        person_field.grid(row=1, column=1, sticky="ew", padx=(8, 8), pady=(0, 12))
        person_field.columnconfigure(0, weight=1)
        ttk.Label(person_field, text="المخدوم").grid(row=0, column=0, sticky="e")
        self.followup_person_box = ttk.Combobox(
            person_field,
            textvariable=self.followup_person_var,
            values=[],
            state="normal",
            justify="right",
        )
        self.followup_person_box.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self.followup_person_box.bind("<<ComboboxSelected>>", lambda _event: self.refresh_followup_table())
        self.followup_person_box.bind("<KeyRelease>", self.filter_followup_people)
        self.followup_person_box.bind("<Button-1>", self.filter_followup_people)
        self.followup_person_box.bind("<Double-Button-1>", lambda _event: self.open_followup_history())

        type_field = ttk.Frame(form_panel)
        type_field.grid(row=1, column=0, sticky="ew", padx=(8, 8), pady=(0, 12))
        type_field.columnconfigure(0, weight=1)
        ttk.Label(type_field, text="نوع الافتقاد").grid(row=0, column=0, sticky="e")
        ttk.Combobox(
            type_field,
            textvariable=self.followup_type_var,
            values=FOLLOWUP_TYPES,
            state="readonly",
            justify="right",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

        self.add_form_field(form_panel, 2, 1, "تاريخ الافتقاد YYYY-MM-DD", self.followup_date_var)

        reminder_field = ttk.Frame(form_panel)
        reminder_field.grid(row=2, column=0, sticky="ew", padx=(8, 8), pady=(0, 12))
        reminder_field.columnconfigure(0, weight=1)
        ttk.Label(reminder_field, text="الافتقاد القادم بعد").grid(row=0, column=0, sticky="e")
        ttk.Combobox(
            reminder_field,
            textvariable=self.followup_reminder_var,
            values=list(FOLLOWUP_REMINDER_OPTIONS.keys()),
            state="readonly",
            justify="right",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

        details_frame = ttk.Frame(form_panel)
        details_frame.grid(row=3, column=0, columnspan=2, sticky="ew", padx=8, pady=(0, 12))
        details_frame.columnconfigure(0, weight=1)
        ttk.Label(details_frame, text="ملاحظات").grid(row=0, column=0, sticky="e")
        self.followup_details_text = tk.Text(
            details_frame,
            height=4,
            wrap="word",
            font=("Segoe UI", 10),
            bg="#ffffff",
            fg="#111827",
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground="#cbd5e1",
            highlightcolor="#0f766e",
        )
        self.followup_details_text.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        buttons = ttk.Frame(form_panel)
        buttons.grid(row=4, column=0, columnspan=2, sticky="ew", padx=8)
        buttons.columnconfigure(0, weight=1)
        buttons.columnconfigure(1, weight=1)
        ttk.Button(buttons, text="حفظ الافتقاد", style="Primary.TButton", command=self.add_followup_record).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ttk.Button(buttons, text="حذف السجل المحدد", command=self.delete_selected_followup).grid(
            row=0, column=1, sticky="ew", padx=(6, 0)
        )

        table_panel = ttk.Frame(parent, padding=(22, 20), style="Card.TFrame")
        table_panel.grid(row=1, column=0, sticky="nsew")
        table_panel.columnconfigure(0, weight=1)
        table_panel.columnconfigure(1, weight=0)
        table_panel.rowconfigure(1, weight=1)

        search_bar = ttk.Frame(table_panel)
        search_bar.grid(row=0, column=0, columnspan=2, sticky="e", pady=(0, 12))
        self.followup_search_var = tk.StringVar()
        self.followup_search_var.trace_add("write", lambda *_args: self.refresh_followup_table())
        search_entry = ttk.Entry(search_bar, textvariable=self.followup_search_var, justify="right", width=34)
        search_entry.grid(row=0, column=0, sticky="e", padx=(0, 8))
        ttk.Label(search_bar, text="بحث").grid(row=0, column=1, sticky="e")

        followup_columns = ("name",)
        self.followup_tree = ttk.Treeview(
            table_panel,
            columns=followup_columns,
            show="headings",
            height=11,
            selectmode="browse",
        )
        followup_headings = {
            "name": "اسم المخدوم",
        }
        followup_widths = {"name": 760}
        for column, heading in followup_headings.items():
            self.followup_tree.heading(column, text=heading)
            self.followup_tree.column(column, width=followup_widths[column], anchor="e")
        self.followup_tree.grid(row=1, column=0, sticky="nsew")
        self.followup_tree.bind("<<TreeviewSelect>>", self.on_followup_select)
        self.followup_tree.bind("<Double-1>", lambda _event: self.open_followup_history())

        followup_scrollbar = ttk.Scrollbar(table_panel, orient="vertical", command=self.followup_tree.yview)
        followup_scrollbar.grid(row=1, column=1, sticky="ns")
        self.followup_tree.configure(yscrollcommand=followup_scrollbar.set)
    # نهاية دالة build_followup_section

    def build_stats(self, parent):
        # بداية دالة build_stats: تبني جزءًا من واجهة البرنامج.
        stats = ttk.Frame(parent)
        stats.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        for index in range(5):
            stats.columnconfigure(index, weight=1)

        self.total_var = tk.StringVar(value="0")
        self.present_var = tk.StringVar(value="0")
        self.absent_var = tk.StringVar(value="0")
        self.late_var = tk.StringVar(value="0")
        self.excused_var = tk.StringVar(value="0")
        self.make_stat(stats, 0, "الإجمالي", self.total_var)
        self.make_stat(stats, 1, "حاضر", self.present_var)
        self.make_stat(stats, 2, "غائب", self.absent_var)
        self.make_stat(stats, 3, "متأخر", self.late_var)
        self.make_stat(stats, 4, "إذن", self.excused_var)
    # نهاية دالة build_stats

    def build_people_table(self, parent):
        # بداية دالة build_people_table: تبني جزءًا من واجهة البرنامج.
        table_area = ttk.Frame(parent)
        table_area.grid(row=4, column=0, sticky="nsew")
        table_area.columnconfigure(0, weight=1)
        table_area.rowconfigure(0, weight=1)

        columns = (
            "name",
            "birth_date",
            "family",
            "group",
            "phone",
            "mother_phone",
            "father_phone",
            "address",
            "status",
            "note",
        )
        self.tree = ttk.Treeview(table_area, columns=columns, show="headings", height=9, selectmode="browse")
        headings = {
            "name": "اسم المخدوم",
            "birth_date": "تاريخ الميلاد",
            "family": "الأسرة",
            "group": "السنة الدراسية",
            "phone": "رقم هاتف المخدوم",
            "mother_phone": "رقم هاتف الأم",
            "father_phone": "رقم هاتف الأب",
            "address": "العنوان",
            "status": "الحالة",
            "note": "ملاحظة",
        }
        widths = {
            "name": 160,
            "birth_date": 110,
            "family": 120,
            "group": 105,
            "phone": 110,
            "mother_phone": 110,
            "father_phone": 110,
            "address": 180,
            "status": 95,
            "note": 160,
        }
        for column, heading in headings.items():
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=widths[column], anchor="e" if column != "status" else "center")
        self.tree["displaycolumns"] = tuple(reversed(columns))
        self.tree.tag_configure("birthday_today", background="#fff3bf")
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", lambda _event: self.open_selected_details())
        self.tree.bind("<Return>", lambda _event: self.open_selected_details())

        scrollbar_y = ttk.Scrollbar(table_area, orient="vertical", command=self.tree.yview)
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x = ttk.Scrollbar(table_area, orient="horizontal", command=self.tree.xview)
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
    # نهاية دالة build_people_table

    def build_actions(self, parent):
        # بداية دالة build_actions: تبني جزءًا من واجهة البرنامج.
        action_bar = ttk.Frame(parent)
        action_bar.grid(row=5, column=0, sticky="ew", pady=(12, 0))
        for index in range(7):
            action_bar.columnconfigure(index, weight=1)

        ttk.Button(action_bar, text="حاضر", command=lambda: self.set_selected_status("present")).grid(
            row=0, column=0, sticky="ew", padx=3
        )
        ttk.Button(action_bar, text="غائب", command=lambda: self.set_selected_status("absent")).grid(
            row=0, column=1, sticky="ew", padx=3
        )
        ttk.Button(action_bar, text="متأخر", command=lambda: self.set_selected_status("late")).grid(
            row=0, column=2, sticky="ew", padx=3
        )
        ttk.Button(action_bar, text="إذن", command=lambda: self.set_selected_status("excused")).grid(
            row=0, column=3, sticky="ew", padx=3
        )
        ttk.Button(action_bar, text="عرض البيانات", command=self.open_selected_details).grid(
            row=0, column=4, sticky="ew", padx=3
        )
        ttk.Button(action_bar, text="تعديل البيانات", command=self.open_edit_selected).grid(
            row=0, column=5, sticky="ew", padx=3
        )
        ttk.Button(action_bar, text="حذف المخدوم", command=self.delete_selected).grid(row=0, column=6, sticky="ew", padx=3)

        details = ttk.Frame(parent)
        details.grid(row=6, column=0, sticky="ew", pady=(10, 0))
        details.columnconfigure(0, weight=1)
        self.photo_label_var = tk.StringVar(value="الصورة: لا توجد صورة")
        ttk.Label(details, textvariable=self.photo_label_var).grid(row=0, column=0, sticky="e", columnspan=3, pady=(0, 8))
        ttk.Label(details, text="ملاحظة الاسم المحدد").grid(row=1, column=2, sticky="e", padx=(8, 0))
        self.note_var = tk.StringVar()
        ttk.Entry(details, textvariable=self.note_var, justify="right").grid(row=1, column=0, sticky="ew")
        ttk.Button(details, text="حفظ الملاحظة", command=self.save_note).grid(row=1, column=1, padx=(0, 8))
    # نهاية دالة build_actions

    def add_form_field(self, parent, row, column, label, variable):
        # بداية دالة add_form_field: تضيف بيانات جديدة بعد التحقق منها.
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=column, sticky="ew", padx=(8, 8), pady=(0, 12))
        frame.columnconfigure(0, weight=1)
        ttk.Label(frame, text=label).grid(row=0, column=0, sticky="e")
        ttk.Entry(frame, textvariable=variable, justify="right").grid(row=1, column=0, sticky="ew", pady=(4, 0))
    # نهاية دالة add_form_field

    def make_stat(self, parent, column, label, variable):
        # بداية دالة make_stat: تنفذ جزءًا من منطق البرنامج.
        frame = ttk.Frame(parent, padding=16, style="Card.TFrame")
        frame.grid(row=0, column=column, sticky="ew", padx=5)
        ttk.Label(frame, text=label, style="Stat.TLabel").grid(row=0, column=0, sticky="e")
        ttk.Label(frame, textvariable=variable, style="StatNumber.TLabel").grid(row=1, column=0, sticky="e")
    # نهاية دالة make_stat

    def load_data(self):
        # بداية دالة load_data: تنفذ جزءًا من منطق البرنامج.
        fallback = {
            "current_date": date.today().isoformat(),
            "people": [],
            "records": {},
            "families": [],
            "activities": DEFAULT_ACTIVITIES.copy(),
            "activity_participation": {},
            "activity_minimums": {},
            "activity_prices": {},
            "activity_subscriptions": {},
            "followups": [],
            "attendance_weights": DEFAULT_ATTENDANCE_WEIGHTS.copy(),
            "eligibility_minimum": 75,
        }
        if not DATA_FILE.exists():
            return fallback
        try:
            with DATA_FILE.open("r", encoding="utf-8") as file:
                loaded = json.load(file)
            data = {**fallback, **loaded}
            data.setdefault("families", [])
            for family in data["families"]:
                family.setdefault("servants", [])
            data.setdefault("activity_participation", {})
            data.setdefault("activity_prices", {})
            data.setdefault("activity_subscriptions", {})
            activity_minimums = data.setdefault("activity_minimums", {})
            data.setdefault("followups", [])
            activities = data.setdefault("activities", [])
            for activity in activities:
                activity_minimums.setdefault(activity, data.get("eligibility_minimum", 75))
            weights = data.setdefault("attendance_weights", DEFAULT_ATTENDANCE_WEIGHTS.copy())
            for status, weight in DEFAULT_ATTENDANCE_WEIGHTS.items():
                weights.setdefault(status, weight)
            data.setdefault("eligibility_minimum", 75)
            return data
        except (json.JSONDecodeError, OSError):
            messagebox.showwarning("تنبيه", "تعذر قراءة ملف البيانات، سيتم البدء ببيانات فارغة.")
            return fallback
    # نهاية دالة load_data

    def save_data(self):
        # بداية دالة save_data: تحفظ التغييرات في حالة البرنامج أو ملف البيانات.
        current_date = self.date_var.get().strip() or date.today().isoformat()
        try:
            datetime.strptime(current_date, "%Y-%m-%d")
        except ValueError:
            current_date = date.today().isoformat()
            self.date_var.set(current_date)
        self.state_data["current_date"] = current_date
        with DATA_FILE.open("w", encoding="utf-8") as file:
            json.dump(self.state_data, file, ensure_ascii=False, indent=2)
    # نهاية دالة save_data

    def day_records(self):
        # بداية دالة day_records: تنفذ جزءًا من منطق البرنامج.
        current_date = self.date_var.get().strip()
        self.state_data.setdefault("records", {}).setdefault(current_date, {})
        return self.state_data["records"][current_date]
    # نهاية دالة day_records

    def add_family(self):
        # بداية دالة add_family: تضيف بيانات جديدة بعد التحقق منها.
        name = self.family_name_var.get().strip()
        capacity_text = self.family_capacity_var.get().strip()
        if not name:
            messagebox.showinfo("معلومة", "اكتب اسم الأسرة أولًا.")
            return
        if any(family["name"] == name for family in self.state_data.get("families", [])):
            messagebox.showerror("خطأ", "اسم الأسرة موجود بالفعل.")
            return
        if not capacity_text.isdigit() or int(capacity_text) <= 0:
            messagebox.showerror("خطأ", "عدد المخدومين في الأسرة لازم يكون رقم أكبر من صفر.")
            return

        self.state_data.setdefault("families", []).append(
            {"id": str(uuid.uuid4()), "name": name, "capacity": int(capacity_text), "servants": []}
        )
        self.family_name_var.set("")
        self.family_capacity_var.set("")
        self.save_data()
        self.refresh()
    # نهاية دالة add_family

    def add_family_servant(self):
        # بداية دالة add_family_servant: تضيف بيانات جديدة بعد التحقق منها.
        if not self.selected_family_id:
            messagebox.showinfo("معلومة", "اختر أسرة من الجدول أولًا.")
            return
        servant_name = self.family_servant_var.get().strip()
        if not servant_name:
            messagebox.showinfo("معلومة", "اكتب اسم الخادم أولًا.")
            return
        family = self.get_family(self.selected_family_id)
        if not family:
            return
        servants = family.setdefault("servants", [])
        if servant_name in servants:
            messagebox.showerror("خطأ", "اسم الخادم موجود بالفعل في هذه الأسرة.")
            return
        servants.append(servant_name)
        self.family_servant_var.set("")
        self.save_data()
        self.refresh()
    # نهاية دالة add_family_servant

    def delete_family_servant(self):
        # بداية دالة delete_family_servant: تحذف خادمًا من الأسرة المحددة فقط.
        if not self.selected_family_id:
            messagebox.showinfo("معلومة", "اختر أسرة من الجدول أولًا.")
            return
        servant_name = self.family_servant_var.get().strip()
        if not servant_name:
            messagebox.showinfo("معلومة", "اكتب اسم الخادم الذي تريد حذفه.")
            return
        family = self.get_family(self.selected_family_id)
        if not family:
            return
        servants = family.setdefault("servants", [])
        if servant_name not in servants:
            messagebox.showerror("خطأ", "اسم الخادم غير موجود في هذه الأسرة.")
            return
        if not messagebox.askyesno("تأكيد", f"هل تريد حذف الخادم {servant_name} من الأسرة؟"):
            return
        servants.remove(servant_name)
        self.family_servant_var.set("")
        self.save_data()
        self.refresh()
    # نهاية دالة delete_family_servant

    def on_family_select(self, _event=None):
        # بداية دالة on_family_select: تتعامل مع حدث من أحداث الواجهة.
        selected = self.family_tree.selection()
        self.selected_family_id = self.family_row_ids.get(selected[0]) if selected else None
    # نهاية دالة on_family_select

    def delete_selected_family(self):
        # بداية دالة delete_selected_family: تحذف البيانات المحددة بعد التأكيد.
        if not self.selected_family_id:
            messagebox.showinfo("معلومة", "اختر أسرة من جدول الأسر أولًا.")
            return
        family = self.get_family(self.selected_family_id)
        if not family:
            return
        if self.family_count(self.selected_family_id) > 0:
            messagebox.showerror("لا يمكن الحذف", "لا يمكن حذف أسرة بها مخدومين.")
            return
        if not messagebox.askyesno("تأكيد", f"هل تريد حذف أسرة {family['name']}؟"):
            return
        self.state_data["families"] = [item for item in self.state_data["families"] if item["id"] != self.selected_family_id]
        self.selected_family_id = None
        self.save_data()
        self.refresh()
    # نهاية دالة delete_selected_family

    def get_family(self, family_id):
        # بداية دالة get_family: ترجع قيمة أو بيانات من حالة البرنامج.
        return next((family for family in self.state_data.get("families", []) if family["id"] == family_id), None)
    # نهاية دالة get_family

    def get_family_name(self, family_id):
        # بداية دالة get_family_name: ترجع قيمة أو بيانات من حالة البرنامج.
        family = self.get_family(family_id)
        return family["name"] if family else "-"
    # نهاية دالة get_family_name

    def get_family_id_by_name(self, name):
        # بداية دالة get_family_id_by_name: ترجع قيمة أو بيانات من حالة البرنامج.
        family = next((item for item in self.state_data.get("families", []) if item["name"] == name), None)
        return family["id"] if family else None
    # نهاية دالة get_family_id_by_name

    def family_count(self, family_id):
        # بداية دالة family_count: تنفذ جزءًا من منطق البرنامج.
        return sum(1 for person in self.state_data.get("people", []) if person.get("family_id") == family_id)
    # نهاية دالة family_count

    def family_remaining(self, family_id):
        # بداية دالة family_remaining: تنفذ جزءًا من منطق البرنامج.
        family = self.get_family(family_id)
        if not family:
            return 0
        return int(family.get("capacity", 0)) - self.family_count(family_id)
    # نهاية دالة family_remaining

    def open_family_details(self):
        # بداية دالة open_family_details: تفتح نافذة أو قائمة لعرض بيانات محددة.
        if not self.selected_family_id:
            messagebox.showinfo("معلومة", "اختر أسرة من الجدول أولًا.")
            return
        family = self.get_family(self.selected_family_id)
        if not family:
            return

        members = [
            person for person in self.state_data.get("people", []) if person.get("family_id") == self.selected_family_id
        ]
        servants = family.setdefault("servants", [])

        window = tk.Toplevel(self)
        window.title(f"تفاصيل أسرة {family.get('name', '')}")
        window.geometry("820x520")
        window.minsize(700, 440)
        window.configure(bg="#eef3f8")
        window.transient(self)
        window.grab_set()

        container = ttk.Frame(window, padding=18, style="Card.TFrame")
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)
        container.rowconfigure(1, weight=1)

        title_var = tk.StringVar(value=f"أسرة {family.get('name', '')} - الخدام {len(servants)} - المشتركين {len(members)}")
        ttk.Label(container, textvariable=title_var, style="Section.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="e", pady=(0, 14)
        )

        servants_frame = ttk.Frame(container, padding=12, style="Card.TFrame")
        servants_frame.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        servants_frame.columnconfigure(0, weight=1)
        servants_frame.rowconfigure(1, weight=1)
        ttk.Label(servants_frame, text="الخدام", style="Section.TLabel").grid(row=0, column=0, sticky="e", pady=(0, 8))
        servants_tree = ttk.Treeview(servants_frame, columns=("name",), show="headings", height=10)
        servants_tree.heading("name", text="اسم الخادم")
        servants_tree.column("name", anchor="e", width=240)
        servants_tree.grid(row=1, column=0, sticky="nsew")

        def refresh_servants_tree():
            # بداية دالة refresh_servants_tree: تحدث قائمة الخدام داخل نافذة الأسرة.
            for item_id in servants_tree.get_children():
                servants_tree.delete(item_id)
            for servant in servants:
                servants_tree.insert("", "end", values=(servant,))
            title_var.set(f"أسرة {family.get('name', '')} - الخدام {len(servants)} - المشتركين {len(members)}")
        # نهاية دالة refresh_servants_tree

        def delete_selected_servant():
            # بداية دالة delete_selected_servant: تحذف الخادم المحدد من الأسرة.
            selected_servant = servants_tree.selection()
            if not selected_servant:
                messagebox.showinfo("معلومة", "اختر خادمًا من القائمة أولًا.")
                return
            servant_name = servants_tree.item(selected_servant[0], "values")[0]
            if not messagebox.askyesno("تأكيد", f"هل تريد حذف الخادم {servant_name} من الأسرة؟"):
                return
            servants.remove(servant_name)
            self.save_data()
            self.refresh()
            refresh_servants_tree()
        # نهاية دالة delete_selected_servant

        ttk.Button(servants_frame, text="حذف الخادم المحدد", command=delete_selected_servant).grid(
            row=2, column=0, sticky="ew", pady=(10, 0)
        )
        refresh_servants_tree()

        members_frame = ttk.Frame(container, padding=12, style="Card.TFrame")
        members_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        members_frame.columnconfigure(0, weight=1)
        members_frame.rowconfigure(1, weight=1)
        ttk.Label(members_frame, text="المشتركين في الأسرة", style="Section.TLabel").grid(
            row=0, column=0, sticky="e", pady=(0, 8)
        )
        members_tree = ttk.Treeview(members_frame, columns=("name", "phone"), show="headings", height=10)
        members_tree.heading("name", text="اسم المخدوم")
        members_tree.heading("phone", text="رقم هاتف المخدوم")
        members_tree.column("name", anchor="e", width=260)
        members_tree.column("phone", anchor="center", width=130)
        members_tree.grid(row=1, column=0, sticky="nsew")
        for member in members:
            members_tree.insert("", "end", values=(member.get("name", ""), member.get("phone", "")))

        ttk.Button(container, text="إغلاق", command=window.destroy).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(14, 0)
        )
    # نهاية دالة open_family_details

    def refresh_family_controls(self):
        # بداية دالة refresh_family_controls: تحدث البيانات والجداول الظاهرة.
        families = self.state_data.get("families", [])
        names = [family["name"] for family in families]
        self.person_family_box.configure(values=names)
        if self.person_family_var.get() not in names:
            self.person_family_var.set(names[0] if names else "")

        for item_id in self.family_tree.get_children():
            self.family_tree.delete(item_id)
        self.family_row_ids = {}
        for family in families:
            family.setdefault("servants", [])
            used = self.family_count(family["id"])
            capacity = int(family.get("capacity", 0))
            row_id = self.family_tree.insert(
                "",
                "end",
                values=(family["name"], capacity, used, max(capacity - used, 0), len(family.get("servants", []))),
            )
            self.family_row_ids[row_id] = family["id"]
    # نهاية دالة refresh_family_controls

    def on_activity_select(self, _event=None):
        # بداية دالة on_activity_select: تتعامل مع حدث من أحداث الواجهة.
        selected = self.activities_tree.selection()
        self.selected_activity_name = self.activity_row_ids.get(selected[0]) if selected else None
    # نهاية دالة on_activity_select

    def add_activity(self):
        # بداية دالة add_activity: تضيف بيانات جديدة بعد التحقق منها.
        name = self.activity_name_var.get().strip()
        if not name:
            messagebox.showinfo("معلومة", "اكتب اسم النشاط أولًا.")
            return
        activities = self.state_data.setdefault("activities", DEFAULT_ACTIVITIES.copy())
        if name in activities:
            messagebox.showerror("خطأ", "اسم النشاط موجود بالفعل.")
            return
        activities.append(name)
        self.state_data.setdefault("activity_minimums", {})[name] = 75
        self.state_data.setdefault("activity_prices", {})[name] = 0
        self.state_data.setdefault("activity_subscriptions", {})[name] = {}
        self.activity_name_var.set("")
        self.save_data()
        self.refresh()
    # نهاية دالة add_activity

    def delete_selected_activity(self):
        # بداية دالة delete_selected_activity: تحذف البيانات المحددة بعد التأكيد.
        if not self.selected_activity_name:
            messagebox.showinfo("معلومة", "اختر نشاطًا من الجدول أولًا.")
            return
        if not messagebox.askyesno("تأكيد", f"هل تريد حذف نشاط {self.selected_activity_name}؟"):
            return
        self.state_data["activities"] = [
            activity for activity in self.state_data.get("activities", []) if activity != self.selected_activity_name
        ]
        self.state_data.get("activity_participation", {}).pop(self.selected_activity_name, None)
        self.state_data.get("activity_minimums", {}).pop(self.selected_activity_name, None)
        self.state_data.get("activity_prices", {}).pop(self.selected_activity_name, None)
        self.state_data.get("activity_subscriptions", {}).pop(self.selected_activity_name, None)
        self.selected_activity_name = None
        self.save_data()
        self.refresh()
    # نهاية دالة delete_selected_activity

    def refresh_activity_controls(self):
        # بداية دالة refresh_activity_controls: تحدث البيانات والجداول الظاهرة.
        activities = self.state_data.setdefault("activities", DEFAULT_ACTIVITIES.copy())
        activity_minimums = self.state_data.setdefault("activity_minimums", {})
        activity_prices = self.state_data.setdefault("activity_prices", {})
        activity_subscriptions = self.state_data.setdefault("activity_subscriptions", {})
        for activity in activities:
            activity_minimums.setdefault(activity, self.state_data.get("eligibility_minimum", 75))
            activity_prices.setdefault(activity, 0)
            activity_subscriptions.setdefault(activity, {})

        if hasattr(self, "eligibility_activity_box"):
            self.eligibility_activity_box.configure(values=activities)
            if self.eligibility_activity_var.get() not in activities:
                self.eligibility_activity_var.set(activities[0] if activities else "")
            self.minimum_percentage_var.set(str(self.get_activity_minimum(self.eligibility_activity_var.get())))

        if hasattr(self, "subscription_activity_box"):
            self.subscription_activity_box.configure(values=activities)
            if self.subscription_activity_var.get() not in activities:
                self.subscription_activity_var.set(activities[0] if activities else "")
            self.activity_price_var.set(str(self.get_activity_price(self.subscription_activity_var.get())))
            self.refresh_activity_subscription_list()

        if not hasattr(self, "activities_tree"):
            return
        for item_id in self.activities_tree.get_children():
            self.activities_tree.delete(item_id)
        self.activity_row_ids = {}
        for activity in activities:
            row_id = self.activities_tree.insert("", "end", values=(activity,))
            self.activity_row_ids[row_id] = activity
    # نهاية دالة refresh_activity_controls

    def person_label(self, person):
        # بداية دالة person_label: تنفذ جزءًا من منطق البرنامج.
        return person.get("name", "")
    # نهاية دالة person_label

    def get_activity_participation_status(self, activity, person_id):
        # بداية دالة get_activity_participation_status: ترجع قيمة أو بيانات من حالة البرنامج.
        record = self.state_data.get("activity_participation", {}).get(activity, {}).get(person_id)
        if not record:
            return "لم يتم التحديد"
        if record.get("auto_result"):
            return record.get("auto_result")
        return "يمكنه الاشتراك" if record.get("can_join") else "لا يمكنه الاشتراك"
    # نهاية دالة get_activity_participation_status

    def get_activity_price(self, activity):
        # بداية دالة get_activity_price: ترجع سعر النشاط المحدد.
        try:
            return float(self.state_data.setdefault("activity_prices", {}).get(activity, 0))
        except (TypeError, ValueError):
            return 0
    # نهاية دالة get_activity_price

    def parse_activity_price(self):
        # بداية دالة parse_activity_price: تتحقق من سعر النشاط.
        try:
            price = float(self.activity_price_var.get().strip() or 0)
        except ValueError:
            messagebox.showerror("خطأ", "السعر لازم يكون رقم.")
            return None
        if price < 0:
            messagebox.showerror("خطأ", "السعر لا يمكن أن يكون أقل من صفر.")
            return None
        return price
    # نهاية دالة parse_activity_price

    def save_activity_price(self):
        # بداية دالة save_activity_price: تحفظ سعر النشاط المحدد.
        activity = self.subscription_activity_var.get().strip()
        if not activity:
            messagebox.showinfo("معلومة", "اختر النشاط أولًا.")
            return
        price = self.parse_activity_price()
        if price is None:
            return
        self.state_data.setdefault("activity_prices", {})[activity] = price
        self.save_data()
        self.refresh_activity_subscription_list()
    # نهاية دالة save_activity_price

    def on_subscription_activity_change(self):
        # بداية دالة on_subscription_activity_change: تحدث الاشتراكات عند تغيير النشاط.
        activity = self.subscription_activity_var.get()
        self.activity_price_var.set(str(self.get_activity_price(activity)))
        self.refresh_activity_subscription_list()
    # نهاية دالة on_subscription_activity_change

    def get_selected_activity_subscription_person_id(self):
        # بداية دالة get_selected_activity_subscription_person_id: ترجع المخدوم المحدد في قائمة الاشتراكات.
        selected = self.activity_subscription_tree.selection() if hasattr(self, "activity_subscription_tree") else []
        return self.activity_subscription_row_ids.get(selected[0]) if selected else None
    # نهاية دالة get_selected_activity_subscription_person_id

    def set_activity_subscription(self, is_subscribed):
        # بداية دالة set_activity_subscription: تحدد اشتراك المخدوم في النشاط.
        activity = self.subscription_activity_var.get().strip()
        person_id = self.get_selected_activity_subscription_person_id()
        if not activity:
            messagebox.showinfo("معلومة", "اختر النشاط أولًا.")
            return
        if not person_id:
            messagebox.showinfo("معلومة", "اختر مخدومًا من القائمة أولًا.")
            return
        price = self.parse_activity_price()
        if price is None:
            return
        self.state_data.setdefault("activity_prices", {})[activity] = price
        self.state_data.setdefault("activity_subscriptions", {}).setdefault(activity, {})[person_id] = is_subscribed
        self.save_data()
        self.refresh_activity_subscription_list()
    # نهاية دالة set_activity_subscription

    def refresh_activity_subscription_list(self):
        # بداية دالة refresh_activity_subscription_list: تحدث قائمة اشتراكات النشاط.
        if not hasattr(self, "activity_subscription_tree"):
            return
        activity = self.subscription_activity_var.get().strip()
        price = self.get_activity_price(activity)
        subscriptions = self.state_data.setdefault("activity_subscriptions", {}).setdefault(activity, {})
        query = self.activity_subscription_search_var.get().strip().lower()

        for item_id in self.activity_subscription_tree.get_children():
            self.activity_subscription_tree.delete(item_id)
        self.activity_subscription_row_ids = {}

        subscribed_count = 0
        for person_id, is_subscribed in subscriptions.items():
            if is_subscribed:
                subscribed_count += 1

        for person in self.state_data.get("people", []):
            name = person.get("name", "")
            if query and query not in name.lower():
                continue
            is_subscribed = bool(subscriptions.get(person["id"], False))
            status_text = "مشترك" if is_subscribed else "غير مشترك"
            row_price = price if is_subscribed else 0
            row_id = self.activity_subscription_tree.insert(
                "",
                "end",
                values=(name, status_text, f"{row_price:g}"),
            )
            self.activity_subscription_row_ids[row_id] = person["id"]

        total_price = subscribed_count * price
        self.activity_subscriber_count_var.set(f"العدد: {subscribed_count}")
        self.activity_subscriber_total_var.set(f"الإجمالي: {total_price:g}")
    # نهاية دالة refresh_activity_subscription_list

    def export_activity_participation_csv(self):
        # بداية دالة export_activity_participation_csv: تصدر البيانات إلى ملف CSV.
        activity = self.eligibility_activity_var.get().strip() if hasattr(self, "eligibility_activity_var") else ""
        if not activity:
            messagebox.showinfo("معلومة", "اختر النشاط أولًا.")
            return
        self.refresh_eligible_people()
        default_name = f"activity-{activity}-participation.csv"
        path = filedialog.asksaveasfilename(
            title="حفظ ملف CSV",
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not path:
            return

        with open(path, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(
                [
                    "النشاط",
                    "اسم المخدوم",
                    "السنة الدراسية",
                    "رقم هاتف المخدوم",
                    "الأسرة",
                    "النسبة",
                    "المطلوب",
                    "الحالة",
                ]
            )
            for person in self.state_data.get("people", []):
                record = self.state_data.get("activity_participation", {}).get(activity, {}).get(person["id"], {})
                writer.writerow(
                    [
                        activity,
                        person.get("name", ""),
                        person.get("group", ""),
                        person.get("phone", ""),
                        self.get_family_name(person.get("family_id")),
                        f"{record.get('percentage', 0):.1f}%",
                        f"{record.get('minimum', self.get_activity_minimum(activity)):.1f}%",
                        self.get_activity_participation_status(activity, person["id"]),
                    ]
                )
        messagebox.showinfo("تم", "تم تصدير ملف المؤهلين بنجاح.")
    # نهاية دالة export_activity_participation_csv

    def followup_person_label(self, person):
        # بداية دالة followup_person_label: تنفذ جزءًا من منطق البرنامج.
        phone = person.get("phone", "")
        parts = [person.get("name", "")]
        if phone:
            parts.append(phone)
        return " - ".join(parts)
    # نهاية دالة followup_person_label

    def get_followup_person_id(self):
        # بداية دالة get_followup_person_id: ترجع قيمة أو بيانات من حالة البرنامج.
        selected_text = self.followup_person_var.get().strip()
        person_id = self.followup_person_ids.get(selected_text)
        if person_id:
            return person_id

        matches = [
            item["id"]
            for item in self.followup_people_options
            if item["name"].strip().lower() == selected_text.lower()
        ]
        return matches[0] if len(matches) == 1 else None
    # نهاية دالة get_followup_person_id

    def filter_followup_people(self, _event=None, open_menu=True):
        # بداية دالة filter_followup_people: تنفذ جزءًا من منطق البرنامج.
        if not hasattr(self, "followup_person_box"):
            return

        if getattr(_event, "keysym", "") in {"Up", "Down", "Return", "Escape", "Tab"}:
            open_menu = False

        query = self.followup_person_var.get().strip().lower()
        labels = [
            item["label"]
            for item in self.followup_people_options
            if not query or query in item["name"].lower() or query in item["label"].lower()
        ]
        self.followup_person_box.configure(values=labels)
        if open_menu and labels:
            self.after(80, self.open_followup_people_menu)
        self.refresh_followup_table()
    # نهاية دالة filter_followup_people

    def open_followup_people_menu(self):
        # بداية دالة open_followup_people_menu: تفتح نافذة أو قائمة لعرض بيانات محددة.
        if not hasattr(self, "followup_person_box"):
            return
        if self.focus_get() != self.followup_person_box:
            return
        try:
            self.followup_person_box.event_generate("<Alt-Down>")
        except tk.TclError:
            pass
    # نهاية دالة open_followup_people_menu

    def refresh_followup_controls(self):
        # بداية دالة refresh_followup_controls: تحدث البيانات والجداول الظاهرة.
        if not hasattr(self, "followup_person_box"):
            return

        current_person_id = self.get_followup_person_id()
        self.followup_person_ids = {}
        self.followup_people_options = []
        for person in self.state_data.get("people", []):
            label = self.followup_person_label(person)
            self.followup_person_ids[label] = person["id"]
            self.followup_people_options.append(
                {
                    "id": person["id"],
                    "name": person.get("name", ""),
                    "label": label,
                }
            )

        if current_person_id:
            current_label = next(
                (label for label, person_id in self.followup_person_ids.items() if person_id == current_person_id),
                None,
            )
            if current_label:
                self.followup_person_var.set(current_label)
        else:
            self.followup_person_var.set("")
        self.filter_followup_people(open_menu=False)
        self.refresh_followup_table()
    # نهاية دالة refresh_followup_controls

    def on_followup_select(self, _event=None):
        # بداية دالة on_followup_select: تتعامل مع حدث من أحداث الواجهة.
        selected = self.followup_tree.selection()
        person_id = self.followup_row_person_ids.get(selected[0]) if selected else None
        self.selected_followup_id = self.followup_row_ids.get(selected[0]) if selected else None
        if person_id:
            label = next(
                (label for label, item_id in self.followup_person_ids.items() if item_id == person_id),
                "",
            )
            if label:
                self.followup_person_var.set(label)
    # نهاية دالة on_followup_select

    def add_followup_record(self):
        # بداية دالة add_followup_record: تضيف بيانات جديدة بعد التحقق منها.
        person_id = self.get_followup_person_id()
        if not person_id:
            messagebox.showinfo("معلومة", "اختر مخدومًا أولًا.")
            return

        followup_date = self.validate_date(self.followup_date_var.get(), "تاريخ الافتقاد")
        if not followup_date:
            return
        reminder_days = FOLLOWUP_REMINDER_OPTIONS.get(self.followup_reminder_var.get(), 7)
        next_due_date = (
            datetime.strptime(followup_date, "%Y-%m-%d").date() + timedelta(days=reminder_days)
        ).isoformat()

        details = self.followup_details_text.get("1.0", "end").strip()
        if not details:
            messagebox.showinfo("معلومة", "اكتب الملاحظات أولًا.")
            return

        self.state_data.setdefault("followups", []).append(
            {
                "id": str(uuid.uuid4()),
                "person_id": person_id,
                "type": self.followup_type_var.get(),
                "date": followup_date,
                "details": details,
                "next_due_date": next_due_date,
                "reminder_days": reminder_days,
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
        )
        self.followup_details_text.delete("1.0", "end")
        self.save_data()
        self.refresh_followup_table()
        messagebox.showinfo("تم", "تم حفظ بيانات الافتقاد بنجاح.")
    # نهاية دالة add_followup_record

    def delete_selected_followup(self):
        # بداية دالة delete_selected_followup: تحذف البيانات المحددة بعد التأكيد.
        if not self.selected_followup_id:
            messagebox.showinfo("معلومة", "اختر سجل افتقاد من الجدول أولًا.")
            return
        if not messagebox.askyesno("تأكيد", "هل تريد حذف سجل الافتقاد المحدد؟"):
            return
        self.state_data["followups"] = [
            item for item in self.state_data.get("followups", []) if item["id"] != self.selected_followup_id
        ]
        self.selected_followup_id = None
        self.save_data()
        self.refresh_followup_table()
    # نهاية دالة delete_selected_followup

    def refresh_followup_table(self):
        # بداية دالة refresh_followup_table: تحدث البيانات والجداول الظاهرة.
        if not hasattr(self, "followup_tree"):
            return

        for item_id in self.followup_tree.get_children():
            self.followup_tree.delete(item_id)
        self.followup_row_ids = {}
        self.followup_row_person_ids = {}

        latest_record_by_person = {}
        for record in sorted(self.state_data.get("followups", []), key=lambda item: item.get("date", ""), reverse=True):
            person_id = record.get("person_id")
            if person_id and person_id not in latest_record_by_person:
                latest_record_by_person[person_id] = record

        people_by_id = {person["id"]: person for person in self.state_data.get("people", [])}
        query = self.followup_search_var.get().strip().lower() if hasattr(self, "followup_search_var") else ""
        rows = []
        for person_id, record in latest_record_by_person.items():
            person = people_by_id.get(person_id)
            if person and (not query or query in person.get("name", "").lower()):
                rows.append((person.get("name", ""), person_id, record))
        rows.sort(key=lambda item: item[0])

        for name, person_id, record in rows:
            row_id = self.followup_tree.insert(
                "",
                "end",
                values=(name,),
            )
            self.followup_row_ids[row_id] = record["id"]
            self.followup_row_person_ids[row_id] = person_id
    # نهاية دالة refresh_followup_table

    def open_followup_history(self):
        # بداية دالة open_followup_history: تفتح نافذة أو قائمة لعرض بيانات محددة.
        selected = self.followup_tree.selection() if hasattr(self, "followup_tree") else []
        person_id = self.followup_row_person_ids.get(selected[0]) if selected else None
        if not person_id:
            person_id = self.get_followup_person_id()
        if not person_id:
            messagebox.showinfo("معلومة", "اختر مخدومًا أولًا.")
            return

        person = next((item for item in self.state_data.get("people", []) if item["id"] == person_id), None)
        if not person:
            return

        records = [
            item for item in self.state_data.get("followups", []) if item.get("person_id") == person_id
        ]
        records.sort(key=lambda item: item.get("date", ""), reverse=True)

        window = tk.Toplevel(self)
        window.title(f"سجل افتقاد {person.get('name', '')}")
        window.geometry("1120x560")
        window.minsize(980, 460)
        window.configure(bg="#f5f7fa")
        window.transient(self)

        container = ttk.Frame(window, padding=18)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)

        ttk.Label(container, text=f"سجل افتقاد {person.get('name', '')}", style="Section.TLabel").grid(
            row=0, column=0, sticky="e", pady=(0, 12)
        )

        columns = ("date", "type", "details", "next_due")
        tree = ttk.Treeview(container, columns=columns, show="headings")
        headings = {
            "date": "التاريخ",
            "type": "النوع",
            "details": "ملاحظات",
            "next_due": "التذكير القادم",
        }
        widths = {"date": 130, "type": 150, "details": 620, "next_due": 190}
        for column, heading in headings.items():
            tree.heading(column, text=heading)
            tree.column(column, width=widths[column], anchor="center" if column in {"date", "next_due"} else "e")
        tree.grid(row=1, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        tree.configure(yscrollcommand=scrollbar.set)

        for record in records:
            tree.insert(
                "",
                "end",
                values=(
                    record.get("date", ""),
                    record.get("type", ""),
                    record.get("details", ""),
                    record.get("next_due_date", ""),
                ),
            )

        if not records:
            tree.insert("", "end", values=("-", "-", "لا توجد سجلات افتقاد لهذا المخدوم", "-"))
    # نهاية دالة open_followup_history

    def parse_percentage_value(self, variable, label):
        # بداية دالة parse_percentage_value: تنفذ جزءًا من منطق البرنامج.
        try:
            value = float(variable.get().strip())
        except ValueError:
            messagebox.showerror("خطأ", f"{label} لازم يكون رقم من 0 إلى 100.")
            return None
        if value < 0 or value > 100:
            messagebox.showerror("خطأ", f"{label} لازم يكون رقم من 0 إلى 100.")
            return None
        return value
    # نهاية دالة parse_percentage_value

    def get_attendance_weights_from_form(self):
        # بداية دالة get_attendance_weights_from_form: ترجع قيمة أو بيانات من حالة البرنامج.
        present = self.parse_percentage_value(self.present_weight_var, "نسبة الحاضر")
        late = self.parse_percentage_value(self.late_weight_var, "نسبة المتأخر")
        excused = self.parse_percentage_value(self.excused_weight_var, "نسبة الإذن")
        absent = self.parse_percentage_value(self.absent_weight_var, "نسبة الغائب")
        if present is None or late is None or excused is None or absent is None:
            return None
        return {"present": present, "late": late, "excused": excused, "absent": absent}
    # نهاية دالة get_attendance_weights_from_form

    def calculate_attendance_result(self, person_id, weights):
        # بداية دالة calculate_attendance_result: تحسب نتيجة أو نسبة من السجلات.
        counts = {"present": 0, "late": 0, "excused": 0, "absent": 0}
        score = 0
        total_records = 0
        for day_records in self.state_data.get("records", {}).values():
            status = day_records.get(person_id, {}).get("status")
            if status not in counts:
                continue
            counts[status] += 1
            score += weights.get(status, 0)
            total_records += 1

        percentage = score
        return counts, percentage, total_records
    # نهاية دالة calculate_attendance_result

    def get_activity_minimum(self, activity):
        # بداية دالة get_activity_minimum: ترجع قيمة أو بيانات من حالة البرنامج.
        return self.state_data.setdefault("activity_minimums", {}).get(
            activity, self.state_data.get("eligibility_minimum", 75)
        )
    # نهاية دالة get_activity_minimum

    def on_eligibility_activity_change(self):
        # بداية دالة on_eligibility_activity_change: تتعامل مع حدث من أحداث الواجهة.
        activity = self.eligibility_activity_var.get()
        self.minimum_percentage_var.set(str(self.get_activity_minimum(activity)))
        self.refresh_eligible_people()
    # نهاية دالة on_eligibility_activity_change

    def refresh_eligible_people(self):
        # بداية دالة refresh_eligible_people: تحدث البيانات والجداول الظاهرة.
        if not hasattr(self, "eligible_tree"):
            return

        minimum = self.parse_percentage_value(self.minimum_percentage_var, "النسبة الأدنى")
        weights = self.get_attendance_weights_from_form()
        if minimum is None or weights is None:
            return

        selected_activity = self.eligibility_activity_var.get()
        self.state_data.setdefault("activity_minimums", {})[selected_activity] = minimum
        self.state_data["attendance_weights"] = weights
        self.save_data()

        for item_id in self.eligible_tree.get_children():
            self.eligible_tree.delete(item_id)

        activity_minimum = self.get_activity_minimum(selected_activity)
        participation_records = self.state_data.setdefault("activity_participation", {}).setdefault(selected_activity, {})
        for person in self.state_data.get("people", []):
            counts, percentage, total_records = self.calculate_attendance_result(person["id"], weights)
            result = "مؤهل" if total_records > 0 and percentage >= activity_minimum else "غير مؤهل"
            participation_records[person["id"]] = {
                "can_join": result == "مؤهل",
                "auto_result": result,
                "percentage": round(percentage, 1),
                "minimum": activity_minimum,
                "updated_at": datetime.now().isoformat(timespec="seconds"),
            }

            self.eligible_tree.insert(
                "",
                "end",
                values=(
                    person.get("name", ""),
                    selected_activity,
                    counts["present"],
                    counts["late"],
                    counts["excused"],
                    counts["absent"],
                    f"{percentage:.1f}%",
                    f"{activity_minimum:.1f}%",
                    result,
                ),
            )
        self.save_data()
    # نهاية دالة refresh_eligible_people

    def copy_photo_to_app(self, photo_path, show_errors=True):
        # بداية دالة copy_photo_to_app: تنسخ الملفات المطلوبة داخل مجلد البرنامج.
        if not photo_path:
            return ""

        source = Path(photo_path)
        if not source.exists():
            if show_errors:
                messagebox.showerror("خطأ", "الصورة غير موجودة في مكانها.")
            return ""

        try:
            PHOTOS_DIR.mkdir(exist_ok=True)
            if source.parent.resolve() == PHOTOS_DIR.resolve():
                return str(source)

            suffix = source.suffix.lower() or ".png"
            destination = PHOTOS_DIR / f"{uuid.uuid4()}{suffix}"
            shutil.copy2(source, destination)
            return str(destination)
        except OSError:
            if show_errors:
                messagebox.showerror("خطأ", "تعذر حفظ نسخة من الصورة داخل البرنامج.")
            return ""
    # نهاية دالة copy_photo_to_app

    def migrate_existing_photos(self):
        # بداية دالة migrate_existing_photos: تنفذ جزءًا من منطق البرنامج.
        changed = False
        for person in self.state_data.get("people", []):
            photo = person.get("photo", "")
            if not photo:
                continue

            path = Path(photo)
            if not path.exists():
                continue

            try:
                already_saved = path.parent.resolve() == PHOTOS_DIR.resolve()
            except OSError:
                already_saved = False

            if already_saved:
                continue

            copied = self.copy_photo_to_app(photo, show_errors=False)
            if copied:
                person["photo"] = copied
                changed = True

        if changed:
            self.save_data()
    # نهاية دالة migrate_existing_photos

    def choose_photo(self):
        # بداية دالة choose_photo: تسمح للمستخدم باختيار ملف أو بيان.
        path = filedialog.askopenfilename(
            title="اختيار صورة المخدوم",
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.gif *.bmp"),
                ("All files", "*.*"),
            ],
        )
        if path:
            copied = self.copy_photo_to_app(path)
            if copied:
                self.photo_var.set(copied)
                self.photo_status_var.set("تم اختيار الصورة")
    # نهاية دالة choose_photo

    def validate_phone(self, value, label):
        # بداية دالة validate_phone: تتحقق من صحة المدخلات قبل الحفظ.
        phone = value.strip()
        if not phone.isdigit() or len(phone) != 11:
            messagebox.showerror("خطأ في الرقم", f"{label} لازم يكون 11 رقم بالضبط.")
            return None
        return phone
    # نهاية دالة validate_phone

    def validate_date(self, value, label):
        # بداية دالة validate_date: تتحقق من صحة المدخلات قبل الحفظ.
        clean_value = value.strip()
        if not clean_value:
            messagebox.showerror("خطأ", f"{label} مطلوب.")
            return None
        try:
            datetime.strptime(clean_value, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("خطأ", f"{label} لازم يكون بصيغة صحيحة مثل 2026-06-24.")
            return None
        return clean_value
    # نهاية دالة validate_date

    def validate_letters_only(self, value, label):
        # بداية دالة validate_letters_only: تتحقق من صحة المدخلات قبل الحفظ.
        clean_value = " ".join(value.strip().split())
        if not clean_value:
            messagebox.showinfo("معلومة", f"اكتب {label} أولًا.")
            return None
        if not all(character.isalpha() or character.isspace() for character in clean_value):
            messagebox.showerror("خطأ", f"{label} لازم يكون حروف فقط بدون أرقام أو رموز.")
            return None
        return clean_value
    # نهاية دالة validate_letters_only

    def validate_optional_letters_only(self, value, label):
        # بداية دالة validate_optional_letters_only: تتحقق من صحة المدخلات قبل الحفظ.
        clean_value = " ".join(value.strip().split())
        if not clean_value:
            return ""
        if not all(character.isalpha() or character.isspace() for character in clean_value):
            messagebox.showerror("خطأ", f"{label} لازم تكون حروف فقط بدون أرقام أو رموز.")
            return None
        return clean_value
    # نهاية دالة validate_optional_letters_only

    def is_birthday_today(self, birth_date_text, current_date_text=None):
        # بداية دالة is_birthday_today: ترجع هل الشرط المطلوب متحقق أم لا.
        try:
            birth_date = datetime.strptime(birth_date_text.strip(), "%Y-%m-%d").date()
            current_date = datetime.strptime(
                (current_date_text or self.date_var.get()).strip(), "%Y-%m-%d"
            ).date()
        except (AttributeError, ValueError):
            return False
        return birth_date.month == current_date.month and birth_date.day == current_date.day
    # نهاية دالة is_birthday_today

    def birthday_label(self, person, current_date_text=None):
        # بداية دالة birthday_label: تنفذ جزءًا من منطق البرنامج.
        if self.is_birthday_today(person.get("birth_date", ""), current_date_text):
            return "عيد ميلاده اليوم"
        return ""
    # نهاية دالة birthday_label

    def birthday_this_month_label(self, person, today=None):
        # بداية دالة birthday_this_month_label: تنفذ جزءًا من منطق البرنامج.
        today = today or date.today()
        try:
            birth_date = datetime.strptime(person.get("birth_date", "").strip(), "%Y-%m-%d").date()
        except (AttributeError, ValueError):
            return ""
        if birth_date.month != today.month:
            return ""
        return f"{person.get('name', '')} - {birth_date.day:02d}/{birth_date.month:02d}"
    # نهاية دالة birthday_this_month_label

    def show_due_reminders(self):
        # بداية دالة show_due_reminders: تعرض معلومات للمستخدم.
        if self.reminders_shown:
            return
        self.reminders_shown = True

        today = date.today()

        birthdays = [
            label
            for person in self.state_data.get("people", [])
            for label in [self.birthday_this_month_label(person, today)]
            if label
        ]

        messages = []
        if birthdays:
            messages.append("أعياد ميلاد خلال هذا الشهر:\n" + "\n".join(birthdays[:12]))
        if messages:
            messagebox.showinfo("تذكيرات", "\n\n".join(messages))
    # نهاية دالة show_due_reminders

    def add_person(self):
        # بداية دالة add_person: تضيف بيانات جديدة بعد التحقق منها.
        name = self.validate_letters_only(self.name_var.get(), "اسم المخدوم")
        group = self.group_var.get().strip()
        address = self.address_var.get().strip()
        person_notes = self.validate_optional_letters_only(self.person_notes_var.get(), "الملاحظات")
        family_id = self.get_family_id_by_name(self.person_family_var.get().strip())

        if not name:
            return
        if person_notes is None:
            return
        if not family_id:
            messagebox.showinfo("معلومة", "أضف أسرة واخترها قبل تسجيل المخدوم.")
            return
        if self.family_remaining(family_id) <= 0:
            messagebox.showerror("الأسرة مكتملة", "هذه الأسرة وصلت للعدد المحدد من المخدومين.")
            return
        if group not in STAGE_OPTIONS:
            messagebox.showinfo("معلومة", "اختر السنة الدراسية: أولى ثانوي أو تانية ثانوي أو تالتة ثانوي.")
            return
        if not address:
            messagebox.showinfo("معلومة", "اكتب العنوان أولًا.")
            return

        birth_date = self.validate_date(self.birth_date_var.get(), "تاريخ الميلاد")
        phone = self.validate_phone(self.phone_var.get(), PHONE_FIELDS["phone"])
        mother_phone = self.validate_phone(self.mother_phone_var.get(), PHONE_FIELDS["mother_phone"])
        father_phone = self.validate_phone(self.father_phone_var.get(), PHONE_FIELDS["father_phone"])
        if not all([birth_date, phone, mother_phone, father_phone]):
            return

        self.state_data["people"].append(
            {
                "id": str(uuid.uuid4()),
                "name": name,
                "birth_date": birth_date,
                "family_id": family_id,
                "group": group,
                "phone": phone,
                "mother_phone": mother_phone,
                "father_phone": father_phone,
                "address": address,
                "person_notes": person_notes,
                "photo": self.photo_var.get().strip(),
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
        )
        self.clear_form()
        self.save_data()
        self.refresh()
        messagebox.showinfo("تم", "تم تسجيل المخدوم بنجاح.")
    # نهاية دالة add_person

    def clear_form(self):
        # بداية دالة clear_form: تفرغ أو تمسح البيانات المحددة.
        current_family = self.person_family_var.get()
        self.name_var.set("")
        self.group_var.set(STAGE_OPTIONS[0])
        self.birth_date_var.set("")
        self.phone_var.set("")
        self.mother_phone_var.set("")
        self.father_phone_var.set("")
        self.address_var.set("")
        self.person_notes_var.set("")
        self.photo_var.set("")
        self.photo_status_var.set("لم يتم اختيار صورة")
        self.person_family_var.set(current_family)
    # نهاية دالة clear_form

    def change_date(self):
        # بداية دالة change_date: تنفذ جزءًا من منطق البرنامج.
        value = self.validate_date(self.date_var.get(), "التاريخ")
        if not value:
            return
        self.save_data()
        self.show_random_verse(value)
        self.refresh()
    # نهاية دالة change_date

    def open_attendance_dates(self):
        # بداية دالة open_attendance_dates: تفتح نافذة أو قائمة لعرض بيانات محددة.
        window = tk.Toplevel(self)
        window.title("تواريخ الحضور")
        window.geometry("840x520")
        window.minsize(640, 420)
        window.configure(bg="#f5f7fa")
        window.transient(self)

        container = ttk.Frame(window, padding=18)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)

        ttk.Label(container, text="تواريخ الحضور المسجلة", style="Section.TLabel").grid(
            row=0, column=0, sticky="e", pady=(0, 12)
        )

        columns = ("date", "present", "absent", "late", "excused", "total")
        tree = ttk.Treeview(container, columns=columns, show="headings", selectmode="browse")
        headings = {
            "date": "التاريخ",
            "present": "حاضر",
            "absent": "غائب",
            "late": "متأخر",
            "excused": "إذن",
            "total": "الإجمالي",
        }
        widths = {"date": 220, "present": 90, "absent": 90, "late": 90, "excused": 90, "total": 90}
        for column, heading in headings.items():
            tree.heading(column, text=heading)
            tree.column(column, width=widths[column], anchor="center")
        tree.grid(row=1, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        tree.configure(yscrollcommand=scrollbar.set)

        def use_selected_date(_event=None):
            # بداية دالة use_selected_date: تنفذ جزءًا من منطق البرنامج.
            selected = tree.selection()
            if not selected:
                return
            selected_date = tree.item(selected[0], "values")[0]
            if selected_date == "-":
                return
            try:
                datetime.strptime(selected_date, "%Y-%m-%d")
            except ValueError:
                return
            self.date_var.set(selected_date)
            self.save_data()
            self.show_random_verse(selected_date)
            self.refresh()
            window.destroy()
        # نهاية دالة use_selected_date

        ttk.Button(container, text="فتح التاريخ المحدد", command=use_selected_date).grid(
            row=2, column=0, sticky="ew", pady=(12, 0)
        )
        tree.bind("<Double-1>", use_selected_date)
        tree.bind("<Return>", use_selected_date)

        rows = []
        for record_date, day_records in self.state_data.get("records", {}).items():
            if not isinstance(day_records, dict) or not day_records:
                continue
            counts = {"present": 0, "absent": 0, "late": 0, "excused": 0}
            total = 0
            for record in day_records.values():
                status = record.get("status", "unset") if isinstance(record, dict) else "unset"
                if status in counts:
                    counts[status] += 1
                    total += 1
            if total:
                rows.append((record_date, counts, total))

        rows.sort(key=lambda item: item[0], reverse=True)
        for record_date, counts, total in rows:
            tree.insert(
                "",
                "end",
                values=(
                    record_date,
                    counts["present"],
                    counts["absent"],
                    counts["late"],
                    counts["excused"],
                    total,
                ),
            )

        if not rows:
            tree.insert("", "end", values=("لا توجد تواريخ مسجلة", "-", "-", "-", "-", "-"))
    # نهاية دالة open_attendance_dates

    def refresh(self):
        # بداية دالة refresh: تحدث البيانات والجداول الظاهرة.
        current_date = self.date_var.get().strip() or date.today().isoformat()
        self.title_var.set(f"حضور يوم {current_date}")
        records = self.day_records()
        query = self.search_var.get().strip().lower() if hasattr(self, "search_var") else ""
        filter_status = FILTER_OPTIONS.get(self.filter_var.get(), "all") if hasattr(self, "filter_var") else "all"

        self.refresh_family_controls()
        self.refresh_activity_controls()
        self.refresh_followup_controls()

        for item_id in self.tree.get_children() if hasattr(self, "tree") else []:
            self.tree.delete(item_id)
        self.row_ids = {}

        counts = {"present": 0, "absent": 0, "late": 0, "excused": 0, "unset": 0}
        for person in self.state_data.get("people", []):
            status = records.get(person["id"], {}).get("status", "unset")
            counts[status] = counts.get(status, 0) + 1
            family_name = self.get_family_name(person.get("family_id"))
            searchable = " ".join(
                [
                    person.get("name", ""),
                    person.get("birth_date", ""),
                    family_name,
                    person.get("group", ""),
                    person.get("phone", ""),
                    person.get("mother_phone", ""),
                    person.get("father_phone", ""),
                    person.get("address", ""),
                    person.get("person_notes", ""),
                ]
            ).lower()
            if query and query not in searchable:
                continue
            if filter_status != "all" and status != filter_status:
                continue

            row_id = self.tree.insert(
                "",
                "end",
                values=(
                    person.get("name", ""),
                    person.get("birth_date", ""),
                    family_name,
                    person.get("group", "") or "-",
                    person.get("phone", ""),
                    person.get("mother_phone", ""),
                    person.get("father_phone", ""),
                    person.get("address", ""),
                    STATUS_LABELS.get(status, "غير مسجل"),
                    records.get(person["id"], {}).get("note", ""),
                ),
                tags=("birthday_today",) if self.is_birthday_today(person.get("birth_date", ""), current_date) else (),
            )
            self.row_ids[row_id] = person["id"]

        total = len(self.state_data.get("people", []))
        self.total_var.set(str(total))
        self.present_var.set(str(counts["present"]))
        self.absent_var.set(str(counts["absent"]))
        self.late_var.set(str(counts["late"]))
        self.excused_var.set(str(counts["excused"]))
        if hasattr(self, "eligible_tree"):
            self.refresh_eligible_people()
        if hasattr(self, "tree"):
            self.tree.xview_moveto(1.0)
    # نهاية دالة refresh

    def on_select(self, _event=None):
        # بداية دالة on_select: تتعامل مع حدث من أحداث الواجهة.
        selected = self.tree.selection()
        if not selected:
            self.selected_person_id = None
            self.note_var.set("")
            self.photo_label_var.set("الصورة: لا توجد صورة")
            return
        self.selected_person_id = self.row_ids.get(selected[0])
        person = self.get_selected_person()
        record = self.day_records().get(self.selected_person_id, {})
        self.note_var.set(record.get("note", ""))
        photo = person.get("photo", "") if person else ""
        self.photo_label_var.set("الصورة: تم حفظ صورة" if photo else "الصورة: لا توجد صورة")
    # نهاية دالة on_select

    def get_selected_person(self):
        # بداية دالة get_selected_person: ترجع قيمة أو بيانات من حالة البرنامج.
        return next((item for item in self.state_data["people"] if item["id"] == self.selected_person_id), None)
    # نهاية دالة get_selected_person

    def open_birthdays_by_month(self):
        # بداية دالة open_birthdays_by_month: تفتح نافذة أو قائمة لعرض بيانات محددة.
        window = tk.Toplevel(self)
        window.title("أعياد الميلاد")
        window.geometry("720x500")
        window.minsize(620, 420)
        window.configure(bg="#f5f7fa")
        window.transient(self)

        container = ttk.Frame(window, padding=18)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(2, weight=1)

        ttk.Label(container, text="أعياد الميلاد حسب الشهر", style="Section.TLabel").grid(
            row=0, column=0, sticky="e", pady=(0, 12)
        )

        month_names = [
            "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
            "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
        ]
        current_month = date.today().month
        month_var = tk.StringVar(value=month_names[current_month - 1])

        controls = ttk.Frame(container)
        controls.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        controls.columnconfigure(0, weight=1)
        ttk.Label(controls, text="الشهر").grid(row=0, column=1, sticky="e", padx=(8, 0))
        month_box = ttk.Combobox(
            controls,
            textvariable=month_var,
            values=month_names,
            state="readonly",
            justify="right",
        )
        month_box.grid(row=0, column=0, sticky="ew")

        columns = ("name", "birth_date", "family", "phone")
        tree = ttk.Treeview(container, columns=columns, show="headings")
        headings = {
            "name": "اسم المخدوم",
            "birth_date": "تاريخ الميلاد",
            "family": "الأسرة",
            "phone": "رقم هاتف المخدوم",
        }
        widths = {"name": 200, "birth_date": 130, "family": 160, "phone": 150}
        for column, heading in headings.items():
            tree.heading(column, text=heading)
            tree.column(column, width=widths[column], anchor="e")
        tree.grid(row=2, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        scrollbar.grid(row=2, column=1, sticky="ns")
        tree.configure(yscrollcommand=scrollbar.set)

        def refresh_month_birthdays(_event=None):
            # بداية دالة refresh_month_birthdays: تحدث البيانات والجداول الظاهرة.
            for item_id in tree.get_children():
                tree.delete(item_id)
            selected_month = month_names.index(month_var.get()) + 1
            rows = []
            for person in self.state_data.get("people", []):
                try:
                    birth_date = datetime.strptime(person.get("birth_date", ""), "%Y-%m-%d").date()
                except ValueError:
                    continue
                if birth_date.month == selected_month:
                    rows.append((birth_date.day, person))
            rows.sort(key=lambda item: (item[0], item[1].get("name", "")))
            for _day, person in rows:
                tree.insert(
                    "",
                    "end",
                    values=(
                        person.get("name", ""),
                        person.get("birth_date", ""),
                        self.get_family_name(person.get("family_id")),
                        person.get("phone", ""),
                    ),
                )
            if not rows:
                tree.insert("", "end", values=("لا يوجد أعياد ميلاد في هذا الشهر", "-", "-", "-"))
        # نهاية دالة refresh_month_birthdays

        month_box.bind("<<ComboboxSelected>>", refresh_month_birthdays)
        refresh_month_birthdays()
    # نهاية دالة open_birthdays_by_month

    def open_followups_by_date_range(self):
        # بداية دالة open_followups_by_date_range: تفتح نافذة أو قائمة لعرض بيانات محددة.
        window = tk.Toplevel(self)
        window.title("الافتقاد حسب التاريخ")
        window.geometry("820x520")
        window.minsize(700, 420)
        window.configure(bg="#f5f7fa")
        window.transient(self)

        container = ttk.Frame(window, padding=18)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(2, weight=1)

        ttk.Label(container, text="الافتقاد القادم حسب التاريخ", style="Section.TLabel").grid(
            row=0, column=0, sticky="e", pady=(0, 12)
        )

        controls = ttk.Frame(container)
        controls.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        controls.columnconfigure(0, weight=1)
        controls.columnconfigure(2, weight=1)

        today = date.today()
        from_var = tk.StringVar(value=today.isoformat())
        to_var = tk.StringVar(value=(today + timedelta(days=30)).isoformat())

        ttk.Button(controls, text="عرض الافتقاد", command=lambda: refresh_followup_range()).grid(
            row=0, column=0, sticky="ew", padx=(0, 10)
        )
        ttk.Label(controls, text="إلى").grid(row=0, column=1, sticky="e", padx=(8, 4))
        ttk.Entry(controls, textvariable=to_var, justify="center", width=14).grid(row=0, column=2, sticky="ew")
        ttk.Label(controls, text="من").grid(row=0, column=3, sticky="e", padx=(8, 4))
        ttk.Entry(controls, textvariable=from_var, justify="center", width=14).grid(row=0, column=4, sticky="ew")

        columns = ("name", "last_date", "days", "next_due")
        tree = ttk.Treeview(container, columns=columns, show="headings")
        headings = {
            "name": "اسم المخدوم",
            "last_date": "آخر افتقاد",
            "days": "المدة",
            "next_due": "الافتقاد القادم",
        }
        widths = {"name": 260, "last_date": 160, "days": 120, "next_due": 190}
        for column, heading in headings.items():
            tree.heading(column, text=heading)
            tree.column(column, width=widths[column], anchor="center" if column in {"last_date", "next_due"} else "e")
        tree.grid(row=2, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        scrollbar.grid(row=2, column=1, sticky="ns")
        tree.configure(yscrollcommand=scrollbar.set)

        def get_record_next_due(record):
            # بداية دالة get_record_next_due: ترجع قيمة أو بيانات من حالة البرنامج.
            due_text = record.get("next_due_date", "")
            if due_text:
                try:
                    return datetime.strptime(due_text, "%Y-%m-%d").date()
                except ValueError:
                    pass
            try:
                followup_date = datetime.strptime(record.get("date", ""), "%Y-%m-%d").date()
            except ValueError:
                return None
            return followup_date + timedelta(days=int(record.get("reminder_days", 7)))
        # نهاية دالة get_record_next_due

        def refresh_followup_range():
            # بداية دالة refresh_followup_range: تحدث البيانات والجداول الظاهرة.
            start_text = self.validate_date(from_var.get(), "تاريخ البداية")
            end_text = self.validate_date(to_var.get(), "تاريخ النهاية")
            if not start_text or not end_text:
                return

            start_date = datetime.strptime(start_text, "%Y-%m-%d").date()
            end_date = datetime.strptime(end_text, "%Y-%m-%d").date()
            if start_date > end_date:
                messagebox.showinfo("معلومة", "تاريخ البداية يجب أن يكون قبل تاريخ النهاية.")
                return

            for item_id in tree.get_children():
                tree.delete(item_id)

            latest_by_person = {}
            for record in sorted(self.state_data.get("followups", []), key=lambda item: item.get("date", ""), reverse=True):
                person_id = record.get("person_id")
                if person_id and person_id not in latest_by_person:
                    latest_by_person[person_id] = record

            people_by_id = {person["id"]: person for person in self.state_data.get("people", [])}
            rows = []
            for person_id, record in latest_by_person.items():
                due_date = get_record_next_due(record)
                if not due_date or not (start_date <= due_date <= end_date):
                    continue
                person = people_by_id.get(person_id)
                if person:
                    rows.append((due_date, person.get("name", ""), record))

            rows.sort(key=lambda item: (item[0], item[1]))
            for due_date, name, record in rows:
                days = int(record.get("reminder_days", 7))
                tree.insert(
                    "",
                    "end",
                    values=(name, record.get("date", ""), f"بعد {days} يوم", due_date.isoformat()),
                )

            if not rows:
                tree.insert("", "end", values=("لا توجد افتقادات في هذه الفترة", "-", "-", "-"))
        # نهاية دالة refresh_followup_range

        refresh_followup_range()
    # نهاية دالة open_followups_by_date_range

    def open_selected_details(self):
        # بداية دالة open_selected_details: تفتح نافذة أو قائمة لعرض بيانات محددة.
        if not self.selected_person_id:
            messagebox.showinfo("معلومة", "اختر مخدومًا من الجدول أولًا.")
            return
        person = self.get_selected_person()
        if not person:
            return

        records = self.day_records()
        record = records.get(self.selected_person_id, {})

        window = tk.Toplevel(self)
        window.title(f"بيانات {person.get('name', '')}")
        window.geometry("820x600")
        window.minsize(720, 520)
        window.configure(bg="#f5f7fa")
        window.transient(self)
        window.grab_set()

        container = ttk.Frame(window, padding=18)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=0)
        container.rowconfigure(1, weight=1)

        ttk.Label(container, text=person.get("name", ""), font=("Segoe UI", 19, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="e", pady=(0, 16)
        )

        info_frame = ttk.Frame(container, padding=14)
        info_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 14))
        info_frame.columnconfigure(0, weight=1)

        details = [
            ("تاريخ الميلاد", person.get("birth_date", "") or "-"),
            ("عيد الميلاد", self.birthday_label(person) or "-"),
            ("الأسرة", self.get_family_name(person.get("family_id"))),
            ("السنة الدراسية", person.get("group", "") or "-"),
            ("رقم هاتف المخدوم", person.get("phone", "") or "-"),
            ("رقم هاتف الأم", person.get("mother_phone", "") or "-"),
            ("رقم هاتف الأب", person.get("father_phone", "") or "-"),
            ("العنوان", person.get("address", "") or "-"),
            ("ملاحظات", person.get("person_notes", "") or "-"),
            ("حالة اليوم", STATUS_LABELS.get(record.get("status", "unset"), "غير مسجل")),
            ("ملاحظة اليوم", record.get("note", "") or "-"),
        ]

        for row, (label, value) in enumerate(details):
            ttk.Label(info_frame, text=label, font=("Segoe UI", 10, "bold")).grid(row=row, column=1, sticky="e", pady=5)
            ttk.Label(info_frame, text=value, wraplength=390, justify="right").grid(
                row=row, column=0, sticky="e", padx=(0, 16), pady=5
            )

        photo_frame = ttk.Frame(container, padding=14)
        photo_frame.grid(row=1, column=1, sticky="ns")
        ttk.Label(photo_frame, text="صورة المخدوم", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, pady=(0, 12))

        photo_label = ttk.Label(photo_frame, text="لا توجد صورة")
        photo_label.grid(row=1, column=0)
        self.show_person_photo(photo_label, person.get("photo", ""))

        ttk.Button(container, text="إغلاق", command=window.destroy).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(16, 0)
        )
    # نهاية دالة open_selected_details

    def open_edit_selected(self):
        # بداية دالة open_edit_selected: تفتح نافذة أو قائمة لعرض بيانات محددة.
        if not self.selected_person_id:
            messagebox.showinfo("معلومة", "اختر مخدومًا من الجدول أولًا.")
            return
        person = self.get_selected_person()
        if not person:
            return

        window = tk.Toplevel(self)
        window.title(f"تعديل بيانات {person.get('name', '')}")
        window.geometry("760x560")
        window.minsize(680, 500)
        window.configure(bg="#f5f7fa")
        window.transient(self)
        window.grab_set()

        container = ttk.Frame(window, padding=18)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)

        ttk.Label(container, text="تعديل بيانات المخدوم", style="Section.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="e", pady=(0, 14)
        )

        name_var = tk.StringVar(value=person.get("name", ""))
        birth_date_var = tk.StringVar(value=person.get("birth_date", ""))
        family_var = tk.StringVar(value=self.get_family_name(person.get("family_id")))
        group_var = tk.StringVar(value=person.get("group", "") if person.get("group", "") in STAGE_OPTIONS else STAGE_OPTIONS[0])
        phone_var = tk.StringVar(value=person.get("phone", ""))
        mother_phone_var = tk.StringVar(value=person.get("mother_phone", ""))
        father_phone_var = tk.StringVar(value=person.get("father_phone", ""))
        address_var = tk.StringVar(value=person.get("address", ""))
        person_notes_var = tk.StringVar(value=person.get("person_notes", ""))
        photo_var = tk.StringVar(value=person.get("photo", ""))
        photo_status_var = tk.StringVar(value="تم حفظ صورة" if person.get("photo", "") else "لم يتم اختيار صورة")

        def add_edit_field(row, column, label, variable):
            # بداية دالة add_edit_field: تضيف بيانات جديدة بعد التحقق منها.
            frame = ttk.Frame(container)
            frame.grid(row=row, column=column, sticky="ew", padx=8, pady=(0, 12))
            frame.columnconfigure(0, weight=1)
            ttk.Label(frame, text=label).grid(row=0, column=0, sticky="e")
            ttk.Entry(frame, textvariable=variable, justify="right").grid(row=1, column=0, sticky="ew", pady=(4, 0))
        # نهاية دالة add_edit_field

        add_edit_field(1, 1, "اسم المخدوم", name_var)
        add_edit_field(1, 0, "تاريخ الميلاد", birth_date_var)

        family_field = ttk.Frame(container)
        family_field.grid(row=2, column=1, sticky="ew", padx=8, pady=(0, 12))
        family_field.columnconfigure(0, weight=1)
        ttk.Label(family_field, text="الأسرة").grid(row=0, column=0, sticky="e")
        family_names = [family["name"] for family in self.state_data.get("families", [])]
        ttk.Combobox(
            family_field,
            textvariable=family_var,
            values=family_names,
            state="readonly",
            justify="right",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

        stage_field = ttk.Frame(container)
        stage_field.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 12))
        stage_field.columnconfigure(0, weight=1)
        ttk.Label(stage_field, text="السنة الدراسية").grid(row=0, column=0, sticky="e")
        ttk.Combobox(
            stage_field,
            textvariable=group_var,
            values=STAGE_OPTIONS,
            state="readonly",
            justify="right",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

        add_edit_field(3, 1, "رقم هاتف المخدوم", phone_var)
        add_edit_field(4, 1, "رقم هاتف الأم", mother_phone_var)
        add_edit_field(4, 0, "رقم هاتف الأب", father_phone_var)
        add_edit_field(5, 1, "ملاحظات", person_notes_var)
        add_edit_field(5, 0, "العنوان", address_var)

        photo_row = ttk.Frame(container)
        photo_row.grid(row=6, column=0, columnspan=2, sticky="ew", padx=8, pady=(4, 12))
        photo_row.columnconfigure(0, weight=1)
        ttk.Label(photo_row, text="الصورة").grid(row=0, column=1, sticky="e", padx=(8, 0))
        ttk.Label(photo_row, textvariable=photo_status_var).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )

        def choose_edit_photo():
            # بداية دالة choose_edit_photo: تسمح للمستخدم باختيار ملف أو بيان.
            path = filedialog.askopenfilename(
                title="اختيار صورة المخدوم",
                filetypes=[
                    ("Image files", "*.png *.jpg *.jpeg *.gif *.bmp"),
                    ("All files", "*.*"),
                ],
            )
            if path:
                copied = self.copy_photo_to_app(path)
                if copied:
                    photo_var.set(copied)
                    photo_status_var.set("تم اختيار الصورة")
        # نهاية دالة choose_edit_photo

        ttk.Button(photo_row, text="اختيار", command=choose_edit_photo).grid(row=0, column=2)

        buttons = ttk.Frame(container)
        buttons.grid(row=7, column=0, columnspan=2, sticky="ew", padx=8, pady=(8, 0))
        buttons.columnconfigure(0, weight=1)
        buttons.columnconfigure(1, weight=1)

        def save_changes():
            # بداية دالة save_changes: تحفظ التغييرات في حالة البرنامج أو ملف البيانات.
            name = self.validate_letters_only(name_var.get(), "اسم المخدوم")
            address = address_var.get().strip()
            person_notes = self.validate_optional_letters_only(person_notes_var.get(), "الملاحظات")
            family_id = self.get_family_id_by_name(family_var.get().strip())

            if not name:
                return
            if person_notes is None:
                return
            if not family_id:
                messagebox.showinfo("معلومة", "اختر أسرة للمخدوم.")
                return
            if not address:
                messagebox.showinfo("معلومة", "اكتب العنوان أولًا.")
                return
            if group_var.get().strip() not in STAGE_OPTIONS:
                messagebox.showinfo("معلومة", "اختر السنة الدراسية: أولى ثانوي أو تانية ثانوي أو تالتة ثانوي.")
                return

            family = self.get_family(family_id)
            used_without_current = sum(
                1
                for item in self.state_data.get("people", [])
                if item["id"] != person["id"] and item.get("family_id") == family_id
            )
            if family and used_without_current >= int(family.get("capacity", 0)):
                messagebox.showerror("الأسرة مكتملة", "هذه الأسرة وصلت للعدد المحدد من المخدومين.")
                return

            birth_date = self.validate_date(birth_date_var.get(), "تاريخ الميلاد")
            phone = self.validate_phone(phone_var.get(), PHONE_FIELDS["phone"])
            mother_phone = self.validate_phone(mother_phone_var.get(), PHONE_FIELDS["mother_phone"])
            father_phone = self.validate_phone(father_phone_var.get(), PHONE_FIELDS["father_phone"])
            if not all([birth_date, phone, mother_phone, father_phone]):
                return

            person.update(
                {
                    "name": name,
                    "birth_date": birth_date,
                    "family_id": family_id,
                    "group": group_var.get().strip(),
                    "phone": phone,
                    "mother_phone": mother_phone,
                    "father_phone": father_phone,
                    "address": address,
                    "person_notes": person_notes,
                    "photo": photo_var.get().strip(),
                    "updated_at": datetime.now().isoformat(timespec="seconds"),
                }
            )
            self.save_data()
            self.refresh()
            window.destroy()
        # نهاية دالة save_changes

        ttk.Button(buttons, text="حفظ التعديل", style="Primary.TButton", command=save_changes).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ttk.Button(buttons, text="إلغاء", command=window.destroy).grid(row=0, column=1, sticky="ew", padx=(6, 0))
    # نهاية دالة open_edit_selected

    def show_person_photo(self, label, photo_path):
        # بداية دالة show_person_photo: تعرض معلومات للمستخدم.
        if not photo_path:
            label.configure(text="لا توجد صورة محفوظة")
            return
        path = Path(photo_path)
        if not path.exists():
            label.configure(text="الصورة غير موجودة في مكانها")
            return
        try:
            if PIL_AVAILABLE:
                image = Image.open(path)
                image.thumbnail((260, 320))
                photo = ImageTk.PhotoImage(image)
            else:
                photo = tk.PhotoImage(file=str(path))
                if photo.width() > 260 or photo.height() > 320:
                    shrink = max(photo.width() // 260, photo.height() // 320, 1)
                    photo = photo.subsample(shrink, shrink)

            self.detail_photos.append(photo)
            label.configure(image=photo, text="")
        except OSError:
            if PIL_AVAILABLE:
                label.configure(text="تعذر فتح الصورة")
            else:
                label.configure(text="لتشغيل صور JPG ثبت مكتبة Pillow أو استخدم PNG/GIF")
        except tk.TclError:
            label.configure(text="لتشغيل صور JPG ثبت مكتبة Pillow أو استخدم PNG/GIF")
    # نهاية دالة show_person_photo

    def set_selected_status(self, status):
        # بداية دالة set_selected_status: تنفذ جزءًا من منطق البرنامج.
        if not self.selected_person_id:
            messagebox.showinfo("معلومة", "اختر اسمًا من الجدول أولًا.")
            return
        records = self.day_records()
        records[self.selected_person_id] = {
            **records.get(self.selected_person_id, {}),
            "status": status,
            "updated_at": datetime.now().isoformat(timespec="seconds"),
        }
        self.save_data()
        self.refresh()
    # نهاية دالة set_selected_status

    def save_note(self):
        # بداية دالة save_note: تحفظ التغييرات في حالة البرنامج أو ملف البيانات.
        if not self.selected_person_id:
            messagebox.showinfo("معلومة", "اختر اسمًا من الجدول أولًا.")
            return
        records = self.day_records()
        records[self.selected_person_id] = {
            **records.get(self.selected_person_id, {}),
            "note": self.note_var.get().strip(),
            "updated_at": datetime.now().isoformat(timespec="seconds"),
        }
        self.save_data()
        self.refresh()
    # نهاية دالة save_note

    def mark_all_present(self):
        # بداية دالة mark_all_present: تنفذ جزءًا من منطق البرنامج.
        records = self.day_records()
        for person in self.state_data.get("people", []):
            records[person["id"]] = {
                **records.get(person["id"], {}),
                "status": "present",
                "updated_at": datetime.now().isoformat(timespec="seconds"),
            }
        self.save_data()
        self.refresh()
    # نهاية دالة mark_all_present

    def clear_today(self):
        # بداية دالة clear_today: تفرغ أو تمسح البيانات المحددة.
        current_date = self.date_var.get().strip()
        if not messagebox.askyesno("تأكيد", "هل تريد مسح تسجيلات هذا اليوم فقط؟"):
            return
        self.state_data.get("records", {}).pop(current_date, None)
        self.save_data()
        self.refresh()
    # نهاية دالة clear_today

    def delete_selected(self):
        # بداية دالة delete_selected: تحذف البيانات المحددة بعد التأكيد.
        if not self.selected_person_id:
            messagebox.showinfo("معلومة", "اختر اسمًا من الجدول أولًا.")
            return
        person = self.get_selected_person()
        if not person:
            return
        if not messagebox.askyesno("تأكيد", f"هل تريد حذف {person['name']} من القائمة؟"):
            return

        self.state_data["people"] = [item for item in self.state_data["people"] if item["id"] != self.selected_person_id]
        self.state_data["followups"] = [
            item for item in self.state_data.get("followups", []) if item.get("person_id") != self.selected_person_id
        ]
        for activity_people in self.state_data.get("activity_participation", {}).values():
            activity_people.pop(self.selected_person_id, None)
        for day in self.state_data.get("records", {}).values():
            day.pop(self.selected_person_id, None)
        self.selected_person_id = None
        self.note_var.set("")
        self.photo_label_var.set("الصورة: لا توجد صورة")
        self.save_data()
        self.refresh()
    # نهاية دالة delete_selected


if __name__ == "__main__":
    app = AttendanceApp()
    app.mainloop()
