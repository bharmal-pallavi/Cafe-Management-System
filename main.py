
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from datetime import datetime
import os
import hashlib 
import secrets 
import hmac

# ================= ADMIN PASSWORD SECURITY =================

ADMIN_USERNAME = "admin"

ADMIN_SALT = bytes.fromhex(
    "68b1de687e3158d867097f0d1dfafba1"
)

ADMIN_PASSWORD_HASH = bytes.fromhex(
    "ae183b3d13e3bfd0e9ba7a245958e2765ad8f7d20a921ba3cd484fa5be65d7d0"
)


def verify_admin_password(password):
    entered_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        ADMIN_SALT,
        600000
    )

    return hmac.compare_digest(
        entered_hash,
        ADMIN_PASSWORD_HASH
    )

# ================= DATABASE CONNECTION =================


def connect_db():
    try:
        con = mysql.connector.connect(
            host="127.0.0.1",
            port=3306,
            user="root",
            password=".......",
            database="cafe_management",
            connection_timeout=5,
            use_pure=True
        )
        return con

    except Exception as e:
        print("Database connection error:", e, flush=True)
        return None




# ================= COLORS =================


NAVY = "#FFFFFF"
COFFEE = "#FFFFFF"
COFFEE_DARK = "#E8F5EC"
BG = "#F3F7F4"
WHITE = "#FFFFFF"
GREEN = "#218838"
BLUE = "#2471A3"
RED = "#C0392B"
TEXT = "#263238"
MUTED = "#64748B"




# ================= GLOBAL VARIABLES =================

root = None
cart = []

menu_table = None
customer_name_entry = None
phone_entry = None
quantity_entry = None
payment_combo = None
cart_table = None
total_label = None
bottom = None
sales_value = None
orders_value = None
customers_value = None


# ================= LOAD DASHBOARD =================


def load_dashboard():
    """Refresh all four dashboard cards from database."""

    global orders_value, units_value, gross_value, net_value

    con = connect_db()
    if con is None:
        return

    cur = None

    try:
        cur = con.cursor()

        # 1. Total Orders
        cur.execute("""
            SELECT COUNT(*)
            FROM orders
        """)
        total_orders = cur.fetchone()[0] or 0

        # 2. Total Units
        cur.execute("""
            SELECT COALESCE(SUM(quantity), 0)
            FROM order_details
        """)
        total_units = cur.fetchone()[0] or 0

        # 3. Gross Sales
        cur.execute("""
            SELECT COALESCE(SUM(subtotal), 0)
            FROM order_details
        """)
        gross_sales = float(cur.fetchone()[0] or 0)

        # 4. Net Sales
        cur.execute("""
            SELECT COALESCE(SUM(total_amount), 0)
            FROM orders
        """)
        net_sales = float(cur.fetchone()[0] or 0)

        # Update dashboard cards
        orders_value.config(text=str(total_orders))
        units_value.config(text=str(total_units))
        gross_value.config(text=f"₹{gross_sales:.2f}")
        net_value.config(text=f"₹{net_sales:.2f}")

    except mysql.connector.Error as e:
        messagebox.showerror("Dashboard Error", str(e))

    finally:
        if cur is not None:
            cur.close()
        con.close()



# ================= BUTTON =================


def make_button(parent, text, command, color=GREEN):
    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=color,
        fg=WHITE,
        activebackground="#198754",
        activeforeground=WHITE,
        font=("Arial", 10, "bold"),
        relief="flat",
        padx=14,
        pady=9,
        cursor="hand2",
        bd=0
    )



# ================= SECTION =================

def section(parent, title):
    frame = tk.LabelFrame(
        parent,
        text=title,
        bg=WHITE,
        fg=NAVY,
        font=("Arial", 12, "bold"),
        padx=10,
        pady=10
    )
    return frame


# ================= LOAD MENU =================

def load_menu():
    print("LOAD MENU STARTED")

    try:
        for row in menu_table.get_children():
            menu_table.delete(row)

        print("MENU TABLE CLEARED")
        print("CONNECTING TO DATABASE")

        con = connect_db()

        if con is None:
            print("DATABASE CONNECTION FAILED")
            return

        print("DATABASE CONNECTED")

        cur = con.cursor()

        cur.execute(
            "SELECT item_id, item_name, category, price "
            "FROM menu ORDER BY item_id"
        )

        rows = cur.fetchall()
        print("MENU ROWS:", len(rows))

        for row in rows:
            menu_table.insert("", "end", values=row)

        print("MENU LOADED SUCCESSFULLY")

        cur.close()
        con.close()

    except Exception as e:
        print("LOAD MENU ERROR:", repr(e))
        messagebox.showerror(
            "Load Menu Error",
            str(e)
        )


# ================= MENU FORM =================

