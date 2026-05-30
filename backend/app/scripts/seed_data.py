"""
Seed demo data for the fleet management platform.

Usage:
    docker compose exec backend python -m app.scripts.seed_data

Idempotent — running multiple times is safe. Each entity is checked by
natural key (company name, serial number, etc.) before insertion.
"""
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.user import User
from app.models.customer import Customer
from app.models.location import Location
from app.models.device_type import DeviceType
from app.models.device import Device
from app.models.device_interface import DeviceInterface
from app.models.device_module import DeviceModule
from app.models.service import Service
from app.security import hash_password


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
def seed_users(db: Session):
    print("\nSeeding demo users...")
    users = [
        {"username": "alice.viewer", "email": "alice@example.com",
         "password": "viewerpass123", "role": "viewer"},
        {"username": "bob.viewer", "email": "bob@example.com",
         "password": "viewerpass123", "role": "viewer"},
        {"username": "carla.admin", "email": "carla@example.com",
         "password": "adminpass123", "role": "admin"},
    ]
    for u in users:
        if db.query(User).filter(User.username == u["username"]).first():
            print(f"  ~ {u['username']} already exists")
            continue
        db.add(User(
            username=u["username"],
            email=u["email"],
            password_hash=hash_password(u["password"]),
            role=u["role"],
            is_active=True,
        ))
        print(f"  + {u['username']} ({u['role']})")
    db.commit()


# ---------------------------------------------------------------------------
# Device types
# ---------------------------------------------------------------------------
def seed_device_types(db: Session) -> dict:
    print("\nSeeding device types...")
    catalog = [
        {
            "manufacturer": "Janitza", "model": "UMG 801",
            "integrated_memory_gb": 4.0, "max_harmonics": 127,
            "supports_rcm": True, "supports_temperature": True,
            "supports_tariffs": False, "has_module_slots": True,
            "supported_protocols": ["Modbus TCP", "Modbus UDP", "HTTP", "NTP", "SFTP", "OPC-UA"],
            "supported_interfaces": ["Ethernet RJ45", "RS-485"],
            "export_formats": ["PQDIF", "COMTRADE"],
            "default_modbus_port": 502, "default_http_port": 80,
            "notes": "Modular power analyzer, harmonics up to 127th order.",
        },
        {
            "manufacturer": "Siemens", "model": "Sentron PAC4200",
            "max_harmonics": 64, "supports_rcm": False,
            "supports_temperature": False, "supports_tariffs": True,
            "has_module_slots": True,
            "supported_protocols": ["Modbus TCP", "Modbus RTU"],
            "supported_interfaces": ["Ethernet RJ45", "RS-485"],
            "default_modbus_port": 502,
            "notes": "Supports tariff switching. Two module slots.",
        },
        {
            "manufacturer": "Janitza", "model": "UMG 605",
            "integrated_memory_gb": 0.256, "max_harmonics": 50,
            "supports_rcm": True, "supports_temperature": False,
            "has_module_slots": False,
            "supported_protocols": ["Modbus TCP", "Modbus RTU", "HTTP"],
            "supported_interfaces": ["Ethernet RJ45", "RS-485"],
            "notes": "Compact DIN-rail power quality analyzer.",
        },
    ]
    out = {}
    for t in catalog:
        key = f"{t['manufacturer']} {t['model']}"
        existing = db.query(DeviceType).filter_by(
            manufacturer=t["manufacturer"], model=t["model"]
        ).first()
        if existing:
            print(f"  ~ {key} already exists")
            out[key] = existing
            continue
        dt = DeviceType(**t)
        db.add(dt)
        db.flush()
        out[key] = dt
        print(f"  + {key}")
    db.commit()
    return out


