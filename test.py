#!/usr/bin/env python3
"""
hotel_inventory_polished_light.py
Single-file Hotel Inventory app (PyQt6 + SQLite). Light theme + soft button colors.
"""

from __future__ import annotations
import os
import sys
import sqlite3
from datetime import datetime, date
from typing import Optional, Tuple, List

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QIcon, QFont
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QMessageBox,
    QComboBox, QDoubleSpinBox, QFileDialog, QGroupBox, QFormLayout,
    QDialog, QDialogButtonBox, QSpinBox, QSizePolicy, QHeaderView, QToolBar, QStatusBar
)

DB_PATH = "hotel_inventory.db"


# ------------------------------
# Styling (light theme)
# ------------------------------
def apply_styles(app: QApplication):
    # Use a legible UI font
    app.setFont(QFont("Segoe UI", 10))
    # Light pastel color palette, gentle contrasts
    stylesheet = """
    QWidget {
        background: #F7F9FB;
        color: #222;
    }
    QGroupBox {
        border: 1px solid #E3E8EE;
        margin-top: 8px;
        border-radius: 8px;
        padding: 10px;
        background: #FFFFFF;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 4px;
        color: #2c3e50;
        font-weight: 600;
    }
    QLabel { color: #1f2933; }
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
        background: #ffffff;
        border: 1px solid #D6E0EA;
        padding: 6px;
        border-radius: 6px;
        min-height: 28px;
    }
    QTableWidget {
        background: #FFFFFF;
        gridline-color: #EEF3F8;
        border: 1px solid #E6EDF4;
    }
    QHeaderView::section {
        background: #F1F6FA;
        padding: 6px;
        border: 1px solid #E6EDF4;
        font-weight: 600;
    }

    /* Buttons by role - soft pastel colors */
    QPushButton[role="primary"] {
        background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #7FB3D5, stop:1 #6CA0DC);
        color: white;
        border: none;
        padding: 6px 12px;
        border-radius: 8px;
        min-height: 30px;
        font-weight: 600;
    }
    QPushButton[role="primary"]:hover {
        background-color: #5B91C6;
    }
    QPushButton[role="success"] {
        background-color: #9FD26C;
        color: #14320F;
        border: none;
        padding: 6px 12px;
        border-radius: 8px;
        min-height: 30px;
        font-weight: 600;
    }
    QPushButton[role="success"]:hover {
        background-color: #85C055;
    }
    QPushButton[role="neutral"] {
        background-color: #F3F6F9;
        color: #213243;
        border: 1px solid #E3E8EE;
        padding: 6px 12px;
        border-radius: 8px;
        min-height: 30px;
        font-weight: 600;
    }
    QPushButton[role="danger"] {
        background-color: #F2A8A8;
        color: #4A1A1A;
        border: none;
        padding: 6px 12px;
        border-radius: 8px;
        min-height: 30px;
        font-weight: 700;
    }
    QPushButton[role="danger"]:hover {
        background-color: #E18686;
    }
    QToolBar {
        background: #FFFFFF;
        border-bottom: 1px solid #E6EDF4;
    }
    QStatusBar {
        background: #F7F9FB;
        border-top: 1px solid #E6EDF4;
    }
    """
    app.setStyleSheet(stylesheet)


