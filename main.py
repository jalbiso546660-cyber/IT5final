#!/usr/bin/env python3
"""
Hotel Inventory Management System
A comprehensive PyQt6-based inventory system for hotel operations with SQLite backend.
"""

from __future__ import annotations
import os
import sys
import sqlite3
import csv
from datetime import datetime, date
from typing import Optional, Tuple, List, Dict, Any
from dataclasses import dataclass

from PyQt6.QtCore import Qt, QTimer, QDate
from PyQt6.QtGui import QAction, QIcon, QFont, QPalette, QColor
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QMessageBox,
    QComboBox, QDoubleSpinBox, QFileDialog, QGroupBox, QFormLayout,
    QDialog, QDialogButtonBox, QSpinBox, QSizePolicy, QHeaderView,
    QToolBar, QStatusBar, QProgressBar, QSplitter, QFrame, QTextEdit,
    QSystemTrayIcon, QMenu, QCheckBox, QDateEdit, QGridLayout
)

# Constants
DB_PATH = "hotel_inventory.db"
APP_VERSION = "2.0.0"
COMPANY_NAME = "Hotel Inventory System"


# ------------------------------
# Data Models
# ------------------------------
@dataclass
class InventoryItem:
    id: int
    sku: str
    name: str
    category_id: int
    supplier_id: Optional[int]
    uom: str
    cost_price: float
    sell_price: Optional[float]
    reorder_point: float
    reorder_qty: float
    is_active: bool


@dataclass
class StockMovement:
    id: int
    timestamp: str
    item_id: int
    from_location_id: Optional[int]
    to_location_id: Optional[int]
    quantity: float
    movement_type: str
    reference: Optional[str]
    unit_cost: Optional[float]
    notes: Optional[str]