# ---------------------------------------------------------------------------
# Customers and locations
# ---------------------------------------------------------------------------
def seed_customers_and_locations(db: Session) -> tuple[dict, dict]:
    print("\nSeeding customers and locations...")
    data = [
        {
            "company_name": "Stadtwerke München GmbH",
            "contact_email": "service@swm.de",
            "contact_phone": "+49 89 2361 0",
            "locations": [
                {"name": "Hauptverwaltung", "address": "Emmy-Noether-Str. 2",
                 "city": "München", "postal_code": "80287", "country": "Germany"},
                {"name": "Heizkraftwerk Süd", "address": "Schäftlarnstr. 156",
                 "city": "München", "postal_code": "81371", "country": "Germany"},
            ],
        },
        {
            "company_name": "Fraunhofer ISE",
            "contact_email": "info@ise.fraunhofer.de",
            "contact_phone": "+49 761 4588 0",
            "locations": [
                {"name": "Hauptgebäude", "address": "Heidenhofstr. 2",
                 "city": "Freiburg", "postal_code": "79110", "country": "Germany"},
                {"name": "Outdoor Test Facility", "address": "Berliner Allee 110",
                 "city": "Freiburg", "postal_code": "79110", "country": "Germany"},
            ],
        },
        {
            "company_name": "EnBW Energie Baden-Württemberg AG",
            "contact_email": "kontakt@enbw.com",
            "contact_phone": "+49 721 63 00",
            "locations": [
                {"name": "Zentrale Karlsruhe", "address": "Durlacher Allee 93",
                 "city": "Karlsruhe", "postal_code": "76131", "country": "Germany"},
                {"name": "Umspannwerk Stuttgart-Ost", "address": "Hackstr. 22",
                 "city": "Stuttgart", "postal_code": "70190", "country": "Germany"},
            ],
        },
        {
            "company_name": "Daimler Truck AG",
            "contact_email": "info@daimlertruck.com",
            "contact_phone": "+49 711 17 0",
            "locations": [
                {"name": "Werk Wörth", "address": "Daimlerstr. 1",
                 "city": "Wörth am Rhein", "postal_code": "76744", "country": "Germany"},
            ],
        },
    ]
    customers_map, locations_map = {}, {}
    for c in data:
        customer = db.query(Customer).filter_by(company_name=c["company_name"]).first()
        if not customer:
            customer = Customer(
                company_name=c["company_name"],
                contact_email=c["contact_email"],
                contact_phone=c["contact_phone"],
            )
            db.add(customer)
            db.flush()
            print(f"  + {c['company_name']}")
        else:
            print(f"  ~ {c['company_name']} exists")
        customers_map[c["company_name"]] = customer

        for loc in c["locations"]:
            location = db.query(Location).filter_by(
                customer_id=customer.id, name=loc["name"]
            ).first()
            if not location:
                location = Location(customer_id=customer.id, **loc)
                db.add(location)
                db.flush()
                print(f"    + Location: {loc['name']} ({loc['city']})")
            locations_map[(c["company_name"], loc["name"])] = location
    db.commit()
    return customers_map, locations_map