def open_menu_form(mode, values=None):
    form = tk.Toplevel(root)
    form.title(mode + " Menu Item")
    form.geometry("380x330")
    form.configure(bg=WHITE)
    form.resizable(False, False)
    form.transient(root)
    form.grab_set()

    tk.Label(
        form, text=mode + " Menu Item",
        font=("Arial", 17, "bold"),
        bg=WHITE, fg=NAVY
    ).pack(pady=15)

    fields = {}

    for label_text in ("Item Name", "Category", "Price"):
        tk.Label(
            form, text=label_text,
            bg=WHITE, fg=TEXT,
            font=("Arial", 10)
        ).pack(anchor="w", padx=35, pady=(5, 0))

        entry = tk.Entry(form, font=("Arial", 11))
        entry.pack(fill="x", padx=35, pady=4)
        fields[label_text] = entry

    if values:
        fields["Item Name"].insert(0, values[1])
        fields["Category"].insert(0, values[2])
        fields["Price"].insert(0, values[3])

    def save_item():
        name = fields["Item Name"].get().strip()
        category = fields["Category"].get().strip()
        price_text = fields["Price"].get().strip()

        if not name or not category or not price_text:
            messagebox.showwarning(
                "Validation", "Please fill all fields.", parent=form
            )
            return

        try:
            price = float(price_text)
            if price <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning(
                "Validation", "Enter a valid price greater than zero.",
                parent=form
            )
            return

        con = connect_db()
        if con is None:
            return

        try:
            cur = con.cursor()

            if mode == "Add":
                cur.execute(
                    "INSERT INTO menu (item_name, category, price) "
                    "VALUES (%s, %s, %s)",
                    (name, category, price)
                )
            else:
                cur.execute(
                    "UPDATE menu SET item_name=%s, category=%s, price=%s "
                    "WHERE item_id=%s",
                    (name, category, price, values[0])
                )

            con.commit()
            messagebox.showinfo(
                "Success", "Menu item saved successfully.", parent=form
            )
            form.destroy()
            load_menu()

        except mysql.connector.Error as e:
            messagebox.showerror("Database Error", str(e), parent=form)

        finally:
            con.close()

    make_button(form, "Save", save_item, GREEN).pack(pady=15)


# ================= ADD MENU ITEM =================

def add_menu_item():
    open_menu_form("Add")


# ================= UPDATE MENU ITEM =================

def update_menu_item():
    selected = menu_table.selection()

    if not selected:
        messagebox.showwarning(
            "Select Item", "Please select a menu item first."
        )
        return

    values = menu_table.item(selected[0], "values")
    open_menu_form("Update", values)


# ================= DELETE MENU ITEM =================

def delete_menu_item():
    selected = menu_table.selection()

    if not selected:
        messagebox.showwarning(
            "Select Item", "Please select a menu item first."
        )
        return

    values = menu_table.item(selected[0], "values")

    if not messagebox.askyesno(
        "Confirm Delete",
        f"Delete menu item '{values[1]}'?"
    ):
        return

    con = connect_db()
    if con is None:
        return

    try:
        cur = con.cursor()
        cur.execute(
            "DELETE FROM menu WHERE item_id=%s",
            (values[0],)
        )
        con.commit()
        messagebox.showinfo("Success", "Menu item deleted.")
        load_menu()

    except mysql.connector.Error as e:
        messagebox.showerror(
            "Delete Error",
            "Item delete करता आला नाही. तो आधीच्या order मध्ये वापरला "
            "असेल तर database त्याला delete करण्यास नकार देऊ शकतो.\n\n"
            + str(e)
        )

    finally:
        con.close()


# ================= ADD TO CART =================

def add_to_cart():
    selected = menu_table.selection()

    if not selected:
        messagebox.showwarning(
            "Select Item", "Please select a menu item."
        )
        return

    try:
        quantity = int(quantity_entry.get().strip())
        if quantity <= 0:
            raise ValueError
    except ValueError:
        messagebox.showwarning(
            "Invalid Quantity", "Enter a quantity greater than zero."
        )
        return

    values = menu_table.item(selected[0], "values")

    item_id = int(values[0])
    item_name = values[1]
    price = float(values[3])

    for item in cart:
        if item["item_id"] == item_id:
            item["quantity"] += quantity
            item["subtotal"] = item["quantity"] * item["price"]
            refresh_cart()
            return

    cart.append({
        "item_id": item_id,
        "item_name": item_name,
        "price": price,
        "quantity": quantity,
        "subtotal": price * quantity
    })

    refresh_cart()


# ================= REFRESH CART =================

def refresh_cart():
    for row in cart_table.get_children():
        cart_table.delete(row)

    total = 0

    for item in cart:
        cart_table.insert(
            "", "end",
            values=(
                item["item_id"],
                item["item_name"],
                item["quantity"],
                f"{item['price']:.2f}",
                f"{item['subtotal']:.2f}"
            )
        )
        total += item["subtotal"]

    total_label.config(text=f"Total: ₹{total:.2f}")


# ================= REMOVE CART ITEM =================

def remove_cart_item():
    selected = cart_table.selection()

    if not selected:
        messagebox.showwarning(
            "Select Item", "Select a cart item to remove."
        )
        return

    values = cart_table.item(selected[0], "values")
    item_id = int(values[0])

    for item in cart:
        if item["item_id"] == item_id:
            cart.remove(item)
            break

    refresh_cart()


# ================= CLEAR CART =================

def clear_cart():
    if not cart:
        return

    if messagebox.askyesno("Clear Cart", "Remove all items from cart?"):
        cart.clear()
        refresh_cart()


# ================= SAVE ORDER =================


