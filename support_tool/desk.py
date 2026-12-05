"""Streamlit presentation for the offline support snapshot."""

import sqlite3
from contextlib import closing

import streamlit as st

from . import config, database, flags, replies, search


STATUS_COLORS = {"Packed": "blue", "Shipped": "blue", "Delivered": "green", "Returned": "gray"}


def show_orders(orders, *, show_customer=False):
    rows = []
    for order in orders:
        row = {"Order ID": order["order_id"]}
        if show_customer:
            row.update(Customer=order["customer_name"], Phone=order["customer_phone"])
        row.update({
            "Created (IST)": order["created_at"].replace("T", " "),
            "Status": [order["status"].capitalize()],
            "Items": order["items"],
            "Total (INR)": order["total"],
            "Courier": order["courier"] or "Unavailable",
            "AWB": order["awb"] or "Unavailable",
            "Shipped (IST)": (order["shipped_at"] or "Unavailable").replace("T", " "),
        })
        rows.append(row)
    st.dataframe(rows, hide_index=True, width="stretch", column_config={
        "Order ID": st.column_config.TextColumn(width=100, pinned=True),
        "Customer": st.column_config.TextColumn(width=152),
        "Phone": st.column_config.TextColumn(width=118),
        "Created (IST)": st.column_config.TextColumn("Placed (IST)", width=158),
        "Status": st.column_config.MultiselectColumn(
            width=110, options=list(STATUS_COLORS), color=list(STATUS_COLORS.values()),
        ),
        "Items": st.column_config.TextColumn(width="medium"),
        "Total (INR)": st.column_config.NumberColumn(width=104, format="₹%,d"),
        "Courier": st.column_config.TextColumn(width=102),
        "AWB": st.column_config.TextColumn(width=110, help="Courier tracking number"),
        "Shipped (IST)": st.column_config.TextColumn(width=158),
    })


def show_customer_flags(phone, delayed, unknown, repeated):
    for alert, label, orders in (
        (st.error, "Confirmed delayed shipments", delayed),
        (st.warning, "Shipment age unknown", unknown),
    ):
        order_ids = [order["order_id"] for order in orders if order["customer_phone"] == phone]
        if order_ids:
            alert(f"{label} — {', '.join(order_ids)}")
    if phone in repeated:
        st.warning(f"This customer has {repeated[phone]} open tickets.")


def show_search(connection, delayed, unknown, repeated):
    st.header("Customer search")
    query = st.text_input(
        "Phone number, order ID, or AWB", placeholder="9876500011, DB10231, or DL883201", width=520,
    ).strip()
    if not query:
        return

    orders = (
        search.search_by_phone(connection, query)
        or search.search_by_order_id(connection, query)
        or search.search_by_awb(connection, query)
    )
    if not orders:
        st.info("No matching orders. Check the phone number, order ID, or AWB and try again.")
        return

    customer = orders[0]
    phone = customer["customer_phone"]
    st.subheader(customer["customer_name"], anchor=False)
    st.markdown(f"{phone} · {len(orders)} orders · Newest first")
    show_customer_flags(phone, delayed, unknown, repeated)
    show_orders(orders)


def save_reply(draft_key, editor_key):
    st.session_state[draft_key] = st.session_state[editor_key]


def reset_reply(draft_key, editor_key, suggestion):
    st.session_state[draft_key] = suggestion
    st.session_state[editor_key] = suggestion


def show_reply_editor(ticket_id, suggestion):
    draft_key = f"reply_draft_{ticket_id}"
    editor_key = f"reply_editor_{ticket_id}"
    # Streamlit removes hidden widgets' state. Keep each draft in a separate key.
    if draft_key not in st.session_state:
        st.session_state[draft_key] = suggestion
    if editor_key not in st.session_state:
        st.session_state[editor_key] = st.session_state[draft_key]
    st.text_area(
        "Suggested reply", key=editor_key, height=130,
        help="Edit the suggestion, then click outside the field to apply your changes.",
        on_change=save_reply, args=(draft_key, editor_key),
    )
    st.button(
        "Reset to original suggestion", key=f"reply_reset_{ticket_id}",
        on_click=reset_reply, args=(draft_key, editor_key, suggestion),
    )
    with st.expander("Copy current reply"):
        st.caption("Leave the text area to apply your edits, then use the copy icon.")
        st.code(st.session_state[draft_key], language=None, wrap_lines=True)