# ---------------------------------------------------------------------------
# Devices, interfaces, modules
# ---------------------------------------------------------------------------
def seed_devices(db: Session, types: dict, locs: dict):
    print("\nSeeding devices...")
    now = datetime.now(timezone.utc)

    # Shorthand references
    j801 = types["Janitza UMG 801"]
    sp = types["Siemens Sentron PAC4200"]
    j605 = types["Janitza UMG 605"]

    L = locs  # location lookup

    devices = [
        # Stadtwerke München - Hauptverwaltung
        {"sn": "JNZ-801-001", "mac": "AA:BB:CC:01:00:01", "type": j801, "loc": L[("Stadtwerke München GmbH", "Hauptverwaltung")],
         "ip": "10.10.1.10", "gateway": "10.10.1.1", "subnet": "255.255.255.0",
         "slave": 1, "baud": 19200, "fw": "3.4.2", "health": "ok",
         "installed_days_ago": 400, "last_seen_hours_ago": 0},
        {"sn": "JNZ-801-002", "mac": "AA:BB:CC:01:00:02", "type": j801, "loc": L[("Stadtwerke München GmbH", "Hauptverwaltung")],
         "ip": "10.10.1.11", "slave": 2, "fw": "3.4.2", "health": "ok",
         "installed_days_ago": 400, "last_seen_hours_ago": 0},
        # Stadtwerke München - Heizkraftwerk
        {"sn": "JNZ-801-003", "mac": "AA:BB:CC:01:01:01", "type": j801, "loc": L[("Stadtwerke München GmbH", "Heizkraftwerk Süd")],
         "ip": "10.10.2.10", "slave": 1, "fw": "3.4.1", "health": "warning",
         "installed_days_ago": 350, "last_seen_hours_ago": 6,
         "notes": "Intermittent connectivity, firmware update recommended"},
        {"sn": "SMS-PAC-001", "mac": "AA:BB:CC:01:01:02", "type": sp, "loc": L[("Stadtwerke München GmbH", "Heizkraftwerk Süd")],
         "ip": "10.10.2.11", "slave": 2, "fw": "2.1.5", "health": "ok",
         "installed_days_ago": 300, "last_seen_hours_ago": 0},
        # Fraunhofer ISE - Main
        {"sn": "JNZ-801-004", "mac": "AA:BB:CC:02:00:01", "type": j801, "loc": L[("Fraunhofer ISE", "Hauptgebäude")],
         "ip": "172.16.1.10", "slave": 1, "fw": "3.4.2", "health": "ok",
         "installed_days_ago": 180, "last_seen_hours_ago": 0},
        {"sn": "JNZ-605-001", "mac": "AA:BB:CC:02:00:02", "type": j605, "loc": L[("Fraunhofer ISE", "Hauptgebäude")],
         "ip": "172.16.1.11", "slave": 2, "fw": "2.8.0", "health": "ok",
         "installed_days_ago": 180, "last_seen_hours_ago": 0},
        # Fraunhofer ISE - Outdoor (offline device for visual interest)
        {"sn": "JNZ-801-005", "mac": "AA:BB:CC:02:01:01", "type": j801, "loc": L[("Fraunhofer ISE", "Outdoor Test Facility")],
         "ip": "172.16.2.10", "slave": 1, "fw": "3.4.0", "health": "error",
         "installed_days_ago": 90, "last_seen_hours_ago": 48,
         "notes": "Offline 2 days, weather-related fault suspected"},
        # EnBW - Zentrale
        {"sn": "SMS-PAC-002", "mac": "AA:BB:CC:03:00:01", "type": sp, "loc": L[("EnBW Energie Baden-Württemberg AG", "Zentrale Karlsruhe")],
         "ip": "192.168.10.10", "slave": 1, "fw": "2.1.5", "health": "ok",
         "installed_days_ago": 250, "last_seen_hours_ago": 0},
        {"sn": "SMS-PAC-003", "mac": "AA:BB:CC:03:00:02", "type": sp, "loc": L[("EnBW Energie Baden-Württemberg AG", "Zentrale Karlsruhe")],
         "ip": "192.168.10.11", "slave": 2, "fw": "2.1.5", "health": "ok",
         "installed_days_ago": 250, "last_seen_hours_ago": 0},
        # EnBW - Umspannwerk
        {"sn": "JNZ-801-006", "mac": "AA:BB:CC:03:01:01", "type": j801, "loc": L[("EnBW Energie Baden-Württemberg AG", "Umspannwerk Stuttgart-Ost")],
         "ip": "192.168.20.10", "slave": 1, "fw": "3.4.2", "health": "ok",
         "installed_days_ago": 120, "last_seen_hours_ago": 0},
        # Daimler Truck - Werk Wörth
        {"sn": "SMS-PAC-004", "mac": "AA:BB:CC:04:00:01", "type": sp, "loc": L[("Daimler Truck AG", "Werk Wörth")],
         "ip": "10.50.1.10", "slave": 1, "fw": "2.1.4", "health": "warning",
         "installed_days_ago": 500, "last_seen_hours_ago": 12,
         "notes": "Firmware one version behind"},
        {"sn": "JNZ-605-002", "mac": "AA:BB:CC:04:00:02", "type": j605, "loc": L[("Daimler Truck AG", "Werk Wörth")],
         "ip": "10.50.1.11", "slave": 2, "fw": "2.8.0", "health": "ok",
         "installed_days_ago": 500, "last_seen_hours_ago": 0},
    ]

    devices_map = {}
    for d in devices:
        if db.query(Device).filter_by(serial_number=d["sn"]).first():
            print(f"  ~ {d['sn']} exists")
            devices_map[d["sn"]] = db.query(Device).filter_by(serial_number=d["sn"]).first()
            continue
        device = Device(
            device_type_id=d["type"].id,
            location_id=d["loc"].id,
            serial_number=d["sn"],
            mac_address=d["mac"],
            ip_address=d.get("ip"),
            gateway=d.get("gateway"),
            subnet_mask=d.get("subnet"),
            modbus_slave_id=d.get("slave"),
            baud_rate=d.get("baud"),
            firmware_version=d.get("fw"),
            health_status=d.get("health", "ok"),
            last_seen_at=now - timedelta(hours=d.get("last_seen_hours_ago", 0)),
            installation_date=now - timedelta(days=d["installed_days_ago"]),
            notes=d.get("notes"),
        )
        db.add(device)
        db.flush()
        devices_map[d["sn"]] = device
        print(f"  + {d['sn']}  ({d['type'].manufacturer} {d['type'].model} @ {d['loc'].name})")
    db.commit()

    # Interfaces: L1/L2/L3 + RS-485 on every device
    print("\nSeeding device interfaces...")
    standard_ports = [
        ("L1", "Analog", "Voltage"),
        ("L2", "Analog", "Voltage"),
        ("L3", "Analog", "Voltage"),
        ("RS-485", "Serial", None),
    ]
    iface_count = 0
    for dev in devices_map.values():
        for port_name, iface_type, meas_type in standard_ports:
            if db.query(DeviceInterface).filter_by(device_id=dev.id, port_name=port_name).first():
                continue
            db.add(DeviceInterface(
                device_id=dev.id, port_name=port_name,
                interface_type=iface_type, measurement_type=meas_type,
                is_active=True,
            ))
            iface_count += 1
    db.commit()
    print(f"  + {iface_count} interfaces added")

    # Modules on selected devices
    print("\nSeeding device modules...")
    modules = [
        ("JNZ-801-001", 1, "PAC RS485 expansion"),
        ("JNZ-801-001", 2, "PAC 4DI/2DO"),
        ("JNZ-801-003", 1, "PAC RS485 expansion"),
        ("SMS-PAC-001", 1, "PAC 4DI/2DO"),
        ("SMS-PAC-002", 1, "PAC RS485 expansion"),
        ("SMS-PAC-004", 1, "PAC 4DI/2DO"),
        ("SMS-PAC-004", 2, "PAC RS485 expansion"),
    ]
    mod_count = 0
    for sn, slot, mod_type in modules:
        dev = devices_map.get(sn)
        if not dev:
            continue
        if db.query(DeviceModule).filter_by(device_id=dev.id, slot_number=slot).first():
            continue
        db.add(DeviceModule(device_id=dev.id, slot_number=slot, module_type=mod_type))
        mod_count += 1
    db.commit()
    print(f"  + {mod_count} modules added")