def save_order(payment_method):
    if not cart:
        messagebox.showwarning(
            "Empty Cart", "Please add items to cart."
        )
        return None

    customer_name = customer_name_entry.get().strip()
    phone = phone_entry.get().strip()

    if not customer_name:
        messagebox.showwarning(
            "Customer", "Please enter customer name."
        )
        return None

    if not phone.isdigit() or len(phone) != 10:
        messagebox.showwarning(
            "Phone", "Enter a valid 10-digit mobile number."
        )
        return None

    total = sum(item["subtotal"] for item in cart)

    # Combine quantities if the same item appears more than once
    required_stock = {}
    for item in cart:
        item_id = int(item["item_id"])
        required_stock[item_id] = (
            required_stock.get(item_id, 0)
            + int(item["quantity"])
        )

    con = connect_db()
    if con is None:
        return None

    try:
        cur = con.cursor()

        # Start a transaction
        con.start_transaction()

        # Check and lock stock rows before creating the order
        for item_id, needed in required_stock.items():
            cur.execute(
                "SELECT quantity FROM stock "
                "WHERE item_id = %s FOR UPDATE",
                (item_id,)
            )
            stock_row = cur.fetchone()

            if stock_row is None:
                con.rollback()
                messagebox.showwarning(
                    "Stock Missing",
                    f"Stock record missing for Item ID {item_id}. "
                    "Please add stock first."
                )
                return None

            available = int(stock_row[0])

            if available < needed:
                con.rollback()
                messagebox.showwarning(
                    "Insufficient Stock",
                    f"Item ID: {item_id}\n"
                    f"Available: {available}\n"
                    f"Required: {needed}\n\n"
                    "Please reduce the order quantity or add stock."
                )
                return None

        # Save customer
        cur.execute(
            "INSERT INTO customers (customer_name, phone) "
            "VALUES (%s, %s)",
            (customer_name, phone)
        )
        customer_id = cur.lastrowid

        # Save order
        cur.execute(
            "INSERT INTO orders "
            "(customer_id, order_date, total_amount, payment_method) "
            "VALUES (%s, NOW(), %s, %s)",
            (customer_id, total, payment_method)
        )
        order_id = cur.lastrowid

        # Save order details
        for item in cart:
            cur.execute(
                "INSERT INTO order_details "
                "(order_id, item_id, quantity, price, subtotal) "
                "VALUES (%s, %s, %s, %s, %s)",
                (
                    order_id,
                    item["item_id"],
                    item["quantity"],
                    item["price"],
                    item["subtotal"]
                )
            )

        # Deduct ordered quantities from stock
        for item_id, needed in required_stock.items():
            cur.execute(
                "UPDATE stock "
                "SET quantity = quantity - %s "
                "WHERE item_id = %s",
                (needed, item_id)
            )

        # Save order history
        cur.execute(
            "INSERT INTO order_history (order_id, note) "
            "VALUES (%s, %s)",
            (order_id, "Order created; stock deducted")
        )

        con.commit()
        return order_id

    except mysql.connector.Error as e:
        con.rollback()
        messagebox.showerror("Order Error", str(e))
        return None

    finally:
        con.close()


# ================= GENERATE BILL =================


def generate_bill():
    if not cart:
        messagebox.showwarning(
            "Empty Cart",
            "Please add items to cart."
        )
        return

    payment_method = payment_combo.get().strip()

    if not payment_method:
        messagebox.showwarning(
            "Payment",
            "Please select a payment method."
        )
        return

    order_id = save_order(payment_method)

    if order_id is None:
        return

    customer_name = customer_name_entry.get().strip()
    phone = phone_entry.get().strip()

    bill = []
    bill.append("=" * 42)
    bill.append("             CAFE BILL")
    bill.append("=" * 42)
    bill.append(f"Order ID: {order_id}")
    bill.append(
        f"Date: {datetime.now().strftime('%d-%m-%Y %I:%M %p')}"
    )
    bill.append(f"Customer: {customer_name}")
    bill.append(f"Mobile: {phone}")
    bill.append(f"Payment: {payment_method}")
    bill.append("-" * 42)
    bill.append(f"{'Item':<16}{'Qty':>5}{'Price':>9}{'Total':>10}")
    bill.append("-" * 42)

    for item in cart:
        bill.append(
            f"{item['item_name'][:16]:<16}"
            f"{item['quantity']:>5}"
            f"{item['price']:>9.2f}"
            f"{item['subtotal']:>10.2f}"
        )

    total = sum(item["subtotal"] for item in cart)

    bill.append("-" * 42)
    bill.append(f"TOTAL: ₹{total:.2f}")
    bill.append("=" * 42)
    bill.append("        Thank you! Visit Again!")
    bill.append("=" * 42)

    bill_window = tk.Toplevel(root)
    bill_window.title(f"Bill - Order {order_id}")
    bill_window.geometry("500x600")
    bill_window.configure(bg=WHITE)

    tk.Label(
        bill_window,
        text="Order Bill",
        font=("Arial", 18, "bold"),
        bg=WHITE,
        fg=NAVY
    ).pack(pady=10)

    bill_text = tk.Text(
        bill_window,
        font=("Courier New", 11),
        width=48,
        height=25
    )
    bill_text.pack(
        padx=15, pady=10, fill="both", expand=True
    )
    bill_text.insert("1.0", "\n".join(bill))
    bill_text.config(state="disabled")

    # Save Bill Function
    def save_bill_file():
        filename = f"cafe_bill_{order_id}.txt"

        try:
            with open(filename, "w", encoding="utf-8") as file:
                file.write("\n".join(bill))

            messagebox.showinfo(
                "Saved",
                f"Bill saved as {filename}",
                parent=bill_window
            )

        except OSError as e:
            messagebox.showerror(
                "File Error",
                str(e),
                parent=bill_window
            )

    # Save Bill Button
    make_button(
         bill_window,
        "Save Bill",
        save_bill_file,
        GREEN
    ).pack(pady=5)

    # Print Receipt Button
    make_button(
        bill_window,
        "Print Receipt",
        lambda: print_bill_file(
            f"cafe_bill_{order_id}.txt"
        ),
        GREEN
    ).pack(pady=5)

    # Clear Cart and Input Fields
    cart.clear()
    refresh_cart()
    load_dashboard()
    

    customer_name_entry.delete(0, tk.END)
    phone_entry.delete(0, tk.END)
    quantity_entry.delete(0, tk.END)
    quantity_entry.insert(0, "1")

    load_menu()