# ------------------------------
# Database utilities / schema
# ------------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(seed=True):
    conn = get_conn()
    cur = conn.cursor()

    # categories, suppliers, locations, item, movement
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS category (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        description TEXT
    );

    CREATE TABLE IF NOT EXISTS supplier (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        contact_name TEXT,
        phone TEXT,
        email TEXT,
        notes TEXT
    );

    CREATE TABLE IF NOT EXISTS location (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        type TEXT NOT NULL,
        notes TEXT
    );

    CREATE TABLE IF NOT EXISTS item (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sku TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        category_id INTEGER NOT NULL,
        supplier_id INTEGER,
        uom TEXT NOT NULL DEFAULT 'unit',
        cost_price REAL NOT NULL DEFAULT 0,
        sell_price REAL,
        reorder_point REAL NOT NULL DEFAULT 0,
        reorder_qty REAL NOT NULL DEFAULT 0,
        is_active INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY(category_id) REFERENCES category(id),
        FOREIGN KEY(supplier_id) REFERENCES supplier(id)
    );

    CREATE TABLE IF NOT EXISTS movement (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        item_id INTEGER NOT NULL,
        from_location_id INTEGER,
        to_location_id INTEGER,
        qty REAL NOT NULL,
        type TEXT NOT NULL,
        ref TEXT,
        unit_cost REAL,
        notes TEXT,
        FOREIGN KEY(item_id) REFERENCES item(id),
        FOREIGN KEY(from_location_id) REFERENCES location(id),
        FOREIGN KEY(to_location_id) REFERENCES location(id)
    );
    """)
    conn.commit()

    if seed:
        # small seed only if empty
        if cur.execute("SELECT COUNT(*) FROM category").fetchone()[0] == 0:
            cur.executemany("INSERT INTO category(name, description) VALUES(?,?)", [
                ("Beverages", "Drinks & bottled water"),
                ("Housekeeping", "Room supplies and amenities"),
            ])
        if cur.execute("SELECT COUNT(*) FROM supplier").fetchone()[0] == 0:
            cur.execute("INSERT INTO supplier(name, contact_name, phone, email, notes) VALUES (?,?,?,?,?)",
                        ("Metro Foodservice", "Anna", "+1-555-0100", "orders@example.com", "Preferred"))
        if cur.execute("SELECT COUNT(*) FROM location").fetchone()[0] == 0:
            cur.executemany("INSERT INTO location(name, type, notes) VALUES (?,?,?)", [
                ("Main Store", "Store", ""),
                ("Kitchen", "Kitchen", ""),
                ("Bar", "Bar", "")
            ])
        if cur.execute("SELECT COUNT(*) FROM item").fetchone()[0] == 0:
            cur.execute("SELECT id FROM category WHERE name='Beverages'")
            cat_row = cur.fetchone()
            cat_id = cat_row["id"] if cat_row else 1
            cur.execute("SELECT id FROM supplier LIMIT 1")
            sup_row = cur.fetchone()
            sup_id = sup_row["id"] if sup_row else None
            cur.execute("""
                INSERT INTO item(sku, name, category_id, supplier_id, uom, cost_price, sell_price, reorder_point, reorder_qty)
                VALUES(?,?,?,?,?,?,?,?,?)
            """, ("BEV-001", "Coke 330ml Can", cat_id, sup_id, "can", 0.40, 2.50, 120, 240))
    conn.commit()
    conn.close()


def now_iso():
    return datetime.utcnow().isoformat(timespec="seconds")


# ------------------------------
# Small helpers
# ------------------------------
def query_all(sql: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def execute(sql: str, params: tuple = ()):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(sql, params)
    conn.commit()
    conn.close()


# ------------------------------
# Lightweight table helper
# ------------------------------
def populate_table_from_rows(tbl: QTableWidget, rows: List[sqlite3.Row], columns: List[str]):
    tbl.clear()
    tbl.setColumnCount(len(columns))
    tbl.setHorizontalHeaderLabels(columns)
    tbl.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, col in enumerate(columns):
            v = row[col] if col in row.keys() else ""
            it = QTableWidgetItem("" if v is None else str(v))
            it.setFlags(it.flags() ^ Qt.ItemFlag.ItemIsEditable)
            tbl.setItem(r, c, it)
    tbl.resizeColumnsToContents()
    tbl.horizontalHeader().setStretchLastSection(True)
    tbl.clearSelection()


# ------------------------------
# Dashboard Tab
# ------------------------------
class DashboardTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        v = QVBoxLayout(self)
        header = QLabel("<h2>Dashboard</h2>")
        v.addWidget(header)
        self.kpi = QLabel("")
        v.addWidget(self.kpi)
        self.soh_table = QTableWidget()
        self.soh_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        v.addWidget(QLabel("Stock On Hand (non-zero)"))
        v.addWidget(self.soh_table)
        self.refresh()

    def refresh(self):
        # KPIs
        rows = query_all("SELECT COUNT(*) as c FROM item WHERE is_active=1")
        items = rows[0]["c"] if rows else 0
        rows = query_all("SELECT COUNT(*) as c FROM movement WHERE date(ts) = date('now')")
        mov = rows[0]["c"] if rows else 0
        self.kpi.setText(f"Active items: <b>{items}</b> &nbsp;&nbsp; Movements today: <b>{mov}</b>")
        # Stock on hand query
        soh_sql = """
        WITH inflow AS (
            SELECT item_id, to_location_id AS loc, SUM(qty) AS q_in FROM movement WHERE to_location_id IS NOT NULL GROUP BY item_id, to_location_id
        ), outflow AS (
            SELECT item_id, from_location_id AS loc, SUM(qty) AS q_out FROM movement WHERE from_location_id IS NOT NULL GROUP BY item_id, from_location_id
        ), merged AS (
            SELECT item_id, loc, q_in, 0 AS q_out FROM inflow
            UNION ALL
            SELECT item_id, loc, 0 AS q_in, q_out FROM outflow
        )
        SELECT it.id as item_id, it.sku, it.name AS item_name, COALESCE(loc.name,'—') AS location, SUM(q_in - q_out) AS stock_on_hand
        FROM merged m
        JOIN item it ON it.id = m.item_id
        LEFT JOIN location loc ON loc.id = m.loc
        GROUP BY it.id, it.sku, it.name, location
        HAVING stock_on_hand <> 0
        ORDER BY it.name, location;
        """
        rows = query_all(soh_sql)
        cols = ["item_id", "sku", "item_name", "location", "stock_on_hand"]
        populate_table_from_rows(self.soh_table, rows, cols)


# ------------------------------
# Items Tab
# ------------------------------
class ItemsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(10)

        # Add item form (compact)
        box = QGroupBox("Add Item")
        frm = QFormLayout(box)
        frm.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        frm.setFormAlignment(Qt.AlignmentFlag.AlignLeft)
        frm.setHorizontalSpacing(12)
        frm.setVerticalSpacing(8)

        self.sku = QLineEdit(); self.name = QLineEdit()
        self.cat = QComboBox(); self.supplier = QComboBox()
        self.uom = QLineEdit(); self.uom.setText("unit")
        self.cost = QDoubleSpinBox(); self.cost.setMaximum(1e9); self.cost.setDecimals(2)
        self.reorder = QSpinBox(); self.reorder.setMaximum(1_000_000)
        btn_add = QPushButton("Add Item")
        btn_add.setProperty("role", "success")
        btn_add.setToolTip("Add a new inventory item")
        btn_add.clicked.connect(self.add_item)
        # Enter key binds: pressing Enter in name triggers add
        self.name.returnPressed = btn_add.click

        frm.addRow("SKU", self.sku)
        frm.addRow("Name", self.name)
        frm.addRow("Category", self.cat)
        frm.addRow("Supplier", self.supplier)
        frm.addRow("UOM", self.uom)
        frm.addRow("Cost", self.cost)
        frm.addRow("Reorder Point", self.reorder)
        frm.addRow(btn_add)
        self.layout.addWidget(box)

        # Search + actions
        h = QHBoxLayout()
        self.search = QLineEdit(); self.search.setPlaceholderText("Search SKU or name…")
        self.search.textChanged.connect(self.refresh_table)
        btn_refresh = QPushButton("Refresh"); btn_refresh.setProperty("role", "primary"); btn_refresh.clicked.connect(self.refresh_table)
        btn_delete = QPushButton("Delete Selected"); btn_delete.setProperty("role", "danger"); btn_delete.clicked.connect(self.delete_selected)
        h.addWidget(self.search, 2); h.addWidget(btn_refresh, 0); h.addWidget(btn_delete, 0)
        self.layout.addLayout(h)

        # Table
        self.tbl = QTableWidget()
        self.tbl.setSortingEnabled(True)
        self.tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.layout.addWidget(self.tbl)

        self.refresh_refs()
        self.refresh_table()

    def refresh_refs(self):
        self.cat.clear(); self.supplier.clear()
        cats = query_all("SELECT id, name FROM category ORDER BY name")
        for r in cats:
            self.cat.addItem(r["name"], r["id"])
        sups = query_all("SELECT id, name FROM supplier ORDER BY name")
        self.supplier.addItem("— None —", None)
        for r in sups:
            self.supplier.addItem(r["name"], r["id"])

    def refresh_table(self):
        txt = self.search.text().strip()
        base = """
            SELECT i.id, i.sku, i.name, c.name as category, s.name as supplier, i.uom, i.cost_price
            FROM item i
            LEFT JOIN category c ON i.category_id = c.id
            LEFT JOIN supplier s ON i.supplier_id = s.id
        """
        params: Tuple = ()
        if txt:
            base += " WHERE i.sku LIKE ? OR i.name LIKE ? "
            params = (f"%{txt}%", f"%{txt}%")
        base += " ORDER BY i.id DESC"
        rows = query_all(base, params)
        cols = ["id", "sku", "name", "category", "supplier", "uom", "cost_price"]
        populate_table_from_rows(self.tbl, rows, cols)
        self.tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def add_item(self):
        sku = self.sku.text().strip()
        name = self.name.text().strip()
        if not sku or not name:
            QMessageBox.warning(self, "Missing", "SKU and Name are required.")
            return
        cat_id = self.cat.currentData()
        sup = self.supplier.currentData()
        try:
            execute(
                "INSERT INTO item(sku, name, category_id, supplier_id, uom, cost_price, reorder_point) VALUES(?,?,?,?,?,?,?)",
                (sku, name, int(cat_id), int(sup) if sup is not None else None, self.uom.text().strip() or "unit",
                 float(self.cost.value()), float(self.reorder.value()))
            )
        except sqlite3.IntegrityError as e:
            QMessageBox.critical(self, "Integrity Error", str(e))
            return
        # reset inputs
        self.sku.clear(); self.name.clear(); self.uom.setText("unit"); self.cost.setValue(0); self.reorder.setValue(0)
        self.refresh_table()
        self.parent_refresh()

    def delete_selected(self):
        r = self.tbl.currentRow()
        if r < 0:
            QMessageBox.information(self, "Select", "Select a row to delete")
            return
        id_text = self.tbl.item(r, 0).text()
        if not id_text.isdigit():
            QMessageBox.warning(self, "Error", "invalid id")
            return
        if QMessageBox.question(self, "Confirm", "Delete selected item? Movements remain.") != QMessageBox.StandardButton.Yes:
            return
        execute("DELETE FROM item WHERE id = ?", (int(id_text),))
        self.refresh_table()
        self.parent_refresh()

    def parent_refresh(self):
        # notify main window (if present)
        w = self.window()
        if hasattr(w, "refresh_all"):
            w.refresh_all()


# ------------------------------
# Movement tab (Receive / Issue)
# ------------------------------
class MovementTab(QWidget):
    def __init__(self, title: str, mode: str, parent=None):
        super().__init__(parent)
        self.mode = mode  # 'RECEIVE' or 'ISSUE'
        v = QVBoxLayout(self)
        v.setSpacing(10)
        box = QGroupBox(title)
        form = QFormLayout(box)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(8)

        self.item_cb = QComboBox()
        self.from_cb = QComboBox(); self.to_cb = QComboBox()
        self.qty = QDoubleSpinBox(); self.qty.setMaximum(1e9); self.qty.setDecimals(2)
        self.cost = QDoubleSpinBox(); self.cost.setMaximum(1e9); self.cost.setDecimals(2)
        self.ref = QLineEdit()
        self.notes = QLineEdit()

        # fill items and locations
        self.reload_refs()

        form.addRow("Item", self.item_cb)
        if mode == "RECEIVE":
            form.addRow("To Location", self.to_cb)
            form.addRow("Qty", self.qty)
            form.addRow("Unit Cost (opt)", self.cost)
        else:
            form.addRow("From Location", self.from_cb)
            form.addRow("Qty", self.qty)
        form.addRow("Ref", self.ref)
        form.addRow("Notes", self.notes)

        self.post_btn = QPushButton("Post")
        self.post_btn.setProperty("role", "primary")
        self.post_btn.clicked.connect(self.post)
        form.addRow(self.post_btn)

        v.addWidget(box)

    def reload_refs(self):
        self.item_cb.clear(); self.from_cb.clear(); self.to_cb.clear()
        items = query_all("SELECT id, sku, name, cost_price FROM item WHERE is_active=1 ORDER BY name")
        for r in items:
            self.item_cb.addItem(f"{r['sku']} — {r['name']}", (r["id"], r["cost_price"]))
        locs = query_all("SELECT id, name FROM location ORDER BY name")
        for r in locs:
            self.from_cb.addItem(r["name"], r["id"])
            self.to_cb.addItem(r["name"], r["id"])

    def post(self):
        if self.qty.value() <= 0:
            QMessageBox.warning(self, "Invalid", "Quantity must be > 0")
            return
        data = self.item_cb.currentData()
        if data is None:
            QMessageBox.warning(self, "No item", "Select an item")
            return
        item_id, default_cost = data
        from_id = None; to_id = None; unit_cost = None
        if self.mode == "RECEIVE":
            to_id = self.to_cb.currentData()
            unit_cost = float(self.cost.value()) if self.cost.value() > 0 else float(default_cost or 0)
        else:
            from_id = self.from_cb.currentData()

        execute("""
            INSERT INTO movement(ts, item_id, from_location_id, to_location_id, qty, type, ref, unit_cost, notes)
            VALUES(?,?,?,?,?,?,?,?,?)
        """, (now_iso(), item_id, from_id, to_id, float(self.qty.value()), self.mode, self.ref.text().strip() or None, unit_cost, self.notes.text().strip() or None))
        QMessageBox.information(self, "Posted", f"{self.mode} recorded.")
        self.qty.setValue(0); self.ref.clear(); self.notes.clear(); self.cost.setValue(0)
        # notify parent
        w = self.window()
        if hasattr(w, "refresh_all"):
            w.refresh_all()


# ------------------------------
# Reports tab
# ------------------------------
class ReportsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        v = QVBoxLayout(self)
        v.setSpacing(10)
        v.addWidget(QLabel("<b>Stock on Hand</b>"))
        self.tbl = QTableWidget()
        v.addWidget(self.tbl)
        btn_export = QPushButton("Export CSV")
        btn_export.setProperty("role", "primary")
        btn_export.clicked.connect(self.export_csv)
        v.addWidget(btn_export)
        self.refresh()

    def refresh(self):
        soh_sql = """
        WITH inflow AS (
            SELECT item_id, to_location_id AS loc, SUM(qty) AS q_in FROM movement WHERE to_location_id IS NOT NULL GROUP BY item_id, to_location_id
        ), outflow AS (
            SELECT item_id, from_location_id AS loc, SUM(qty) AS q_out FROM movement WHERE from_location_id IS NOT NULL GROUP BY item_id, from_location_id
        ), merged AS (
            SELECT item_id, loc, q_in, 0 AS q_out FROM inflow
            UNION ALL
            SELECT item_id, loc, 0 AS q_in, q_out FROM outflow
        )
        SELECT it.id as item_id, it.sku, it.name AS item_name, COALESCE(loc.name,'—') AS location, SUM(q_in - q_out) AS stock_on_hand
        FROM merged m
        JOIN item it ON it.id = m.item_id
        LEFT JOIN location loc ON loc.id = m.loc
        GROUP BY it.id, it.sku, it.name, location
        HAVING stock_on_hand <> 0
        ORDER BY it.name, location;
        """
        rows = query_all(soh_sql)
        cols = ["item_id", "sku", "item_name", "location", "stock_on_hand"]
        populate_table_from_rows(self.tbl, rows, cols)

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save CSV", f"stock_{date.today().isoformat()}.csv", "CSV Files (*.csv)")
        if not path:
            return
        import csv
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            headers = [self.tbl.horizontalHeaderItem(c).text() for c in range(self.tbl.columnCount())]
            writer.writerow(headers)
            for r in range(self.tbl.rowCount()):
                writer.writerow([self.tbl.item(r, c).text() if self.tbl.item(r, c) else "" for c in range(self.tbl.columnCount())])
        QMessageBox.information(self, "Exported", f"CSV saved to {path}")


# ------------------------------
# Manage refs dialog (add / delete)
# ------------------------------
class ManageRefsDialog(QDialog):
    def __init__(self, kind: str, parent=None):
        super().__init__(parent)
        self.kind = kind  # 'category', 'supplier', 'location'
        self.setWindowTitle(f"Manage {kind.title()}")
        v = QVBoxLayout(self)
        v.setSpacing(8)

        form = QFormLayout()
        self.name = QLineEdit()
        self.extra = QLineEdit()
        if kind == "category":
            form.addRow("Name", self.name); form.addRow("Description", self.extra)
        elif kind == "supplier":
            form.addRow("Name", self.name); form.addRow("Contact", self.extra)
        else:
            form.addRow("Name", self.name); form.addRow("Type", self.extra)
        v.addLayout(form)

        # list existing with delete
        self.tbl = QTableWidget()
        self.tbl.setColumnCount(2)
        self.tbl.setHorizontalHeaderLabels(["id", "name"])
        v.addWidget(self.tbl)

        h = QHBoxLayout()
        btn_add = QPushButton("Add"); btn_add.setProperty("role", "success"); btn_add.clicked.connect(self.add)
        btn_delete = QPushButton("Delete Selected"); btn_delete.setProperty("role", "danger"); btn_delete.clicked.connect(self.delete_selected)
        h.addWidget(btn_add); h.addWidget(btn_delete)
        v.addLayout(h)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btns.rejected.connect(self.reject); btns.accepted.connect(self.accept)
        v.addWidget(btns)

        self.refresh_table()

    def refresh_table(self):
        rows = query_all(f"SELECT id, name FROM {self.kind} ORDER BY name")
        populate_table_from_rows(self.tbl, rows, ["id", "name"])

    def add(self):
        n = self.name.text().strip()
        if not n:
            QMessageBox.warning(self, "Missing", "Name required")
            return
        if self.kind == "category":
            execute("INSERT OR IGNORE INTO category(name, description) VALUES(?,?)", (n, self.extra.text().strip() or None))
        elif self.kind == "supplier":
            execute("INSERT OR IGNORE INTO supplier(name, contact_name) VALUES(?,?)", (n, self.extra.text().strip() or None))
        else:
            execute("INSERT OR IGNORE INTO location(name, type) VALUES(?,?)", (n, self.extra.text().strip() or None))
        self.name.clear(); self.extra.clear()
        self.refresh_table()

    def delete_selected(self):
        r = self.tbl.currentRow()
        if r < 0:
            QMessageBox.information(self, "Select", "Select a row to delete")
            return
        id_text = self.tbl.item(r, 0).text()
        if not id_text.isdigit():
            QMessageBox.warning(self, "Error", "Invalid id")
            return
        if QMessageBox.question(self, "Confirm", "Delete? This may orphan related records.") != QMessageBox.StandardButton.Yes:
            return
        execute(f"DELETE FROM {self.kind} WHERE id = ?", (int(id_text),))
        self.refresh_table()


# ------------------------------
# Main window
# ------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hotel Inventory — Polished (Light)")
        self.resize(1100, 720)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.tab_dashboard = DashboardTab()
        self.tab_items = ItemsTab()
        self.tab_receive = MovementTab("Receive", "RECEIVE")
        self.tab_issue = MovementTab("Issue", "ISSUE")
        self.tab_reports = ReportsTab()
        for title, widget in [
            ("Dashboard", self.tab_dashboard), ("Items", self.tab_items),
            ("Receive", self.tab_receive), ("Issue", self.tab_issue), ("Reports", self.tab_reports)
        ]:
            self.tabs.addTab(widget, title)

        # toolbar and menu
        tb = QToolBar("Main")
        self.addToolBar(tb)
        act_refresh = QAction("⟳ Refresh", self); act_refresh.triggered.connect(self.refresh_all)
        tb.addAction(act_refresh)
        act_manage = QAction("⚙ Manage refs", self); act_manage.triggered.connect(self.open_manage_menu)
        tb.addAction(act_manage)
        self.setStatusBar(QStatusBar())

    def open_manage_menu(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Manage References")
        v = QVBoxLayout(dlg)
        v.setSpacing(8)
        for kind in ("category", "supplier", "location"):
            btn = QPushButton(f"Manage {kind.title()}")
            btn.setProperty("role", "neutral")
            btn.clicked.connect(lambda _, k=kind: self.open_manage(k))
            v.addWidget(btn)
        btn_close = QPushButton("Close"); btn_close.setProperty("role", "neutral"); btn_close.clicked.connect(dlg.accept)
        v.addWidget(btn_close)
        dlg.exec()

    def open_manage(self, kind: str):
        dlg = ManageRefsDialog(kind, self)
        dlg.exec()
        self.refresh_all()

    def refresh_all(self):
        self.tab_dashboard.refresh()
        self.tab_items.refresh_refs()
        self.tab_items.refresh_table()
        self.tab_receive.reload_refs()
        self.tab_issue.reload_refs()
        self.tab_reports.refresh()
        self.statusBar().showMessage("Refreshed", 2000)


def main():
    init_db()
    app = QApplication(sys.argv)
    apply_styles(app)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
