"""
app.py — Tkinter GUI for the Office Employee Management System.

Layout
------
  Header      – title bar
  Body
    ├─ Left   – employee form (fields, CRUD buttons, statistics cards)
    └─ Right  – toolbar (search) + sortable Treeview table
  Status bar  – feedback messages

Usage
-----
    python app.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from database import Database

# ------------------------------------------------------------------ #
#  Constants                                                           #
# ------------------------------------------------------------------ #

DEPARTMENTS = [
    "Engineering", "Marketing", "Sales", "Human Resources",
    "Finance", "Operations", "IT", "Legal", "Design", "Administration",
]

# Colour palette
C = {
    "bg":           "#F1F5F9",
    "card":         "#FFFFFF",
    "border":       "#E2E8F0",
    "hdr":          "#1E40AF",
    "hdr_sub":      "#BFDBFE",
    "primary":      "#2563EB",
    "primary_dk":   "#1D4ED8",
    "success":      "#16A34A",
    "success_dk":   "#15803D",
    "danger":       "#DC2626",
    "danger_dk":    "#B91C1C",
    "warning":      "#D97706",
    "warning_dk":   "#B45309",
    "muted":        "#64748B",
    "muted_dk":     "#475569",
    "text":         "#1E293B",
    "stat_bg":      "#EFF6FF",
    "statusbar":    "#0F172A",
    "statusbar_fg": "#94A3B8",
    "row_even":     "#FFFFFF",
    "row_odd":      "#F8FAFC",
    "row_sel":      "#DBEAFE",
}


# ------------------------------------------------------------------ #
#  Application                                                         #
# ------------------------------------------------------------------ #

class EmployeeApp(tk.Tk):
    """Root window and controller for the Employee Management System."""

    def __init__(self):
        super().__init__()
        self.title("Office Employee Management System")
        self.geometry("1300x760")
        self.minsize(960, 620)
        self.configure(bg=C["bg"])

        self.db = Database()
        self.db.seed_sample_data()   # populate on first launch

        self._sel_id   = None        # currently selected employee id
        self._sort_asc = {}          # col → ascending flag for sort toggle

        self._apply_styles()
        self._build_ui()
        self._refresh_table()

    # ================================================================== #
    #  ttk Styles                                                          #
    # ================================================================== #

    def _apply_styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")

        # Treeview
        s.configure("Treeview",
                    background=C["card"], foreground=C["text"],
                    rowheight=28, fieldbackground=C["card"],
                    font=("Segoe UI", 9))
        s.configure("Treeview.Heading",
                    background=C["hdr"], foreground="#FFFFFF",
                    font=("Segoe UI", 9, "bold"),
                    relief="flat", padding=(4, 6))
        s.map("Treeview",
              background=[("selected", C["row_sel"])],
              foreground=[("selected", C["text"])])
        s.map("Treeview.Heading",
              background=[("active", C["primary_dk"])])

        # Named button styles
        _buttons = [
            ("Ok",  C["success"],  C["success_dk"]),   # Add
            ("Wn",  C["warning"],  C["warning_dk"]),   # Update
            ("Rm",  C["danger"],   C["danger_dk"]),    # Delete
            ("Gr",  C["muted"],    C["muted_dk"]),     # Neutral
            ("Pr",  C["primary"],  C["primary_dk"]),   # Primary
        ]
        for name, bg, active in _buttons:
            s.configure(f"{name}.TButton",
                        background=bg, foreground="#FFFFFF",
                        font=("Segoe UI", 9, "bold"),
                        padding=(10, 5), relief="flat", borderwidth=0)
            s.map(f"{name}.TButton",
                  background=[("active", active), ("pressed", active)])

        s.configure("TEntry",    padding=(4, 4), font=("Segoe UI", 9))
        s.configure("TCombobox", padding=(4, 4), font=("Segoe UI", 9))
        s.configure("TScrollbar",
                    background=C["border"],
                    troughcolor=C["bg"],
                    arrowcolor=C["muted"])

    # ================================================================== #
    #  UI Construction                                                     #
    # ================================================================== #

    def _build_ui(self):
        self._build_header()

        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=12, pady=(8, 0))
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        self._build_form(body)
        self._build_table(body)
        self._build_statusbar()

    # ── Header ──────────────────────────────────────────────────────── #

    def _build_header(self):
        hdr = tk.Frame(self, bg=C["hdr"], pady=12)
        hdr.pack(fill="x")
        tk.Label(hdr,
                 text="Office Employee Management System",
                 bg=C["hdr"], fg="#FFFFFF",
                 font=("Segoe UI", 16, "bold")).pack()
        tk.Label(hdr,
                 text="Create  \u00b7  Read  \u00b7  Update  \u00b7  Delete",
                 bg=C["hdr"], fg=C["hdr_sub"],
                 font=("Segoe UI", 9)).pack()

    # ── Left form panel ─────────────────────────────────────────────── #

    def _build_form(self, parent):
        panel = tk.Frame(parent, bg=C["card"], bd=1, relief="solid")
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=6)
        panel.columnconfigure(0, weight=1)

        # Section heading
        tk.Label(panel, text="Employee Details",
                 bg=C["card"], fg=C["text"],
                 font=("Segoe UI", 11, "bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(12, 4))
        tk.Frame(panel, bg=C["border"], height=1).grid(
            row=1, column=0, sticky="ew")

        # Field definitions: (label, dict key, widget type)
        FIELDS = [
            ("First Name *",  "first_name", "entry"),
            ("Last Name *",   "last_name",  "entry"),
            ("Department *",  "department", "combo"),
            ("Position *",    "position",   "entry"),
            ("Email *",       "email",      "entry"),
            ("Phone",         "phone",      "entry"),
            ("Salary ($)",    "salary",     "entry"),
            ("Hire Date",     "hire_date",  "entry"),
        ]
        self._widgets = {}

        for idx, (label, key, kind) in enumerate(FIELDS):
            row_label  = 2 + idx * 2
            row_widget = row_label + 1
            tk.Label(panel, text=label,
                     bg=C["card"], fg=C["muted"],
                     font=("Segoe UI", 9), anchor="w").grid(
                row=row_label, column=0, sticky="ew", padx=14, pady=(8, 0))

            if kind == "combo":
                w = ttk.Combobox(panel, values=DEPARTMENTS,
                                 state="readonly", width=26,
                                 font=("Segoe UI", 9))
                w.set("Select Department")
            else:
                w = ttk.Entry(panel, width=28, font=("Segoe UI", 9))
                if key == "hire_date":
                    w.insert(0, datetime.today().strftime("%Y-%m-%d"))

            w.grid(row=row_widget, column=0, sticky="ew", padx=14, pady=(2, 0))
            self._widgets[key] = w

        # Action buttons
        btn_row = 2 + len(FIELDS) * 2
        btn = tk.Frame(panel, bg=C["card"])
        btn.grid(row=btn_row, column=0, sticky="ew", padx=14, pady=(16, 6))
        btn.columnconfigure((0, 1), weight=1)

        ttk.Button(btn, text="Add Employee",
                   style="Ok.TButton",
                   command=self._cmd_add).grid(
            row=0, column=0, sticky="ew", padx=(0, 3), pady=2)
        ttk.Button(btn, text="Update",
                   style="Wn.TButton",
                   command=self._cmd_update).grid(
            row=0, column=1, sticky="ew", padx=(3, 0), pady=2)
        ttk.Button(btn, text="Delete",
                   style="Rm.TButton",
                   command=self._cmd_delete).grid(
            row=1, column=0, sticky="ew", padx=(0, 3), pady=2)
        ttk.Button(btn, text="Clear Form",
                   style="Gr.TButton",
                   command=self._clear_form).grid(
            row=1, column=1, sticky="ew", padx=(3, 0), pady=2)

        # Separator + stats cards
        tk.Frame(panel, bg=C["border"], height=1).grid(
            row=btn_row + 1, column=0, sticky="ew", pady=(10, 0))

        stats = tk.Frame(panel, bg=C["card"])
        stats.grid(row=btn_row + 2, column=0,
                   sticky="ew", padx=14, pady=(10, 14))
        stats.columnconfigure((0, 1, 2), weight=1)

        self._svars = {k: tk.StringVar(value="\u2014")
                       for k in ("total", "depts", "avg")}
        for col, (lbl, key) in enumerate([
            ("Total Employees", "total"),
            ("Departments",     "depts"),
            ("Avg. Salary",     "avg"),
        ]):
            box = tk.Frame(stats, bg=C["stat_bg"], pady=6)
            box.grid(row=0, column=col, sticky="ew", padx=3)
            tk.Label(box, textvariable=self._svars[key],
                     bg=C["stat_bg"], fg=C["primary"],
                     font=("Segoe UI", 13, "bold")).pack()
            tk.Label(box, text=lbl,
                     bg=C["stat_bg"], fg=C["muted"],
                     font=("Segoe UI", 8)).pack()

    # ── Right table panel ────────────────────────────────────────────── #

    def _build_table(self, parent):
        panel = tk.Frame(parent, bg=C["bg"])
        panel.grid(row=0, column=1, sticky="nsew", pady=6)
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(1, weight=1)

        # Search toolbar
        toolbar = tk.Frame(panel, bg=C["bg"])
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        tk.Label(toolbar, text="Search:",
                 bg=C["bg"], fg=C["text"],
                 font=("Segoe UI", 9)).pack(side="left")

        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._on_search())
        ttk.Entry(toolbar, textvariable=self._search_var,
                  width=32, font=("Segoe UI", 9)).pack(
            side="left", padx=(6, 4))
        ttk.Button(toolbar, text="Clear",
                   style="Gr.TButton",
                   command=lambda: self._search_var.set("")).pack(side="left")

        tk.Label(toolbar,
                 text="Double-click or select a row to load it into the form",
                 bg=C["bg"], fg=C["muted"],
                 font=("Segoe UI", 8, "italic")).pack(side="right")

        # Treeview + scrollbars
        tf = tk.Frame(panel, bg=C["bg"])
        tf.grid(row=1, column=0, sticky="nsew")
        tf.columnconfigure(0, weight=1)
        tf.rowconfigure(0, weight=1)

        COLS   = ("ID", "First Name", "Last Name", "Department",
                  "Position", "Email", "Phone", "Salary", "Hire Date")
        WIDTHS = (45,   100,          105,          115,
                  130,        175,     100,     90,       100)

        self._tree = ttk.Treeview(tf, columns=COLS,
                                   show="headings", selectmode="browse")
        for col, w in zip(COLS, WIDTHS):
            self._tree.heading(col, text=col,
                               command=lambda c=col: self._sort_col(c))
            self._tree.column(col, width=w, minwidth=40,
                              anchor="center" if col == "ID" else "w")

        vsb = ttk.Scrollbar(tf, orient="vertical",
                            command=self._tree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal",
                            command=self._tree.xview)
        self._tree.configure(yscrollcommand=vsb.set,
                              xscrollcommand=hsb.set)

        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        self._tree.tag_configure("even", background=C["row_even"])
        self._tree.tag_configure("odd",  background=C["row_odd"])

        self._tree.bind("<<TreeviewSelect>>", self._on_row_select)
        self._tree.bind("<Double-1>",          self._on_row_select)

    # ── Status bar ──────────────────────────────────────────────────── #

    def _build_statusbar(self):
        bar = tk.Frame(self, bg=C["statusbar"], pady=3)
        bar.pack(fill="x", side="bottom")
        self._status_var = tk.StringVar(value="Ready")
        tk.Label(bar, textvariable=self._status_var,
                 bg=C["statusbar"], fg=C["statusbar_fg"],
                 font=("Segoe UI", 8)).pack(side="left", padx=10)
        tk.Label(bar, text="Employee Management System v1.0",
                 bg=C["statusbar"], fg=C["muted"],
                 font=("Segoe UI", 8)).pack(side="right", padx=10)

    # ================================================================== #
    #  Data helpers                                                        #
    # ================================================================== #

    def _refresh_table(self, rows=None):
        """Clear and repopulate the treeview. Refreshes stats afterwards."""
        self._tree.delete(*self._tree.get_children())
        if rows is None:
            rows = self.db.read_all()
        for i, r in enumerate(rows):
            sal = f"${r['salary']:,.0f}" if r["salary"] is not None else "\u2014"
            tag = "even" if i % 2 == 0 else "odd"
            self._tree.insert("", "end", tags=(tag,), values=(
                r["id"], r["first_name"], r["last_name"],
                r["department"], r["position"], r["email"],
                r["phone"] or "\u2014", sal,
                r["hire_date"] or "\u2014",
            ))
        self._refresh_stats()

    def _refresh_stats(self):
        s = self.db.get_stats()
        self._svars["total"].set(str(s["total"]))
        self._svars["depts"].set(str(s["departments"]))
        avg = s["avg_salary"]
        self._svars["avg"].set(f"${avg:,.0f}" if avg else "$0")

    def _form_values(self):
        """Return a dict of stripped values from all form widgets."""
        return {k: w.get().strip() for k, w in self._widgets.items()}

    def _validate(self, d):
        """Return an error string if validation fails, else None."""
        if not d["first_name"]:
            return "First Name is required."
        if not d["last_name"]:
            return "Last Name is required."
        if d["department"] in ("", "Select Department"):
            return "Please select a Department."
        if not d["position"]:
            return "Position is required."
        if not d["email"] or "@" not in d["email"]:
            return "A valid Email address is required."
        if d["salary"]:
            try:
                float(d["salary"])
            except ValueError:
                return "Salary must be a numeric value."
        return None

    def _populate_form(self, emp):
        """Fill form widgets from a sqlite3.Row object."""
        for key, widget in self._widgets.items():
            value = emp[key]
            if isinstance(widget, ttk.Combobox):
                widget.set(value or "Select Department")
            else:
                widget.delete(0, "end")
                if value is not None:
                    widget.insert(0, str(value))

    def _set_status(self, msg):
        self._status_var.set(f"  {msg}")

    # ================================================================== #
    #  CRUD command handlers                                               #
    # ================================================================== #

    def _cmd_add(self):
        d = self._form_values()
        err = self._validate(d)
        if err:
            messagebox.showerror("Validation Error", err, parent=self)
            return
        try:
            self.db.create(
                d["first_name"], d["last_name"],
                d["department"], d["position"], d["email"],
                phone=d["phone"] or None,
                salary=float(d["salary"]) if d["salary"] else None,
                hire_date=d["hire_date"] or None,
            )
            self._refresh_table()
            self._clear_form()
            self._set_status(
                f"Added: {d['first_name']} {d['last_name']}"
            )
        except Exception as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)

    def _cmd_update(self):
        if self._sel_id is None:
            messagebox.showwarning(
                "No Selection",
                "Select an employee from the table first.",
                parent=self,
            )
            return
        d = self._form_values()
        err = self._validate(d)
        if err:
            messagebox.showerror("Validation Error", err, parent=self)
            return
        try:
            self.db.update(
                self._sel_id,
                d["first_name"], d["last_name"],
                d["department"], d["position"], d["email"],
                phone=d["phone"] or None,
                salary=float(d["salary"]) if d["salary"] else None,
                hire_date=d["hire_date"] or None,
            )
            self._refresh_table()
            self._set_status(f"Updated employee ID {self._sel_id}")
        except Exception as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)

    def _cmd_delete(self):
        if self._sel_id is None:
            messagebox.showwarning(
                "No Selection",
                "Select an employee from the table first.",
                parent=self,
            )
            return
        sel = self._tree.selection()
        if not sel:
            return
        vals = self._tree.item(sel[0])["values"]
        name = f"{vals[1]} {vals[2]}"
        confirmed = messagebox.askyesno(
            "Confirm Delete",
            f"Permanently delete '{name}'?\n\nThis action cannot be undone.",
            icon="warning",
            parent=self,
        )
        if not confirmed:
            return
        try:
            self.db.delete(self._sel_id)
            self._refresh_table()
            self._clear_form()
            self._set_status(f"Deleted: {name}")
        except Exception as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)

    def _clear_form(self):
        for key, widget in self._widgets.items():
            if isinstance(widget, ttk.Combobox):
                widget.set("Select Department")
            else:
                widget.delete(0, "end")
                if key == "hire_date":
                    widget.insert(0, datetime.today().strftime("%Y-%m-%d"))
        self._sel_id = None
        self._set_status("Form cleared.")

    # ================================================================== #
    #  Event handlers                                                      #
    # ================================================================== #

    def _on_row_select(self, _event=None):
        sel = self._tree.selection()
        if not sel:
            return
        vals = self._tree.item(sel[0])["values"]
        if not vals:
            return
        self._sel_id = vals[0]
        emp = self.db.read_one(self._sel_id)
        if emp:
            self._populate_form(emp)
            self._set_status(
                f"Selected: {emp['first_name']} {emp['last_name']}  "
                f"(ID {emp['id']})"
            )

    def _on_search(self):
        q = self._search_var.get()
        self._refresh_table(self.db.search(q) if q else None)

    def _sort_col(self, col):
        """Toggle sort order on the given column header click."""
        asc = self._sort_asc.get(col, True)
        rows = [(self._tree.set(c, col), c) for c in self._tree.get_children()]
        numeric = col in ("ID", "Salary")

        def key_fn(x):
            v = x[0].replace("$", "").replace(",", "").replace("\u2014", "0")
            if numeric:
                try:
                    return float(v)
                except ValueError:
                    return 0.0
            return v.lower()

        rows.sort(key=key_fn, reverse=not asc)
        for i, (_, child) in enumerate(rows):
            self._tree.move(child, "", i)
            self._tree.item(child,
                            tags=("even" if i % 2 == 0 else "odd",))
        self._sort_asc[col] = not asc


# ------------------------------------------------------------------ #
#  Entry point                                                         #
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    app = EmployeeApp()
    app.mainloop()