def print_bill_file(filename):
    import os
    import subprocess

    try:
        file_path = os.path.abspath(filename)

        if not os.path.exists(file_path):
            messagebox.showwarning(
                "Bill Not Found",
                "Please click Save Bill first."
            )
            return

        # Open the bill in Notepad and keep it open
        subprocess.Popen(["notepad.exe", file_path])

    except Exception as e:
        messagebox.showerror(
            "Print Error",
            str(e)
        )


# ================= ORDER HISTORY =================

def show_order_history():
    history_window = tk.Toplevel(root)
    history_window.title("Order History")
    history_window.geometry("950x500")
    history_window.configure(bg=BG)

    tk.Label(
        history_window,
        text="Order History",
        font=("Arial", 20, "bold"),
        bg=BG,
        fg=NAVY
    ).pack(pady=15)

    columns = (
        "order_id", "customer", "date",
        "payment", "amount", "note"
    )

    tree = ttk.Treeview(
        history_window,
        columns=columns,
        show="headings"
    )

    headings = {
        "order_id": "Order ID",
        "customer": "Customer",
        "date": "Date",
        "payment": "Payment",
        "amount": "Total Amount",
        "note": "History Note"
    }

    widths = {
        "order_id": 80,
        "customer": 170,
        "date": 190,
        "payment": 100,
        "amount": 120,
        "note": 180
    }

    for col in columns:
        tree.heading(col, text=headings[col])
        tree.column(col, width=widths[col], anchor="center")

    tree.pack(fill="both", expand=True, padx=15, pady=10)

    def load_history():
        for row in tree.get_children():
            tree.delete(row)

        con = connect_db()
        if con is None:
            return

        try:
            cur = con.cursor()
            cur.execute("""
                SELECT o.order_id,
                       COALESCE(c.customer_name, 'Walk-in'),
                       o.order_date,
                       COALESCE(o.payment_method, 'N/A'),
                       o.total_amount,
                       COALESCE(h.note, 'Order created')
                FROM orders o
                LEFT JOIN customers c
                    ON o.customer_id = c.customer_id
                LEFT JOIN order_history h
                    ON o.order_id = h.order_id
                ORDER BY o.order_id DESC
            """)

            for row in cur.fetchall():
                tree.insert("", "end", values=row)

        except mysql.connector.Error as e:
            messagebox.showerror("History Error", str(e))

        finally:
            con.close()

    make_button(
        history_window, "Refresh", load_history, BLUE
    ).pack(pady=10)

    load_history()


# ================= DAILY SALES REPORT =================

def show_daily_sales_report():
    report_window = tk.Toplevel(root)
    report_window.title("Daily Sales Report")
    report_window.geometry("1000x600")
    report_window.configure(bg=BG)

    tk.Label(
        report_window,
        text="Daily Sales Report",
        font=("Arial", 22, "bold"),
        bg=BG,
        fg=NAVY
    ).pack(pady=15)

    tk.Label(
        report_window,
        text="Today's Sales Summary",
        font=("Arial", 12),
        bg=BG,
        fg=MUTED
    ).pack()

    summary = tk.Frame(report_window, bg=BG)
    summary.pack(fill="x", padx=20, pady=15)

    sales_label = tk.Label(
        summary,
        text="Total Sales: ₹0.00",
        font=("Arial", 16, "bold"),
        bg=WHITE,
        fg=GREEN,
        padx=20,
        pady=15
    )
    sales_label.pack(side="left", fill="x", expand=True, padx=5)

    orders_label = tk.Label(
        summary,
        text="Total Orders: 0",
        font=("Arial", 16, "bold"),
        bg=WHITE,
        fg=BLUE,
        padx=20,
        pady=15
    )
    orders_label.pack(side="left", fill="x", expand=True, padx=5)

    columns = ("order_id", "time", "customer", "payment", "amount")

    tree = ttk.Treeview(
        report_window,
        columns=columns,
        show="headings"
    )

    headings = {
        "order_id": "Order ID",
        "time": "Order Date & Time",
        "customer": "Customer Name",
        "payment": "Payment Method",
        "amount": "Total Amount"
    }

    widths = {
        "order_id": 90,
        "time": 200,
        "customer": 220,
        "payment": 150,
        "amount": 150
    }

    for col in columns:
        tree.heading(col, text=headings[col])
        tree.column(col, width=widths[col], anchor="center")

    tree.pack(fill="both", expand=True, padx=20, pady=10)

    def load_report():
        for row in tree.get_children():
            tree.delete(row)

        con = connect_db()
        if con is None:
            return

        try:
            cur = con.cursor()

            cur.execute("""
                SELECT COUNT(*), COALESCE(SUM(total_amount), 0)
                FROM orders
                WHERE order_date >= CURDATE()
                  AND order_date < CURDATE() + INTERVAL 1 DAY
            """)

            result = cur.fetchone()
            order_count = result[0]
            total_sales = float(result[1])

            sales_label.config(
                text=f"Total Sales: ₹{total_sales:.2f}"
            )
            orders_label.config(
                text=f"Total Orders: {order_count}"
            )

            cur.execute("""
                SELECT o.order_id,
                       o.order_date,
                       COALESCE(c.customer_name, 'Walk-in'),
                       COALESCE(o.payment_method, 'N/A'),
                       o.total_amount
                FROM orders o
                LEFT JOIN customers c
                    ON o.customer_id = c.customer_id
                WHERE o.order_date >= CURDATE()
                  AND o.order_date < CURDATE() + INTERVAL 1 DAY
                ORDER BY o.order_date DESC
            """)

            for row in cur.fetchall():
                tree.insert("", "end", values=row)

        except mysql.connector.Error as e:
            messagebox.showerror("Report Error", str(e))

        finally:
            con.close()

    make_button(
        report_window, "Refresh Report", load_report, GREEN
    ).pack(pady=10)

    load_report()