# ------------------------------
# Database Layer
# ------------------------------
class DatabaseManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.db_path = DB_PATH
            self.initialized = True

    def get_connection(self) -> sqlite3.Connection:
        """Get database connection with row factory"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def execute_query(self, sql: str, params: tuple = ()) -> List[sqlite3.Row]:
        """Execute SELECT query and return results"""
        conn = self.get_connection()
        try:
            cur = conn.cursor()
            cur.execute(sql, params)
            return cur.fetchall()
        finally:
            conn.close()

    def execute_command(self, sql: str, params: tuple = ()) -> bool:
        """Execute INSERT/UPDATE/DELETE command"""
        conn = self.get_connection()
        try:
            cur = conn.cursor()
            cur.execute(sql, params)
            conn.commit()
            return True
        except sqlite3.Error as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def initialize_database(self, seed_data: bool = True) -> bool:
        """Initialize database schema and seed data"""
        try:
            conn = self.get_connection()
            cur = conn.cursor()

            # Create tables
            tables_sql = """
                         CREATE TABLE IF NOT EXISTS category \
                         ( \
                             id \
                             INTEGER \
                             PRIMARY \
                             KEY \
                             AUTOINCREMENT, \
                             name \
                             TEXT \
                             UNIQUE \
                             NOT \
                             NULL, \
                             description \
                             TEXT, \
                             created_at \
                             TEXT \
                             DEFAULT \
                             CURRENT_TIMESTAMP
                         );

                         CREATE TABLE IF NOT EXISTS supplier \
                         ( \
                             id \
                             INTEGER \
                             PRIMARY \
                             KEY \
                             AUTOINCREMENT, \
                             name \
                             TEXT \
                             UNIQUE \
                             NOT \
                             NULL, \
                             contact_name \
                             TEXT, \
                             phone \
                             TEXT, \
                             email \
                             TEXT, \
                             notes \
                             TEXT, \
                             created_at \
                             TEXT \
                             DEFAULT \
                             CURRENT_TIMESTAMP
                         );

                         CREATE TABLE IF NOT EXISTS location \
                         ( \
                             id \
                             INTEGER \
                             PRIMARY \
                             KEY \
                             AUTOINCREMENT, \
                             name \
                             TEXT \
                             UNIQUE \
                             NOT \
                             NULL, \
                             type \
                             TEXT \
                             NOT \
                             NULL, \
                             notes \
                             TEXT, \
                             created_at \
                             TEXT \
                             DEFAULT \
                             CURRENT_TIMESTAMP
                         );

                         CREATE TABLE IF NOT EXISTS item \
                         ( \
                             id \
                             INTEGER \
                             PRIMARY \
                             KEY \
                             AUTOINCREMENT, \
                             sku \
                             TEXT \
                             UNIQUE \
                             NOT \
                             NULL, \
                             name \
                             TEXT \
                             NOT \
                             NULL, \
                             category_id \
                             INTEGER \
                             NOT \
                             NULL, \
                             supplier_id \
                             INTEGER, \
                             uom \
                             TEXT \
                             NOT \
                             NULL \
                             DEFAULT \
                             'unit', \
                             cost_price \
                             REAL \
                             NOT \
                             NULL \
                             DEFAULT \
                             0, \
                             sell_price \
                             REAL, \
                             reorder_point \
                             REAL \
                             NOT \
                             NULL \
                             DEFAULT \
                             0, \
                             reorder_qty \
                             REAL \
                             NOT \
                             NULL \
                             DEFAULT \
                             0, \
                             is_active \
                             INTEGER \
                             NOT \
                             NULL \
                             DEFAULT \
                             1, \
                             created_at \
                             TEXT \
                             DEFAULT \
                             CURRENT_TIMESTAMP, \
                             updated_at \
                             TEXT \
                             DEFAULT \
                             CURRENT_TIMESTAMP, \
                             FOREIGN \
                             KEY \
                         ( \
                             category_id \
                         ) REFERENCES category \
                         ( \
                             id \
                         ) ON DELETE RESTRICT,
                             FOREIGN KEY \
                         ( \
                             supplier_id \
                         ) REFERENCES supplier \
                         ( \
                             id \
                         ) \
                           ON DELETE SET NULL
                             );

                         CREATE TABLE IF NOT EXISTS movement \
                         ( \
                             id \
                             INTEGER \
                             PRIMARY \
                             KEY \
                             AUTOINCREMENT, \
                             ts \
                             TEXT \
                             NOT \
                             NULL, \
                             item_id \
                             INTEGER \
                             NOT \
                             NULL, \
                             from_location_id \
                             INTEGER, \
                             to_location_id \
                             INTEGER, \
                             qty \
                             REAL \
                             NOT \
                             NULL, \
                             type \
                             TEXT \
                             NOT \
                             NULL, \
                             ref \
                             TEXT, \
                             unit_cost \
                             REAL, \
                             notes \
                             TEXT, \
                             created_at \
                             TEXT \
                             DEFAULT \
                             CURRENT_TIMESTAMP, \
                             FOREIGN \
                             KEY \
                         ( \
                             item_id \
                         ) REFERENCES item \
                         ( \
                             id \
                         ) ON DELETE RESTRICT,
                             FOREIGN KEY \
                         ( \
                             from_location_id \
                         ) REFERENCES location \
                         ( \
                             id \
                         ) \
                           ON DELETE RESTRICT,
                             FOREIGN KEY \
                         ( \
                             to_location_id \
                         ) REFERENCES location \
                         ( \
                             id \
                         ) \
                           ON DELETE RESTRICT
                             );

                         CREATE INDEX IF NOT EXISTS idx_movement_ts ON movement(ts);
                         CREATE INDEX IF NOT EXISTS idx_movement_item ON movement(item_id);
                         CREATE INDEX IF NOT EXISTS idx_item_sku ON item(sku);
                         CREATE INDEX IF NOT EXISTS idx_item_category ON item(category_id); \
                         """

            cur.executescript(tables_sql)

            if seed_data:
                self._seed_initial_data(cur)

            conn.commit()
            return True

        except sqlite3.Error as e:
            print(f"Database initialization failed: {e}")
            return False
        finally:
            conn.close()

    def _seed_initial_data(self, cursor: sqlite3.Cursor):
        """Seed initial data if tables are empty"""
        # Categories
        if cursor.execute("SELECT COUNT(*) FROM category").fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO category(name, description) VALUES(?,?)",
                [
                    ("Beverages", "Drinks & bottled water"),
                    ("Housekeeping", "Room supplies and amenities"),
                    ("Food", "Food ingredients and supplies"),
                    ("Amenities", "Guest amenities and toiletries"),
                    ("Maintenance", "Maintenance supplies and tools")
                ]
            )

        # Suppliers
        if cursor.execute("SELECT COUNT(*) FROM supplier").fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO supplier(name, contact_name, phone, email, notes) VALUES (?,?,?,?,?)",
                [
                    ("Metro Foodservice", "Anna Smith", "+1-555-0100", "orders@metro.com", "Primary food supplier"),
                    ("Beverage Distributors", "John Doe", "+1-555-0101", "john@bevdist.com", "Beverage specialist"),
                    ("Hotel Supplies Inc", "Maria Garcia", "+1-555-0102", "mgarcia@hotelsupplies.com",
                     "All hotel amenities")
                ]
            )

        # Locations
        if cursor.execute("SELECT COUNT(*) FROM location").fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO location(name, type, notes) VALUES (?,?,?)",
                [
                    ("Main Store", "Storage", "Primary storage area"),
                    ("Kitchen", "Kitchen", "Kitchen storage"),
                    ("Bar", "Bar", "Bar storage"),
                    ("Housekeeping", "Storage", "Housekeeping supplies"),
                    ("Maintenance", "Storage", "Maintenance supplies")
                ]
            )

        # Sample items
        if cursor.execute("SELECT COUNT(*) FROM item").fetchone()[0] == 0:
            # Get category and supplier IDs
            bev_cat = cursor.execute("SELECT id FROM category WHERE name='Beverages'").fetchone()
            food_cat = cursor.execute("SELECT id FROM category WHERE name='Food'").fetchone()
            amen_cat = cursor.execute("SELECT id FROM category WHERE name='Amenities'").fetchone()

            metro_sup = cursor.execute("SELECT id FROM supplier WHERE name='Metro Foodservice'").fetchone()
            bev_sup = cursor.execute("SELECT id FROM supplier WHERE name='Beverage Distributors'").fetchone()

            cursor.executemany(
                """INSERT INTO item(sku, name, category_id, supplier_id, uom, cost_price, sell_price, reorder_point,
                                    reorder_qty)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    ("BEV-001", "Coke 330ml Can", bev_cat[0], bev_sup[0], "can", 0.40, 2.50, 120, 240),
                    ("BEV-002", "Mineral Water 500ml", bev_cat[0], bev_sup[0], "bottle", 0.25, 1.50, 100, 200),
                    ("FOOD-001", "Coffee Beans 1kg", food_cat[0], metro_sup[0], "bag", 8.50, 0, 10, 20),
                    ("AMEN-001", "Shampoo 200ml", amen_cat[0], None, "bottle", 1.20, 0, 50, 100)
                ]
            )


