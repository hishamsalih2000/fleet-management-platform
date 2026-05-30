"""
Streamlit demo client for the Fleet Management Platform.
Talks to the FastAPI backend over HTTP; never touches MySQL directly.
"""
import os

import pandas as pd
import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://backend:8000")

st.set_page_config(
    page_title="Fleet Manager",
    page_icon="",
    layout="wide",
)


# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------
def api_request(method, path, token=None, **kwargs):
    headers = kwargs.pop("headers", {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return requests.request(
        method, f"{API_BASE_URL}{path}", headers=headers, timeout=10, **kwargs
    )


def login(username: str, password: str):
    """Returns {token, user} on success, None on failure."""
    resp = requests.post(
        f"{API_BASE_URL}/auth/login",
        data={"username": username, "password": password},
        timeout=10,
    )
    if resp.status_code != 200:
        return None
    token = resp.json()["access_token"]
    me = api_request("GET", "/users/me", token=token).json()
    return {"token": token, "user": me}


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "auth" not in st.session_state:
    st.session_state.auth = None


def is_authenticated() -> bool:
    return st.session_state.auth is not None


def current_user():
    return st.session_state.auth["user"] if is_authenticated() else None


def current_token():
    return st.session_state.auth["token"] if is_authenticated() else None


def is_admin() -> bool:
    user = current_user()
    return bool(user) and user["role"] == "admin"


def handle_unauthorized(response):
    """If the token expired, clear it and force re-login."""
    if response.status_code == 401:
        st.session_state.auth = None
        st.warning("Session expired. Please log in again.")
        st.rerun()


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def login_page():
    st.title("Fleet Manager")
    st.caption("Energy monitoring platform - sign in")

    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")

    if submitted:
        if not username or not password:
            st.error("Username and password required.")
            return
        result = login(username, password)
        if result is None:
            st.error("Incorrect username or password.")
            return
        st.session_state.auth = result
        st.rerun()


def dashboard_page():
    st.title("Dashboard")
    token = current_token()

    devices_resp = api_request("GET", "/devices", token=token)
    handle_unauthorized(devices_resp)
    devices = devices_resp.json()
    customers = api_request("GET", "/customers", token=token).json()
    locations = api_request("GET", "/locations", token=token).json()
    services = api_request("GET", "/services", token=token, params={"active_only": True}).json()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Active devices", len(devices))
    col2.metric("Customers", len(customers))
    col3.metric("Locations", len(locations))
    col4.metric("Active services", len(services))

    st.divider()

    # Health breakdown
    if devices:
        health_counts = {}
        for d in devices:
            health_counts[d["health_status"]] = health_counts.get(d["health_status"], 0) + 1
        st.subheader("Fleet health")
        cols = st.columns(max(len(health_counts), 1))
        for i, (status, count) in enumerate(sorted(health_counts.items())):
            cols[i].metric(status.title(), count)

    # Devices needing attention
    problems = [d for d in devices if d["health_status"] in ("warning", "error")]
    if problems:
        st.subheader("Devices needing attention")
        rows = [{
            "Serial": d["serial_number"],
            "Model": f"{d['device_type']['manufacturer']} {d['device_type']['model']}",
            "Location": d["location"]["name"],
            "Status": d["health_status"],
            "Last seen": d["last_seen_at"] or "—",
            "Notes": d.get("notes") or "",
        } for d in problems]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def devices_page():
    st.title("Devices")
    token = current_token()

    # Filter bar
    customers = api_request("GET", "/customers", token=token).json()
    customer_options = {"All": None, **{c["company_name"]: c["id"] for c in customers}}

    col1, col2 = st.columns(2)
    customer_choice = col1.selectbox("Customer", options=list(customer_options.keys()))
    health_choice = col2.selectbox(
        "Health status",
        options=["All", "ok", "warning", "error", "unknown"],
    )

    params = {}
    if customer_options[customer_choice]:
        params["customer_id"] = customer_options[customer_choice]
    if health_choice != "All":
        params["health_status"] = health_choice

    resp = api_request("GET", "/devices", token=token, params=params)
    handle_unauthorized(resp)
    devices = resp.json()

    st.caption(f"{len(devices)} device(s) shown")

    if not devices:
        st.info("No devices match the filters.")
        return

    rows = [{
        "ID": d["id"],
        "Serial": d["serial_number"],
        "Manufacturer": d["device_type"]["manufacturer"],
        "Model": d["device_type"]["model"],
        "Location": d["location"]["name"],
        "IP": d["ip_address"] or "—",
        "Firmware": d["firmware_version"] or "—",
        "Health": d["health_status"],
        "Last seen": d["last_seen_at"] or "—",
    } for d in devices]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # Detail panel for a selected device
    st.divider()
    selected_id = st.number_input(
        "View details for device ID",
        min_value=0, value=0, step=1,
        help="Type the ID from the table above",
    )
    if selected_id > 0:
        details_resp = api_request("GET", f"/devices/{selected_id}", token=token)
        if details_resp.status_code == 404:
            st.warning("Device not found.")
            return
        d = details_resp.json()
        st.subheader(f"Device {d['serial_number']}")
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Model:** {d['device_type']['manufacturer']} {d['device_type']['model']}")
            st.write(f"**Location:** {d['location']['name']}")
            st.write(f"**IP:** {d['ip_address'] or '—'}")
            st.write(f"**MAC:** {d['mac_address'] or '—'}")
            st.write(f"**Modbus slave ID:** {d['modbus_slave_id'] or '—'}")
        with col2:
            st.write(f"**Firmware:** {d['firmware_version'] or '—'}")
            st.write(f"**Health:** {d['health_status']}")
            st.write(f"**Last seen:** {d['last_seen_at'] or '—'}")
            st.write(f"**Installed:** {d['installation_date'] or '—'}")
        if d.get("notes"):
            st.info(d["notes"])

        # Interfaces and modules
        ifaces = api_request("GET", "/device-interfaces", token=token, params={"device_id": d["id"]}).json()
        if ifaces:
            st.subheader("Interfaces")
            st.dataframe(pd.DataFrame([{
                "Port": i["port_name"],
                "Type": i["interface_type"] or "—",
                "Measures": i["measurement_type"] or "—",
                "Active": "Yes" if i["is_active"] else "No",
            } for i in ifaces]), use_container_width=True, hide_index=True)

        modules = api_request("GET", "/device-modules", token=token, params={"device_id": d["id"]}).json()
        if modules:
            st.subheader("Modules")
            st.dataframe(pd.DataFrame([{
                "Slot": m["slot_number"],
                "Type": m["module_type"],
                "Firmware": m.get("firmware_version") or "—",
            } for m in modules]), use_container_width=True, hide_index=True)


def add_device_page():
    st.title("Add Device")

    if not is_admin():
        st.warning("Admin role required to add devices. You're signed in as a viewer.")
        return

    token = current_token()
    device_types = api_request("GET", "/device-types", token=token).json()
    locations = api_request("GET", "/locations", token=token).json()

    if not device_types or not locations:
        st.error("Need at least one device type and one location in the database first.")
        return

    with st.form("add_device"):
        dt_opts = {f"{dt['manufacturer']} {dt['model']}": dt["id"] for dt in device_types}
        loc_opts = {f"{loc['name']} ({loc.get('city') or 'no city'})": loc["id"] for loc in locations}

        dt_choice = st.selectbox("Device type *", options=list(dt_opts.keys()))
        loc_choice = st.selectbox("Location *", options=list(loc_opts.keys()))

        serial = st.text_input("Serial number *", help="Must be unique")
        mac = st.text_input("MAC address", placeholder="AA:BB:CC:DD:EE:FF")

        col1, col2 = st.columns(2)
        ip = col1.text_input("IP address")
        gateway = col2.text_input("Gateway")

        col1, col2 = st.columns(2)
        slave_id = col1.number_input("Modbus slave ID", min_value=0, value=0, step=1)
        baud = col2.number_input("Baud rate (RS-485)", min_value=0, value=0, step=1)

        firmware = st.text_input("Firmware version")
        notes = st.text_area("Notes")

        submitted = st.form_submit_button("Create device")

    if submitted:
        if not serial.strip():
            st.error("Serial number is required.")
            return
        payload = {
            "device_type_id": dt_opts[dt_choice],
            "location_id": loc_opts[loc_choice],
            "serial_number": serial.strip(),
        }
        for name, val in [
            ("mac_address", mac.strip()),
            ("ip_address", ip.strip()),
            ("gateway", gateway.strip()),
            ("firmware_version", firmware.strip()),
            ("notes", notes.strip()),
        ]:
            if val:
                payload[name] = val
        if slave_id > 0:
            payload["modbus_slave_id"] = int(slave_id)
        if baud > 0:
            payload["baud_rate"] = int(baud)

        resp = api_request("POST", "/devices", token=token, json=payload)
        if resp.status_code == 201:
            st.success(f"Device created: {resp.json()['serial_number']}")
        elif resp.status_code == 409:
            st.error(f"Conflict: {resp.json().get('detail', 'duplicate value')}")
        elif resp.status_code == 400:
            st.error(f"Bad request: {resp.json().get('detail', '')}")
        else:
            st.error(f"Failed ({resp.status_code}): {resp.text}")


def customers_page():
    st.title("Customers")
    token = current_token()

    customers = api_request("GET", "/customers", token=token).json()
    all_devices = api_request("GET", "/devices", token=token).json()

    # Count devices per customer client-side (avoid N+1 over API)
    counts = {}
    for d in all_devices:
        cid = d["location"]["customer_id"]
        counts[cid] = counts.get(cid, 0) + 1

    rows = [{
        "ID": c["id"],
        "Company": c["company_name"],
        "Email": c["contact_email"] or "—",
        "Phone": c["contact_phone"] or "—",
        "Devices": counts.get(c["id"], 0),
    } for c in customers]

    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    if not is_authenticated():
        login_page()
        return

    with st.sidebar:
        user = current_user()
        st.markdown(f"**{user['username']}**")
        st.caption(f"Role: {user['role']}")
        if st.button("Log out"):
            st.session_state.auth = None
            st.rerun()

        st.divider()
        page = st.radio(
            "Navigate",
            options=["Dashboard", "Devices", "Customers", "Add Device"],
            label_visibility="collapsed",
        )

    if page == "Dashboard":
        dashboard_page()
    elif page == "Devices":
        devices_page()
    elif page == "Customers":
        customers_page()
    elif page == "Add Device":
        add_device_page()


main()