# ================= STOCK MANAGEMENT =================

def show_stock_management():
    stock_window = tk.Toplevel(root)
    stock_window.title("Stock Management")
    stock_window.geometry("850x550")
    stock_window.configure(bg=BG)

    tk.Label(
        stock_window,
        text="STOCK MANAGEMENT",
        font=("Arial", 20, "bold"),
        bg=BG,
        fg=GREEN
    ).pack(pady=15)

    columns = (
        "item_id", "item_name", "category",
        "quantity", "minimum_stock", "status"
    )

    stock_table = ttk.Treeview(
        stock_window,
        columns=columns,
        show="headings",
        height=12
    )

    headings = {
        "item_id": "Item ID",
        "item_name": "Item Name",
        "category": "Category",
        "quantity": "Available Stock",
        "minimum_stock": "Minimum Stock",
        "status": "Stock Status"
    }

    widths = {
        "item_id": 70,
        "item_name": 160,
        "category": 120,
        "quantity": 120,
        "minimum_stock": 120,
        "status": 130
    }

    for col in columns:
        stock_table.heading(col, text=headings[col])
        stock_table.column(
            col, width=widths[col], anchor="center"
        )

    stock_table.pack(
        fill="both", expand=True, padx=15, pady=10
    )

    
    # Quantity and buttons area
    controls = tk.Frame(stock_window, bg=BG)
    controls.pack(side="bottom", fill="x", padx=10, pady=10)

    tk.Label(
        controls,
        text="Quantity to Add:",
        bg=BG,
        fg=TEXT,
        font=("Arial", 11, "bold")
    ).grid(row=0, column=0, padx=8, pady=8)

    quantity_box = tk.Entry(
        controls, font=("Arial", 12), width=12
    )
    quantity_box.insert(0, "10")
    quantity_box.grid(row=0, column=1, padx=8, pady=8)

    def load_stock():
        for row in stock_table.get_children():
            stock_table.delete(row)

        con = connect_db()
        if con is None:
            messagebox.showerror(
                "Database Error",
                "Database connection failed.",
                parent=stock_window
            )
            return

        try:
            cur = con.cursor()
            cur.execute("""
                SELECT m.item_id, m.item_name, m.category,
                       s.quantity, s.minimum_stock
                FROM menu m
                LEFT JOIN stock s ON m.item_id = s.item_id
                ORDER BY m.item_id
            """)

            for row in cur.fetchall():
                item_id, name, category, qty, minimum = row
                qty = 0 if qty is None else qty
                minimum = 5 if minimum is None else minimum
                status = "LOW STOCK" if qty <= minimum else "In Stock"

                stock_table.insert(
                    "", "end",
                    values=(item_id, name, category, qty, minimum, status),
                    tags=("low",) if qty <= minimum else ()
                )

            stock_table.tag_configure("low", foreground=RED)
            cur.close()

        except mysql.connector.Error as e:
            messagebox.showerror(
                "Stock Error", str(e), parent=stock_window
            )
        finally:
            con.close()

    def add_stock():
        selected = stock_table.selection()

        if not selected:
            messagebox.showwarning(
                "Select Item", "Please select an item first.",
                parent=stock_window
            )
            return

        try:
            amount = int(quantity_box.get().strip())
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning(
                "Invalid Quantity",
                "Enter a whole number greater than zero.",
                parent=stock_window
            )
            return

        item_id = int(stock_table.item(selected[0], "values")[0])
        con = connect_db()

        if con is None:
            return

        try:
            cur = con.cursor()
            cur.execute("""
                INSERT INTO stock (item_id, quantity, minimum_stock)
                VALUES (%s, %s, 5)
                ON DUPLICATE KEY UPDATE quantity = quantity + %s
            """, (item_id, amount, amount))

            con.commit()
            cur.close()

            load_stock()
            messagebox.showinfo(
                "Success",
                f"Stock increased by {amount}.",
                parent=stock_window
            )

        except mysql.connector.Error as e:
            con.rollback()
            messagebox.showerror(
                "Update Stock Error", str(e),
                parent=stock_window
            )
        finally:
            con.close()

    tk.Button(
        controls,
        text="Add Stock",
        command=add_stock,
        bg=GREEN,
        fg="white",
        font=("Arial", 11, "bold"),
        width=15
    ).grid(row=0, column=2, padx=8, pady=8)

    tk.Button(
        controls,
        text="Refresh Stock",
        command=load_stock,
        bg=BLUE,
        fg="white",
        font=("Arial", 11, "bold"),
        width=15
    ).grid(row=0, column=3, padx=8, pady=8)

    load_stock()