# ---------------------------------------------------------------------------
# Services
# ---------------------------------------------------------------------------
def seed_services(db: Session, customers: dict):
    print("\nSeeding service contracts...")
    today = date.today()
    contracts = [
        ("Stadtwerke München GmbH", "Premium Support",
         "24/7 phone and on-site service for critical sites",
         today - timedelta(days=365), None, True),
        ("Stadtwerke München GmbH", "Annual Maintenance",
         "Scheduled inspections twice per year",
         today - timedelta(days=180), today + timedelta(days=185), True),
        ("Fraunhofer ISE", "Data Hosting",
         "Cloud storage for measurement archive",
         today - timedelta(days=200), None, True),
        ("Fraunhofer ISE", "Firmware Updates",
         "Managed firmware update service",
         today - timedelta(days=200), None, True),
        ("EnBW Energie Baden-Württemberg AG", "Premium Support",
         "24/7 enterprise SLA",
         today - timedelta(days=400), None, True),
        ("EnBW Energie Baden-Württemberg AG", "Custom Reporting",
         "Monthly KPI reports — contract concluded",
         today - timedelta(days=400), today - timedelta(days=30), False),
        ("Daimler Truck AG", "Annual Maintenance",
         "Yearly device check-up",
         today - timedelta(days=300), today + timedelta(days=65), True),
    ]
    for company, svc_type, desc, start, end, active in contracts:
        customer = customers[company]
        if db.query(Service).filter_by(customer_id=customer.id, service_type=svc_type).first():
            print(f"  ~ {company} — {svc_type} exists")
            continue
        db.add(Service(
            customer_id=customer.id,
            service_type=svc_type,
            description=desc,
            start_date=start,
            end_date=end,
            is_active=active,
        ))
        print(f"  + {company} — {svc_type}")
    db.commit()


# ---------------------------------------------------------------------------
def main():
    print("=" * 60)
    print("Fleet Management Platform — Demo Data Seeder")
    print("=" * 60)

    db = SessionLocal()
    try:
        seed_users(db)
        types = seed_device_types(db)
        customers, locations = seed_customers_and_locations(db)
        seed_devices(db, types, locations)
        seed_services(db, customers)
        print("\n" + "=" * 60)
        print("Seeding complete.")
        print("=" * 60)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()