def show_tickets(tickets, delayed, unknown, repeated):
    st.header("Open support tickets")
    if not tickets:
        st.info("There are no open tickets.")
        return

    by_id = {ticket["ticket_id"]: ticket for ticket in tickets}
    ticket_id = st.selectbox("Open ticket", list(by_id), index=None, placeholder="Choose a ticket ID", width=520)
    if ticket_id is None:
        return

    ticket = by_id[ticket_id]
    order = ticket["latest_order"]
    phone = ticket["customer_phone"]
    customer = order["customer_name"] if order else "Customer name unavailable"
    st.subheader(f"{ticket_id} · {customer}", anchor=False)
    created_at = ticket["created_at"].replace("T", " ")
    channel = {"whatsapp": "WhatsApp", "email": "Email"}[ticket["channel"]]
    st.markdown(f"{phone} · {channel} · {created_at} IST")
    st.text(ticket["message"])
    show_customer_flags(phone, delayed, unknown, repeated)

    st.subheader("Latest order", anchor=False)
    if order:
        show_orders([order])
    else:
        st.info("No order found for this customer.")
    show_reply_editor(ticket_id, ticket["suggested_reply"])


def show_operational_flags(delayed, unknown, repeated):
    st.header("Operational flags")
    with st.expander(f"Confirmed delayed shipments ({len(delayed)})"):
        st.write(f"Shipped orders with a known shipment age over {config.SHIPMENT_DELAY_THRESHOLD.days} days.")
        if delayed:
            show_orders(delayed, show_customer=True)
        else:
            st.info("No confirmed delayed shipments.")

    with st.expander(f"Shipment age unknown ({len(unknown)})"):
        st.write("These shipped orders have no recorded shipment timestamp.")
        if unknown:
            show_orders(unknown, show_customer=True)
        else:
            st.info("Every shipped order has a shipment timestamp.")

    with st.expander(f"Customers with multiple open tickets ({len(repeated)})"):
        if repeated:
            st.dataframe(
                [{"Phone": phone, "Open tickets": count} for phone, count in repeated.items()],
                hide_index=True, width=520,
            )
        else:
            st.info("No customers have multiple open tickets.")


def show_support_desk():
    st.title("Support Desk", anchor=False)
    as_of = config.DEMO_AS_OF
    st.caption(f"Fixed demo reference time · {as_of:%Y-%m-%d %H:%M:%S %Z} (UTC+05:30)")
    if not config.DATABASE_PATH.is_file():
        st.warning("The support database is missing. Initialize it from the repository root.")
        if not all((config.DATA_DIR / name).is_file() for name in ("orders.csv", "tickets.csv")):
            st.info("First restore orders.csv and tickets.csv from the repository to support_tool/data/.")
        st.code("python -m support_tool.database", language="bash")
        return

    try:
        with closing(database.connect(config.DATABASE_PATH)) as connection:
            connection.execute("BEGIN")
            order_count = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            tickets = replies.open_tickets_with_replies(connection, as_of=as_of)
            delayed = flags.delayed_shipments(connection, as_of=as_of)
            unknown = flags.unknown_shipment_ages(connection)
            repeated = {row["customer_phone"]: row["open_ticket_count"]
                        for row in flags.multiple_open_tickets(connection)}

            for column, (label, value) in zip(st.columns(4), (
                ("Total orders", order_count),
                ("Open tickets", len(tickets)),
                ("Confirmed delays", len(delayed)),
                ("Repeat-ticket customers", len(repeated)),
            )):
                column.metric(label, f"{value:,}")
            show_search(connection, delayed, unknown, repeated)
        show_tickets(tickets, delayed, unknown, repeated)
        st.divider()
        show_operational_flags(delayed, unknown, repeated)
    except sqlite3.Error:
        st.error("Could not read the support database. Check that it is accessible and initialized.")