# ================= MAIN WINDOW =================

def dashboard_main():
    global orders_value, units_value, gross_value, net_value
    global root
    global menu_table
    global customer_name_entry
    global phone_entry
    global quantity_entry
    global payment_combo
    global cart_table
    global total_label
    global bottom
    global sales_value, orders_value, customers_value

    print("Cafe Management System Starting...")

    root = tk.Tk()
    root.title("Cafe Management System")
    root.configure(bg=BG)
    root.geometry("1250x800")
    root.minsize(1000, 650)

    
    style = ttk.Style()
    style.theme_use("clam")

        # ================= LOGOUT FUNCTION =================
    def logout():
        answer = messagebox.askyesno(
            "Logout",
            "Are you sure you want to logout?"
        )

        if answer:
            root.destroy()
            main()

    style.configure(
        "Treeview",
        background="#FFFFFF",
        foreground="#263238",
        rowheight=30,
        fieldbackground="#FFFFFF",
        font=("Arial", 10)
    )

    style.configure(
        "Treeview.Heading",
        background="#218838",
        foreground="#FFFFFF",
        font=("Arial", 10, "bold"),
        padding=8
    )

    style.map(
        "Treeview",
        background=[("selected", "#D7F0DE")],
        foreground=[("selected", "#263238")]
    )


    try:
        root.state("zoomed")
    except tk.TclError:
        pass

    # Header
    
    # Modern Header
    header = tk.Frame(root, bg=WHITE, height=70)
    header.pack(fill="x")
    header.pack_propagate(False)

    tk.Label(
        header,
        text="☕ CAFE MANAGEMENT SYSTEM",
        font=("Arial", 23, "bold"),
        bg=WHITE,
        fg=GREEN
    ).pack(side="left", padx=25, pady=20)

    tk.Label(
        header,
        text="Welcome!  |  " + datetime.now().strftime("%d-%m-%Y"),
        font=("Arial", 11, "bold"),
        bg=WHITE,
        fg=TEXT
    ).pack(side="right", padx=25)

    
   
    # Dashboard Summary Cards
    dashboard = tk.Frame(root, bg=BG)
    dashboard.pack(fill="x", padx=15, pady=8)

    def create_dashboard_card(parent, title, value, color):
        card = tk.Frame(
            parent,
            bg=WHITE,
            highlightbackground="#DDE5DF",
            highlightthickness=1
        )

        tk.Label(
            card,
            text=title,
            font=("Arial", 10, "bold"),
            bg=WHITE,
            fg=TEXT
        ).pack(anchor="w", padx=15, pady=(10, 3))

        value_label = tk.Label(
            card,
            text=value,
            font=("Arial", 20, "bold"),
            bg=WHITE,
            fg=color
        )
        value_label.pack(anchor="w", padx=15, pady=(0, 10))

        return card, value_label

    orders_card, orders_value = create_dashboard_card(
        dashboard, "TOTAL ORDERS", "0", BLUE
    )
    orders_card.pack(side="left", fill="x", expand=True, padx=5)

    units_card, units_value = create_dashboard_card(
        dashboard, "TOTAL UNITS", "0", GREEN
    )
    units_card.pack(side="left", fill="x", expand=True, padx=5)

    gross_card, gross_value = create_dashboard_card(
        dashboard, "GROSS SALES", "₹0.00", BLUE
    )
    gross_card.pack(side="left", fill="x", expand=True, padx=5)

    net_card, net_value = create_dashboard_card(
        dashboard, "NET SALES", "₹0.00", GREEN
    )
    net_card.pack(side="left", fill="x", expand=True, padx=5)

    
