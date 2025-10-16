💾 Database Schema (SQLite)

Tables used:

🗃️ category
Column	Type	Description
id	INTEGER	Primary key
name	TEXT	Category name
description	TEXT	Category description
📦 product
Column	Type	Description
id	INTEGER	Primary key
name	TEXT	Product name
quantity	INTEGER	Current stock
price	REAL	Unit price
category	TEXT	Category name
👤 employee
Column	Type	Description
Emp_ID	INTEGER	Primary key
Emp_name	TEXT	Employee name
Emp_role	TEXT	Role / Position
🚚 supplier
Column	Type	Description
ID	INTEGER	Primary key
name	TEXT	Supplier name
email	TEXT	Supplier email
🧾 poar (Purchase Order and Receiving)
Column	Type	Description
poar_id	INTEGER	Primary key
emp_id	INTEGER	Linked employee
supplier_id	INTEGER	Linked supplier
category	TEXT	Product category
order_date	TEXT	Date of transaction
brand	TEXT	Brand or item label
