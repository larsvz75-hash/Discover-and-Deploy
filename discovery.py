import yaml
import json
import os
from netmiko import ConnectHandler
from dotenv import load_dotenv
import re   # ← nodig voor normalize_interface()


# -------------------------------
# Interface normalizer
# -------------------------------
def normalize_interface(name):
    if not name.startswith("Gi"):
        return None
    match = re.match(r"Gi(.+)", name)
    if not match:
        return None
    return f"GigabitEthernet{match.group(1)}"


HOME = os.path.expanduser("~")
SWITCH_FILE = os.path.join(HOME, "switches.yaml")
DATA_DIR = os.path.join(HOME, "data")
INVENTORY_FILE = os.path.join(DATA_DIR, "switch_inventory.json")

os.makedirs(DATA_DIR, exist_ok=True)

load_dotenv()
USERNAME = os.getenv("USERNAME")
PASSWORD = os.getenv("PASSWORD")


# -------------------------------
# Switch-lijst inlezen
# -------------------------------
with open(SWITCH_FILE) as f:
    switches = yaml.safe_load(f)

inventory = []


def discover_interfaces(conn):
    status_output = conn.send_command("show interfaces status")
    interfaces = {}

    for line in status_output.splitlines():
        parts = line.split()
        if len(parts) < 4:
            continue

        raw_intf = parts[0]
        intf = normalize_interface(raw_intf)
        if intf is None:
            continue

        status = parts[1]
        vlan = parts[2]

        interfaces[intf] = {
            "interface": intf,
            "status": status,
            "vlan": vlan,
            "active": status == "connected"
        }

    vlan_output = conn.send_command("show vlan brief")
    vlan_map = {}

    for line in vlan_output.splitlines():
        if line and line[0].isdigit():
            parts = line.split()
            vlan_id = parts[0]

            if len(parts) > 3:
                intf_list = " ".join(parts[3:])
                intf_list = intf_list.replace(",", "").split()
                vlan_map[vlan_id] = intf_list

    for vlan_id, intf_list in vlan_map.items():
        for raw_intf in intf_list:
            norm = normalize_interface(raw_intf)
            if norm and norm in interfaces:
                interfaces[norm]["vlan"] = vlan_id

    return list(interfaces.values())



# -------------------------------
# Discovery uitvoeren
# -------------------------------
for sw in switches:
    print(f"Uitlezen van {sw['ip']}:{sw['port']}")

    try:
        conn = ConnectHandler(
            device_type="cisco_ios",
            host=sw["ip"],
            port=sw["port"],
            username=USERNAME,
            password=PASSWORD
        )

        interfaces = discover_interfaces(conn)
        conn.disconnect()

        sw["interfaces"] = interfaces
        inventory.append(sw)

    except Exception as e:
        print(f"Fout bij {sw['ip']}:{sw['port']}: {e}")

# -------------------------------
# Inventory opslaan
# -------------------------------
with open(INVENTORY_FILE, "w") as f:
    json.dump(inventory, f, indent=4)

print(f"\n📄 Inventory opgeslagen in: {INVENTORY_FILE}")