# ================= BOTTOM NAVIGATION =================

    bottom = tk.Frame(root, bg="#E8F5EC", height=65)
    bottom.pack(side="bottom", fill="x")
    bottom.pack_propagate(False)

    make_button(
        bottom, "Order History",
        show_order_history, BLUE
        ).pack(side="left", padx=10, pady=10)

    make_button(
        bottom, "Daily Sales Report",
        show_daily_sales_report, GREEN
    ).pack(side="left", padx=10, pady=10)

    make_button(
        bottom, "Stock Management",
        show_stock_management, GREEN
    ).pack(side="left", padx=10, pady=10)

    tk.Button(
        bottom,
        text="Logout",
        font=("Arial", 10, "bold"),
        bg="#2471A3",
        fg="white",
        width=12,
        height=2,
        cursor="hand2",
        command=logout
    ).pack(side="right", padx=8, pady=8)

    make_button(
        bottom, "Exit",
        root.destroy, RED
    ).pack(side="right", padx=10, pady=10)


    # Main content
    content = tk.Frame(root, bg=BG)
    
   
    content.pack(
        side="top",
        fill="both",
        expand=True,
        padx=15,
        pady=(2, 5)
    )

    
    content.columnconfigure(0, weight=1)
    content.columnconfigure(1, weight=1)
    content.rowconfigure(0, weight=1)

    # Menu section
    
    menu_frame = section(content, "MENU MANAGEMENT")
    menu_frame.grid(
        row=0, column=0, sticky="nsew", padx=(0, 8), pady=5
    )

    menu_frame.columnconfigure(0, weight=1)
    menu_frame.rowconfigure(0, weight=1)


    menu_columns = ("id", "name", "category", "price")

    menu_table = ttk.Treeview(
        menu_frame,
        columns=menu_columns,
        show="headings",
        height=12,
        selectmode="browse"
    )

    menu_headers = {
        "id": "Item ID",
        "name": "Item Name",
        "category": "Category",
        "price": "Price (₹)"
    }

    for col in menu_columns:
        menu_table.heading(col, text=menu_headers[col])
        menu_table.column(col, width=120, anchor="center")

    menu_table.pack(fill="both", expand=True, pady=8)

    
    # Menu Action Buttons
    menu_buttons = tk.Frame(menu_frame, bg=WHITE)
    menu_buttons.pack(
        side="bottom",
        fill="x",
        padx=5,
        pady=8
    )

    make_button(
        menu_buttons, "Add Item", add_menu_item, GREEN
    ).pack(side="left", padx=3)

    make_button(
        menu_buttons, "Update Item", update_menu_item, BLUE
    ).pack(side="left", padx=3)

    make_button(
        menu_buttons, "Delete Item", delete_menu_item, RED
    ).pack(side="left", padx=3)

    make_button(
        menu_buttons, "Refresh", load_menu, GREEN
    ).pack(side="left", padx=3)


    # Right side
    
    right_frame = tk.Frame(content, bg=BG)
    right_frame.grid(row=0, column=1, sticky="nsew", pady=5)

    right_frame.rowconfigure(0, weight=0)
    right_frame.rowconfigure(1, weight=1)
    right_frame.columnconfigure(0, weight=1)
    right_frame.rowconfigure(2, weight=0)


    # Customer details
    customer_frame = section(right_frame, "CUSTOMER DETAILS")
    customer_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))

    tk.Label(
        customer_frame, text="Customer Name:",
        bg=WHITE, fg=TEXT
    ).grid(row=0, column=0, padx=5, pady=8, sticky="w")

    customer_name_entry = tk.Entry(
        customer_frame, font=("Arial", 11), width=22
    )
    customer_name_entry.grid(
        row=0, column=1, padx=5, pady=8, sticky="ew"
    )

    tk.Label(
        customer_frame, text="Mobile Number:",
        bg=WHITE, fg=TEXT
    ).grid(row=1, column=0, padx=5, pady=8, sticky="w")

    phone_entry = tk.Entry(
        customer_frame, font=("Arial", 11), width=22
    )
    phone_entry.grid(
        row=1, column=1, padx=5, pady=8, sticky="ew"
    )

    customer_frame.columnconfigure(1, weight=1)

    # Cart
    cart_frame = section(right_frame, "SHOPPING CART")
    
    cart_frame.grid(
        row=1,
        column=0,
        sticky="nsew",
        padx=5,
        pady=5
    )

    cart_frame.rowconfigure(0, weight=1)
    cart_frame.columnconfigure(0, weight=1)
    cart_frame.columnconfigure(1, weight=1)
    cart_frame.columnconfigure(2, weight=1)
    cart_frame.columnconfigure(3, weight=1)
    cart_frame.columnconfigure(4, weight=1)
    cart_frame.columnconfigure(5, weight=1)


    cart_columns = (
        "id", "name", "quantity", "price", "subtotal"
    )

    cart_table = ttk.Treeview(
        cart_frame,
        columns=cart_columns,
        show="headings",
        height=5,
        selectmode="browse"
    )

    cart_headers = {
        "id": "Item ID",
        "name": "Item",
        "quantity": "Qty",
        "price": "Price",
        "subtotal": "Subtotal"
    }

    for col in cart_columns:
        cart_table.heading(col, text=cart_headers[col])
        cart_table.column(col, width=90, anchor="center")
    
    
    cart_table.grid(
        row=0,
        column=0,
        columnspan=6,
        sticky="nsew"
    )

    cart_frame.rowconfigure(0, weight=1, minsize=100)
   
    
    tk.Label(
        cart_frame,
        text="Quantity:",
        bg=WHITE,
        fg=TEXT
    ).grid(row=1, column=0, padx=5, pady=10, sticky="e")

    quantity_entry = tk.Entry(
        cart_frame, width=5, font=("Arial", 11),
        justify="center"
    )
    quantity_entry.insert(0, "1")
    quantity_entry.grid(
        row=1, column=1, padx=3, pady=10, sticky="w"
    )

    def decrease_quantity():
        try:
            qty = int(quantity_entry.get())
            if qty > 1:
                quantity_entry.delete(0, tk.END)
                quantity_entry.insert(0, str(qty - 1))
        except ValueError:
            quantity_entry.delete(0, tk.END)
            quantity_entry.insert(0, "1")

    def increase_quantity():
        try:
            qty = int(quantity_entry.get())
            if qty >= 1:
                quantity_entry.delete(0, tk.END)
                quantity_entry.insert(0, str(qty + 1))
            else:
                quantity_entry.delete(0, tk.END)
                quantity_entry.insert(0, "1")
        except ValueError:
            quantity_entry.delete(0, tk.END)
            quantity_entry.insert(0, "1")

    make_button(
        cart_frame, "−", decrease_quantity, RED
    ).grid(row=1, column=2, padx=3, pady=10)

    make_button(
        cart_frame, "+", increase_quantity, GREEN
    ).grid(row=1, column=3, padx=3, pady=10)


    make_button(
        cart_frame, "Add to Cart", add_to_cart, GREEN
    ).grid(row=1, column=4, padx=5, pady=10)

    make_button(
        cart_frame, "Remove Selected", remove_cart_item, RED
    ).grid(row=1, column=5, padx=5, pady=10)

    total_label = tk.Label(
        cart_frame,
        text="Total: ₹0.00",
        font=("Arial", 17, "bold"),
        bg=WHITE,
        fg=GREEN
    )
    total_label.grid(
        row=2, column=0, columnspan=4, padx=10, pady=10, sticky="e"
    )

    tk.Label(
        cart_frame,
        text="Payment Method:",
        bg=WHITE,
        fg=TEXT
    ).grid(row=3, column=0, padx=5, pady=8, sticky="e")

    payment_combo = ttk.Combobox(
        cart_frame,
        values=("Cash", "UPI", "Card"),
        state="readonly",
        width=12
    )
    payment_combo.set("Cash")
    payment_combo.grid(
        row=3, column=1, padx=5, pady=8, sticky="w"
    )
    
    
    # Cart action buttons - place directly in right_frame
    cart_actions = tk.Frame(right_frame, bg=BG)
    cart_actions.grid(
        row=2,
        column=0,
        sticky="ew",
        padx=5,
        pady=8
    )

    cart_actions.columnconfigure(0, weight=1)
    cart_actions.columnconfigure(1, weight=1)

    make_button(
        cart_actions,
        "Clear Cart",
        clear_cart,
        RED
    ).grid(row=0, column=0, padx=5, pady=5, sticky="ew")

    make_button(
        cart_actions,
        "Generate Bill",
        generate_bill,
        GREEN
    ).grid(row=0, column=1, padx=5, pady=5, sticky="ew")

    
   
    print("STEP 3: Loading menu")
    load_menu()
    load_dashboard()

    
    root.update_idletasks()

    print("BOTTOM MANAGER:", bottom.winfo_manager())
    print("BOTTOM VISIBLE:", bottom.winfo_ismapped())
    print("BOTTOM HEIGHT:", bottom.winfo_height())
    print("WINDOW HEIGHT:", root.winfo_height())

    print("STEP 4: Opening window")
    root.mainloop()


    print("STEP 5: Window closed")




