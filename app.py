from datetime import date
import requests
import streamlit as st
from server import start_api

@st.cache_resource
def api_url():
    return start_api()  # started once per deployment

API = api_url()

def call(method, path, **kwargs):
    try:
        r = requests.request(method, API + path, timeout=5, **kwargs)
    except requests.RequestException:
        st.error("Cannot reach the API. Restart the app.")
        st.stop()
    if not r.ok:
        st.error(r.json().get("error", "Request failed") if "json" in r.headers.get("content-type", "") else "Server error")
        return None
    return r.json() if r.content else True

def form(key, row=None):
    with st.form(key, clear_on_submit=row is None):
        name = st.text_input("Donor Name", row["donor_name"] if row else "", max_chars=100)
        cause = st.text_input("Cause", row["cause"] if row else "", max_chars=100)
        day = st.date_input("Donation Date", date.fromisoformat(row["donation_date"]) if row else date.today(),
                            min_value=date(1900, 1, 1), max_value=date.today())
        amount = st.number_input("Amount", min_value=0.01, max_value=1e9,
                                 value=float(row["amount"]) if row else 100.0)
        if st.form_submit_button("Save"):
            return {"donor_name": name, "cause": cause, "donation_date": day.isoformat(), "amount": amount}

st.title("Charity Donation Tracker")
page = st.sidebar.radio("Menu", ["Add Record", "View Records", "Update / Delete",
                                 "Total Funds", "Most Supported Cause", "Cause-wise Totals"])
if "msg" in st.session_state:
    st.success(st.session_state.pop("msg"))

if page == "Add Record":
    data = form("add")
    if data and call("POST", "/donations", json=data):
        st.success("Donation added")
elif page == "View Records":
    rows = call("GET", "/donations")
        if rows:
        st.dataframe(rows)
    else:
        st.info("No records yet")
elif page == "Update / Delete":
    rows = call("GET", "/donations")
    if not rows:
        st.info("No records yet")
    else:
        by_id = {r["donation_id"]: r for r in rows}
        i = st.selectbox("Record", list(by_id), format_func=lambda k: f"{k} - {by_id[k]['donor_name']}")
        data = form(f"edit{i}", by_id[i])
        if data and call("PUT", f"/donations/{i}", json=data):
            st.session_state.msg = "Record updated"
            st.rerun()
        sure = st.checkbox("Confirm deletion", key=f"sure{i}")
        if st.button("Delete", disabled=not sure) and call("DELETE", f"/donations/{i}"):
            st.session_state.msg = "Record deleted"
            st.rerun()
elif page == "Total Funds":
    result = call("GET", "/stats/total")
    if result:
        st.metric("Total Funds Collected", f"{result['total']:,.2f}")
elif page == "Most Supported Cause":
    result = call("GET", "/stats/top-cause")
    if result and result["top"]:
        t = result["top"]
        st.metric("Most Supported Cause", t["cause"])
        st.write(f"{t['donations']} donation(s), total {t['total']:,.2f}")
    else:
        st.info("No records yet")
else:
    rows = call("GET", "/stats/causes")
    if rows:
        st.dataframe(rows)
        st.bar_chart(rows, x="cause", y="total")
    else:
        st.info("No records yet")
