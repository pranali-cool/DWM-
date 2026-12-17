# StockPilot — Warehouse Management System

A portfolio-ready warehouse inventory prototype built with **Python, Streamlit, SQLite and SQL**.

## Features
- **Overview dashboard:** product count, units in stock, inventory valuation and low-stock count.
- **Inventory management:** add, search, edit and delete products.
- **Supplier directory:** register suppliers and contact details.
- **Stock control:** record stock-in and stock-out transactions; quantities update automatically.
- **Validation:** unique SKU checks, non-negative values and prevention of stock-out beyond available inventory.
- **Reports:** export inventory and stock movement history to CSV.
- **Persistent storage:** relational SQLite database with products, suppliers and stock movement tables.

## Tech stack
Python 3 · Streamlit · SQLite · SQL · Pandas

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the app:
   ```bash
   streamlit run app.py
   ```
5. Open the local URL printed in the terminal.

The `warehouse.db` file is created automatically beside `database.py` on first launch.

## Database design
- `products`: SKU, product name, category, quantity, unit price, reorder level and supplier.
- `suppliers`: supplier name and contact details.
- `stock_movements`: product, IN/OUT movement, quantity, note and timestamp.

## Suggested demo flow
1. Add a supplier.
2. Add two products with opening quantities.
3. Open **Stock movements** and record an IN or OUT transaction.
4. Return to **Overview** to see the updated totals and low-stock alerts.
5. Export the inventory CSV.

## Project status
This is a newly assembled, functional learning prototype. It is not a production warehouse platform. Authentication, role-based access, multi-warehouse support, automated backups and deployment hardening are future enhancements.