# ================= ADMIN LOGIN PAGE =================

def main():
    login_root = tk.Tk()
    login_root.title("Cafe Management System - Admin Login")
    login_root.geometry("480x420")
    login_root.resizable(False, False)
    login_root.configure(bg="#F3F7F4")

    # Window center on screen
    login_root.update_idletasks()
    x = (login_root.winfo_screenwidth() - 480) // 2
    y = (login_root.winfo_screenheight() - 420) // 2
    login_root.geometry(f"480x420+{x}+{y}")

    # Login heading
    tk.Label(
        login_root,
        text="☕ CAFE MANAGEMENT",
        font=("Arial", 21, "bold"),
        bg="#F3F7F4",
        fg="#218838"
    ).pack(pady=(30, 8))

    tk.Label(
        login_root,
        text="ADMIN LOGIN",
        font=("Arial", 14, "bold"),
        bg="#F3F7F4",
        fg="#263238"
    ).pack(pady=(0, 20))

    # Username
    tk.Label(
        login_root,
        text="Username",
        font=("Arial", 11, "bold"),
        bg="#F3F7F4",
        fg="#263238"
    ).pack(anchor="w", padx=75)

    username_entry = tk.Entry(
        login_root,
        font=("Arial", 12),
        width=30
    )
    username_entry.pack(pady=(5, 15), ipady=5)
    username_entry.insert(0, "admin")

    # Password
    tk.Label(
        login_root,
        text="Password",
        font=("Arial", 11, "bold"),
        bg="#F3F7F4",
        fg="#263238"
    ).pack(anchor="w", padx=75)

    password_entry = tk.Entry(
        login_root,
        font=("Arial", 12),
        width=30,
        show="*"
    )
    password_entry.pack(pady=(5, 20), ipady=5)

    failed_attempts = 0
    max_attempts = 5
    locked = False

    def check_login(event=None):
        nonlocal failed_attempts, locked

        if locked:
            return

        username = username_entry.get().strip()
        password = password_entry.get()

        if (
            username == ADMIN_USERNAME
            and verify_admin_password(password)
        ):
            login_root.destroy()
            dashboard_main()
            return

        failed_attempts += 1
        password_entry.delete(0, tk.END)

        remaining = max_attempts - failed_attempts

        if remaining > 0:
            messagebox.showerror(
                "Login Failed",
                f"Invalid username or password.\n"
                f"Remaining attempts: {remaining}"
            )
            password_entry.focus_set()
        else:
            locked = True
            messagebox.showerror(
                "Login Locked",
                "Too many failed attempts. "
                "Please restart the application."
            )
            login_button.config(state="disabled")

    # Login button

    login_button = tk.Button(
        login_root,
        text="LOGIN",
        font=("Arial", 12, "bold"),
        bg="#218838",
        fg="white",
        activebackground="#19692C",
        activeforeground="white",
        width=20,
        pady=8,
        cursor="hand2",
        command=check_login
    )
    login_button.pack(pady=5)

   

    # Press Enter to log in
    login_root.bind("<Return>", check_login)

    tk.Label(
        login_root,
        text="Authorized Admin Access Only",
        font=("Arial", 9),
        bg="#F3F7F4",
        fg="#64748B"
    ).pack(pady=12)

    username_entry.focus_set()
    login_root.mainloop()

   
def generate_admin_password_hash():
    import hashlib
    import secrets
    import getpass

    password = getpass.getpass("Enter new admin password: ")
    salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000
    )

    print("\nADMIN_SALT =", salt.hex())
    print("ADMIN_PASSWORD_HASH =", password_hash.hex())



if __name__ == "__main__":
    main()



