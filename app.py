import pandas as pd
import streamlit as st
from database import (
    init_db, add_product, update_product, delete_product, get_products,
    add_supplier, get_suppliers, record_movement, get_movements,
    get_dashboard_stats, get_low_stock
)

st.set_page_config(page_title="StockPilot | Warehouse", page_icon="📦", layout="wide")
init_db()

st.markdown("""
<style>
    .block-container {padding-top: 1.8rem; padding-bottom: 2rem;}
    [data-testid="stMetric"] {background: #f5f7fb; padding: 16px; border-radius: 12px; border: 1px solid #e7ebf2;}
    div[data-testid="stMetricValue"] {font-size: 1.7rem;}
    .small-muted {color:#667085; font-size:0.9rem;}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("📦 StockPilot")
    st.caption("Warehouse Management System")
    page = st.radio("WORKSPACE", ["Overview", "Inventory", "Stock movements", "Suppliers"])
    st.divider()
    st.caption("Python · SQLite · Streamlit")
    st.caption("Local prototype")

st.title("Warehouse Management")
st.caption("A simple control center for inventory, suppliers and stock activity.")

if page == "Overview":
    stats = get_dashboard_stats()
    a, b, c, d = st.columns(4)
    a.metric("Products", f"{stats['products']:,}")
    b.metric("Units in stock", f"{stats['units']:,}")
    c.metric("Inventory value", f"₹{stats['value']:,.2f}")
    d.metric("Low-stock items", f"{stats['low_stock']:,}")

    left, right = st.columns([1.35, 1])
    with left:
        st.subheader("Recent stock activity")
        movements = get_movements(limit=8)
        if movements:
            df = pd.DataFrame(movements, columns=["Date", "Product", "Movement", "Quantity", "Note"])
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No stock activity yet. Record your first stock movement.")
    with right:
        st.subheader("Reorder attention")
        low = get_low_stock()
        if low:
            df = pd.DataFrame(low, columns=["Product", "SKU", "Quantity", "Reorder level"])
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.success("No products are currently below their reorder level.")

elif page == "Inventory":
    st.subheader("Inventory")
    products = get_products()
    if products:
        df = pd.DataFrame(products, columns=["ID", "SKU", "Product", "Category", "Quantity", "Unit price", "Reorder level", "Supplier"])
        search = st.text_input("Search by product, SKU or category")
        if search:
            mask = df.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False)).any(axis=1)
            df = df[mask]
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("⬇ Export inventory CSV", df.to_csv(index=False).encode("utf-8"), "inventory.csv", "text/csv")
    else:
        st.info("Your inventory is empty. Add your first product below.")

    with st.expander("＋ Add a product", expanded=not bool(products)):
        with st.form("add_product", clear_on_submit=True):
            c1, c2 = st.columns(2)
            sku = c1.text_input("SKU / product code")
            name = c2.text_input("Product name")
            category = c1.text_input("Category")
            quantity = c2.number_input("Opening quantity", min_value=0, step=1)
            price = c1.number_input("Unit price (₹)", min_value=0.0, step=10.0)
            reorder = c2.number_input("Reorder level", min_value=0, step=1, value=5)
            supplier_options = [""] + [s[1] for s in get_suppliers()]
            supplier = st.selectbox("Supplier", supplier_options)
            submitted = st.form_submit_button("Save product", type="primary")
            if submitted:
                if not sku.strip() or not name.strip():
                    st.error("SKU and product name are required.")
                else:
                    try:
                        add_product(sku.strip(), name.strip(), category.strip(), int(quantity), float(price), int(reorder), supplier)
                        st.success("Product added.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

    with st.expander("✎ Update or delete a product"):
        all_products = get_products()
        if all_products:
            choices = {f"{p[1]} — {p[2]} (ID {p[0]})": p for p in all_products}
            selected_label = st.selectbox("Choose product", list(choices))
            p = choices[selected_label]
            with st.form("edit_product"):
                c1, c2 = st.columns(2)
                new_name = c1.text_input("Product name", p[2])
                new_category = c2.text_input("Category", p[3] or "")
                new_price = c1.number_input("Unit price (₹)", min_value=0.0, value=float(p[5]), step=10.0)
                new_reorder = c2.number_input("Reorder level", min_value=0, value=int(p[6]), step=1)
                save = st.form_submit_button("Save changes")
                if save:
                    update_product(p[0], new_name.strip(), new_category.strip(), new_price, new_reorder)
                    st.success("Product updated.")
                    st.rerun()
            if st.button("Delete selected product", type="secondary"):
                delete_product(p[0])
                st.success("Product deleted.")
                st.rerun()
        else:
            st.caption("No products available to edit.")

elif page == "Stock movements":
    st.subheader("Stock movements")
    st.caption("Record incoming stock (IN) or outgoing stock (OUT). Inventory quantities update automatically.")
    products = get_products()
    if products:
        product_choices = {f"{p[1]} — {p[2]} (available: {p[4]})": p for p in products}
        with st.form("movement_form"):
            chosen = st.selectbox("Product", list(product_choices))
            movement_type = st.radio("Movement type", ["IN", "OUT"], horizontal=True)
            quantity = st.number_input("Quantity", min_value=1, step=1)
            note = st.text_input("Reference / note", placeholder="Purchase order, dispatch note...")
            submitted = st.form_submit_button("Record movement", type="primary")
            if submitted:
                p = product_choices[chosen]
                try:
                    record_movement(p[0], movement_type, int(quantity), note.strip())
                    st.success("Stock movement recorded.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
    else:
        st.info("Add a product before recording stock movements.")
    st.divider()
    st.subheader("Movement history")
    rows = get_movements(limit=500)
    if rows:
        df = pd.DataFrame(rows, columns=["Date", "Product", "Movement", "Quantity", "Note"])
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("⬇ Export movement history", df.to_csv(index=False).encode("utf-8"), "stock_movements.csv", "text/csv")
    else:
        st.caption("No movements recorded yet.")

elif page == "Suppliers":
    st.subheader("Supplier directory")
    with st.form("supplier_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Supplier name")
        contact = c2.text_input("Contact details")
        submitted = st.form_submit_button("Add supplier", type="primary")
        if submitted:
            if not name.strip():
                st.error("Supplier name is required.")
            else:
                try:
                    add_supplier(name.strip(), contact.strip())
                    st.success("Supplier added.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
    suppliers = get_suppliers()
    if suppliers:
        df = pd.DataFrame(suppliers, columns=["ID", "Supplier", "Contact"])
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No suppliers have been added yet.")