# ------------------------------
# Utility Functions
# ------------------------------
class Utilities:
    @staticmethod
    def get_current_timestamp() -> str:
        return datetime.utcnow().isoformat(timespec="seconds")

    @staticmethod
    def format_currency(amount: float) -> str:
        return f"${amount:.2f}"

    @staticmethod
    def validate_email(email: str) -> bool:
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))

    @staticmethod
    def export_to_csv(data: List[List[Any]], headers: List[str], filename: str) -> bool:
        try:
            with open(filename, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(headers)
                writer.writerows(data)
            return True
        except Exception as e:
            print(f"Export failed: {e}")
            return False


# ------------------------------
# Enhanced Table Widget
# ------------------------------
class EnhancedTableWidget(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.setSortingEnabled(True)

        # Styling
        self.setStyleSheet("""
            QTableWidget {
                gridline-color: #d0d0d0;
                background-color: white;
            }
            QTableWidget::item {
                padding: 5px;
            }
            QTableWidget::item:selected {
                background-color: #0078d4;
                color: white;
            }
        """)

    def populate_from_query(self, sql: str, params: tuple = (), columns: List[str] = None):
        """Populate table from SQL query"""
        db = DatabaseManager()
        rows = db.execute_query(sql, params)

        if not rows and columns:
            self.setColumnCount(len(columns))
            self.setHorizontalHeaderLabels(columns)
            self.setRowCount(0)
            return

        if not rows:
            return

        if columns is None:
            columns = list(rows[0].keys())

        self.setColumnCount(len(columns))
        self.setHorizontalHeaderLabels(columns)
        self.setRowCount(len(rows))

        for row_idx, row in enumerate(rows):
            for col_idx, col_name in enumerate(columns):
                value = row[col_name] if col_name in row.keys() else ""
                item = QTableWidgetItem("" if value is None else str(value))

                # Make non-editable but selectable
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

                # Right-align numeric columns
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

                self.setItem(row_idx, col_idx, item)

        self.resizeColumnsToContents()
        header = self.horizontalHeader()
        header.setStretchLastSection(True)


# ------------------------------
# System Dashboard
# ------------------------------
class DashboardTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = DatabaseManager()
        self.setup_ui()
        self.refresh_data()

        # Auto-refresh every 30 seconds
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(30000)

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Header with KPIs
        header_layout = QHBoxLayout()

        # KPI Cards
        self.kpi_frame = QFrame()
        self.kpi_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        kpi_layout = QGridLayout(self.kpi_frame)

        self.kpi_items = QLabel("0")
        self.kpi_low_stock = QLabel("0")
        self.kpi_today_movements = QLabel("0")
        self.kpi_total_value = QLabel("$0.00")

        kpi_layout.addWidget(QLabel("<b>Active Items</b>"), 0, 0)
        kpi_layout.addWidget(self.kpi_items, 1, 0)
        kpi_layout.addWidget(QLabel("<b>Low Stock Items</b>"), 0, 1)
        kpi_layout.addWidget(self.kpi_low_stock, 1, 1)
        kpi_layout.addWidget(QLabel("<b>Today's Movements</b>"), 0, 2)
        kpi_layout.addWidget(self.kpi_today_movements, 1, 2)
        kpi_layout.addWidget(QLabel("<b>Total Inventory Value</b>"), 0, 3)
        kpi_layout.addWidget(self.kpi_total_value, 1, 3)

        header_layout.addWidget(self.kpi_frame)
        header_layout.addStretch()

        # Refresh button
        btn_refresh = QPushButton("Refresh")
        btn_refresh.clicked.connect(self.refresh_data)
        header_layout.addWidget(btn_refresh)

        layout.addLayout(header_layout)

        # Splitter for two panels
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Low stock panel
        low_stock_group = QGroupBox("Low Stock Alert")
        low_stock_layout = QVBoxLayout(low_stock_group)
        self.low_stock_table = EnhancedTableWidget()
        low_stock_layout.addWidget(self.low_stock_table)
        splitter.addWidget(low_stock_group)

        # Recent movements panel
        movements_group = QGroupBox("Recent Movements")
        movements_layout = QVBoxLayout(movements_group)
        self.movements_table = EnhancedTableWidget()
        movements_layout.addWidget(self.movements_table)
        splitter.addWidget(movements_group)

        splitter.setSizes([400, 600])
        layout.addWidget(splitter)

    def refresh_data(self):
        try:
            self.update_kpis()
            self.update_low_stock()
            self.update_recent_movements()
        except Exception as e:
            QMessageBox.warning(self, "Refresh Error", f"Failed to refresh data: {str(e)}")

    def update_kpis(self):
        """Update Key Performance Indicators"""
        # Active items count
        result = self.db.execute_query("SELECT COUNT(*) as count FROM item WHERE is_active=1")
        self.kpi_items.setText(str(result[0]['count']))

        # Low stock items (below reorder point)
        result = self.db.execute_query("""
                                       SELECT COUNT(*) as count
                                       FROM (
                                           SELECT i.id, SUM (
                                           CASE
                                           WHEN m.to_location_id IS NOT NULL THEN m.qty
                                           WHEN m.from_location_id IS NOT NULL THEN -m.qty
                                           ELSE 0
                                           END
                                           ) as stock
                                           FROM item i
                                           LEFT JOIN movement m ON i.id = m.item_id
                                           WHERE i.is_active=1
                                           GROUP BY i.id
                                           HAVING stock < i.reorder_point
                                           )
                                       """)
        self.kpi_low_stock.setText(str(result[0]['count']))

        # Today's movements
        result = self.db.execute_query(
            "SELECT COUNT(*) as count FROM movement WHERE DATE(ts) = DATE('now')"
        )
        self.kpi_today_movements.setText(str(result[0]['count']))

        # Total inventory value (simplified calculation)
        result = self.db.execute_query("""
                                       SELECT SUM(stock * cost_price) as total_value
                                       FROM (SELECT i.id,
                                                    i.cost_price,
                                                    SUM(
                                                            CASE
                                                                WHEN m.to_location_id IS NOT NULL THEN m.qty
                                                                WHEN m.from_location_id IS NOT NULL THEN -m.qty
                                                                ELSE 0
                                                                END
                                                    ) as stock
                                             FROM item i
                                                      LEFT JOIN movement m ON i.id = m.item_id
                                             WHERE i.is_active = 1
                                             GROUP BY i.id)
                                       WHERE stock > 0
                                       """)
        total_value = result[0]['total_value'] or 0
        self.kpi_total_value.setText(Utilities.format_currency(total_value))

    def update_low_stock(self):
        """Update low stock items table"""
        sql = """
              SELECT i.sku, \
                     i.name, \
                     c.name      as category,
                     ROUND(SUM(
                                   CASE
                                       WHEN m.to_location_id IS NOT NULL THEN m.qty
                                       WHEN m.from_location_id IS NOT NULL THEN -m.qty
                                       ELSE 0
                                       END
                           ), 2) as current_stock,
                     i.reorder_point
              FROM item i
                       LEFT JOIN movement m ON i.id = m.item_id
                       LEFT JOIN category c ON i.category_id = c.id
              WHERE i.is_active = 1
              GROUP BY i.id, i.sku, i.name, c.name, i.reorder_point
              HAVING current_stock < i.reorder_point
              ORDER BY (current_stock - i.reorder_point) ASC \
              """
        self.low_stock_table.populate_from_query(sql, columns=["SKU", "Item Name", "Category", "Current Stock",
                                                               "Reorder Point"])

    def update_recent_movements(self):
        """Update recent movements table"""
        sql = """
              SELECT m.ts as timestamp, i.sku, i.name as item_name, 
               l_from.name as from_location, l_to.name as to_location,
               m.qty as quantity, m.type as movement_type, m.ref as reference
              FROM movement m
                  JOIN item i \
              ON m.item_id = i.id
                  LEFT JOIN location l_from ON m.from_location_id = l_from.id
                  LEFT JOIN location l_to ON m.to_location_id = l_to.id
              ORDER BY m.ts DESC
                  LIMIT 50 \
              """
        self.movements_table.populate_from_query(sql, columns=[
            "Timestamp", "SKU", "Item", "From", "To", "Qty", "Type", "Reference"
        ])


# ------------------------------
# Enhanced Items Management
# ------------------------------
class ItemsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = DatabaseManager()
        self.setup_ui()
        self.load_reference_data()
        self.refresh_table()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Control panel
        control_layout = QHBoxLayout()

        # Search
        control_layout.addWidget(QLabel("Search:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by SKU, name...")
        self.search_input.textChanged.connect(self.refresh_table)
        control_layout.addWidget(self.search_input)

        # Filter by category
        control_layout.addWidget(QLabel("Category:"))
        self.category_filter = QComboBox()
        self.category_filter.currentIndexChanged.connect(self.refresh_table)
        control_layout.addWidget(self.category_filter)

        # Active filter
        self.active_only = QCheckBox("Active Only")
        self.active_only.setChecked(True)
        self.active_only.stateChanged.connect(self.refresh_table)
        control_layout.addWidget(self.active_only)

        control_layout.addStretch()

        # Buttons
        self.btn_add = QPushButton("Add Item")
        self.btn_add.clicked.connect(self.show_add_dialog)
        self.btn_edit = QPushButton("Edit Item")
        self.btn_edit.clicked.connect(self.edit_item)
        self.btn_toggle = QPushButton("Toggle Active")
        self.btn_toggle.clicked.connect(self.toggle_active)

        control_layout.addWidget(self.btn_add)
        control_layout.addWidget(self.btn_edit)
        control_layout.addWidget(self.btn_toggle)

        layout.addLayout(control_layout)

        # Items table
        self.items_table = EnhancedTableWidget()
        self.items_table.doubleClicked.connect(self.edit_item)
        layout.addWidget(self.items_table)

        # Status
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)

    def load_reference_data(self):
        """Load categories for filter"""
        self.category_filter.clear()
        self.category_filter.addItem("All Categories", None)

        categories = self.db.execute_query("SELECT id, name FROM category ORDER BY name")
        for cat in categories:
            self.category_filter.addItem(cat['name'], cat['id'])

    def refresh_table(self):
        """Refresh items table with filters"""
        try:
            search_text = self.search_input.text().strip()
            category_id = self.category_filter.currentData()
            active_only = self.active_only.isChecked()

            sql = """
                  SELECT i.id, \
                         i.sku, \
                         i.name, \
                         c.name                                             as category, \
                         s.name                                             as supplier,
                         i.uom, \
                         i.cost_price, \
                         i.sell_price, \
                         i.reorder_point, \
                         i.reorder_qty,
                         CASE WHEN i.is_active = 1 THEN 'Yes' ELSE 'No' END as active
                  FROM item i
                           LEFT JOIN category c ON i.category_id = c.id
                           LEFT JOIN supplier s ON i.supplier_id = s.id
                  WHERE 1 = 1 \
                  """

            params = []

            if search_text:
                sql += " AND (i.sku LIKE ? OR i.name LIKE ?)"
                params.extend([f"%{search_text}%", f"%{search_text}%"])

            if category_id is not None:
                sql += " AND i.category_id = ?"
                params.append(category_id)

            if active_only:
                sql += " AND i.is_active = 1"

            sql += " ORDER BY i.name"

            self.items_table.populate_from_query(sql, tuple(params), [
                "ID", "SKU", "Name", "Category", "Supplier", "UOM",
                "Cost Price", "Sell Price", "Reorder Point", "Reorder Qty", "Active"
            ])

            self.status_label.setText(f"Displaying {self.items_table.rowCount()} items")

        except Exception as e:
            self.status_label.setText(f"Error: {str(e)}")
            QMessageBox.warning(self, "Refresh Error", f"Failed to load items: {str(e)}")

    def show_add_dialog(self):
        """Show add item dialog"""
        dialog = ItemDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh_table()
            self.parent().refresh_all()

    def edit_item(self):
        """Edit selected item"""
        current_row = self.items_table.currentRow()
        if current_row < 0:
            QMessageBox.information(self, "Select Item", "Please select an item to edit")
            return

        item_id = int(self.items_table.item(current_row, 0).text())
        dialog = ItemDialog(self, item_id)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh_table()
            self.parent().refresh_all()

    def toggle_active(self):
        """Toggle active status of selected item"""
        current_row = self.items_table.currentRow()
        if current_row < 0:
            QMessageBox.information(self, "Select Item", "Please select an item")
            return

        item_id = int(self.items_table.item(current_row, 0).text())
        current_active = self.items_table.item(current_row, 10).text() == "Yes"

        try:
            self.db.execute_command(
                "UPDATE item SET is_active = ?, updated_at = ? WHERE id = ?",
                (0 if current_active else 1, Utilities.get_current_timestamp(), item_id)
            )
            self.refresh_table()
            self.parent().refresh_all()
        except Exception as e:
            QMessageBox.warning(self, "Update Error", f"Failed to update item: {str(e)}")


# ------------------------------
# Item Dialog (Add/Edit)
# ------------------------------
class ItemDialog(QDialog):
    def __init__(self, parent=None, item_id: Optional[int] = None):
        super().__init__(parent)
        self.db = DatabaseManager()
        self.item_id = item_id
        self.is_edit = item_id is not None

        self.setWindowTitle("Edit Item" if self.is_edit else "Add New Item")
        self.setModal(True)
        self.setup_ui()

        if self.is_edit:
            self.load_item_data()

    def setup_ui(self):
        layout = QFormLayout(self)

        # SKU
        self.sku_input = QLineEdit()
        self.sku_input.setPlaceholderText("Unique SKU identifier")
        layout.addRow("SKU *:", self.sku_input)

        # Name
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Item name")
        layout.addRow("Name *:", self.name_input)

        # Category
        self.category_combo = QComboBox()
        self.load_categories()
        layout.addRow("Category *:", self.category_combo)

        # Supplier
        self.supplier_combo = QComboBox()
        self.load_suppliers()
        layout.addRow("Supplier:", self.supplier_combo)

        # UOM
        self.uom_input = QLineEdit()
        self.uom_input.setText("unit")
        self.uom_input.setPlaceholderText("Unit of measure")
        layout.addRow("UOM *:", self.uom_input)

        # Prices
        price_layout = QHBoxLayout()
        self.cost_price = QDoubleSpinBox()
        self.cost_price.setMaximum(999999.99)
        self.cost_price.setDecimals(2)
        self.cost_price.setPrefix("$ ")
        price_layout.addWidget(QLabel("Cost:"))
        price_layout.addWidget(self.cost_price)

        self.sell_price = QDoubleSpinBox()
        self.sell_price.setMaximum(999999.99)
        self.sell_price.setDecimals(2)
        self.sell_price.setPrefix("$ ")
        price_layout.addWidget(QLabel("Sell:"))
        price_layout.addWidget(self.sell_price)

        layout.addRow("Prices:", price_layout)

        # Reorder settings
        reorder_layout = QHBoxLayout()
        self.reorder_point = QDoubleSpinBox()
        self.reorder_point.setMaximum(999999)
        self.reorder_point.setDecimals(2)
        reorder_layout.addWidget(QLabel("Reorder Point:"))
        reorder_layout.addWidget(self.reorder_point)

        self.reorder_qty = QDoubleSpinBox()
        self.reorder_qty.setMaximum(999999)
        self.reorder_qty.setDecimals(2)
        reorder_layout.addWidget(QLabel("Reorder Qty:"))
        reorder_layout.addWidget(self.reorder_qty)

        layout.addRow("Reorder Settings:", reorder_layout)

        # Active checkbox
        self.active_check = QCheckBox("Item is active")
        self.active_check.setChecked(True)
        layout.addRow("Status:", self.active_check)

        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.save_item)
        button_box.rejected.connect(self.reject)
        layout.addRow(button_box)

    def load_categories(self):
        """Load categories into combo box"""
        self.category_combo.clear()
        categories = self.db.execute_query("SELECT id, name FROM category ORDER BY name")
        for cat in categories:
            self.category_combo.addItem(cat['name'], cat['id'])

    def load_suppliers(self):
        """Load suppliers into combo box"""
        self.supplier_combo.clear()
        self.supplier_combo.addItem("— No Supplier —", None)
        suppliers = self.db.execute_query("SELECT id, name FROM supplier ORDER BY name")
        for sup in suppliers:
            self.supplier_combo.addItem(sup['name'], sup['id'])

    def load_item_data(self):
        """Load item data for editing"""
        if not self.item_id:
            return

        try:
            result = self.db.execute_query(
                "SELECT * FROM item WHERE id = ?", (self.item_id,)
            )
            if not result:
                QMessageBox.warning(self, "Error", "Item not found")
                self.reject()
                return

            item = result[0]
            self.sku_input.setText(item['sku'])
            self.name_input.setText(item['name'])

            # Set category
            index = self.category_combo.findData(item['category_id'])
            if index >= 0:
                self.category_combo.setCurrentIndex(index)

            # Set supplier
            if item['supplier_id']:
                index = self.supplier_combo.findData(item['supplier_id'])
                if index >= 0:
                    self.supplier_combo.setCurrentIndex(index)

            self.uom_input.setText(item['uom'])
            self.cost_price.setValue(item['cost_price'])
            self.sell_price.setValue(item['sell_price'] or 0)
            self.reorder_point.setValue(item['reorder_point'])
            self.reorder_qty.setValue(item['reorder_qty'])
            self.active_check.setChecked(bool(item['is_active']))

        except Exception as e:
            QMessageBox.warning(self, "Load Error", f"Failed to load item: {str(e)}")
            self.reject()

    def save_item(self):
        """Save item data"""
        try:
            sku = self.sku_input.text().strip()
            name = self.name_input.text().strip()
            uom = self.uom_input.text().strip()

            if not sku or not name or not uom:
                QMessageBox.warning(self, "Validation Error", "SKU, Name, and UOM are required")
                return

            category_id = self.category_combo.currentData()
            supplier_id = self.supplier_combo.currentData()
            cost_price = self.cost_price.value()
            sell_price = self.sell_price.value() if self.sell_price.value() > 0 else None
            reorder_point = self.reorder_point.value()
            reorder_qty = self.reorder_qty.value()
            is_active = 1 if self.active_check.isChecked() else 0

            if self.is_edit:
                # Update existing item
                self.db.execute_command("""
                                        UPDATE item
                                        SET sku=?,
                                            name=?,
                                            category_id=?,
                                            supplier_id=?,
                                            uom=?,
                                            cost_price=?,
                                            sell_price=?,
                                            reorder_point=?,
                                            reorder_qty=?,
                                            is_active=?,
                                            updated_at=?
                                        WHERE id = ?
                                        """, (sku, name, category_id, supplier_id, uom, cost_price, sell_price,
                                              reorder_point, reorder_qty, is_active, Utilities.get_current_timestamp(),
                                              self.item_id))
            else:
                # Insert new item
                self.db.execute_command("""
                                        INSERT INTO item (sku, name, category_id, supplier_id, uom, cost_price,
                                                          sell_price, reorder_point, reorder_qty, is_active)
                                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                        """, (sku, name, category_id, supplier_id, uom, cost_price, sell_price,
                                              reorder_point, reorder_qty, is_active))

            self.accept()

        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Duplicate SKU", "An item with this SKU already exists")
        except Exception as e:
            QMessageBox.warning(self, "Save Error", f"Failed to save item: {str(e)}")


# ------------------------------
# Enhanced Movement Tab
# ------------------------------
class MovementTab(QWidget):
    def __init__(self, movement_type: str, parent=None):
        super().__init__(parent)
        self.movement_type = movement_type  # 'RECEIVE' or 'ISSUE'
        self.db = DatabaseManager()
        self.setup_ui()
        self.load_reference_data()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Header
        title = "Receive Items" if self.movement_type == "RECEIVE" else "Issue Items"
        header = QLabel(f"<h2>{title}</h2>")
        layout.addWidget(header)

        # Form
        form_group = QGroupBox("Movement Details")
        form_layout = QFormLayout(form_group)

        # Item selection
        self.item_combo = QComboBox()
        self.item_combo.currentIndexChanged.connect(self.on_item_changed)
        form_layout.addRow("Item *:", self.item_combo)

        # Location
        if self.movement_type == "RECEIVE":
            self.location_combo = QComboBox()
            form_layout.addRow("To Location *:", self.location_combo)
        else:
            self.location_combo = QComboBox()
            form_layout.addRow("From Location *:", self.location_combo)

        # Quantity
        self.quantity = QDoubleSpinBox()
        self.quantity.setMaximum(999999)
        self.quantity.setDecimals(2)
        self.quantity.setValue(1)
        form_layout.addRow("Quantity *:", self.quantity)

        # Cost (for receiving)
        if self.movement_type == "RECEIVE":
            self.cost_input = QDoubleSpinBox()
            self.cost_input.setMaximum(999999.99)
            self.cost_input.setDecimals(2)
            self.cost_input.setPrefix("$ ")
            form_layout.addRow("Unit Cost:", self.cost_input)

        # Reference
        self.reference = QLineEdit()
        self.reference.setPlaceholderText("PO number, requisition, etc.")
        form_layout.addRow("Reference:", self.reference)

        # Notes
        self.notes = QTextEdit()
        self.notes.setMaximumHeight(80)
        self.notes.setPlaceholderText("Additional notes...")
        form_layout.addRow("Notes:", self.notes)

        # Current stock info
        self.stock_info = QLabel("Select an item to see current stock levels")
        form_layout.addRow("Current Stock:", self.stock_info)

        layout.addWidget(form_group)

        # Buttons
        button_layout = QHBoxLayout()

        btn_post = QPushButton(f"Post {self.movement_type.title()}")
        btn_post.clicked.connect(self.post_movement)
        btn_post.setStyleSheet("QPushButton { background-color: #0078d4; color: white; }")

        btn_clear = QPushButton("Clear Form")
        btn_clear.clicked.connect(self.clear_form)

        button_layout.addWidget(btn_post)
        button_layout.addWidget(btn_clear)
        button_layout.addStretch()

        layout.addLayout(button_layout)

        # Recent movements
        recent_group = QGroupBox("Recent Movements")
        recent_layout = QVBoxLayout