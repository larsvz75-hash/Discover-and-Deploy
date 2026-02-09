import json
import os
from jinja2 import Environment, FileSystemLoader
from netmiko import ConnectHandler
from dotenv import load_dotenv
from datetime import datetime

HOME = os.path.expanduser("~")
TEMPLATE_DIR = os.path.join(HOME, "templates")
DATA_DIR = os.path.join(HOME, "data")
REPORT_DIR = os.path.join(HOME, "reports")

INVENTORY_FILE = os.path.join(DATA_DIR, "switch_inventory.json")

os.makedirs(REPORT_DIR, exist_ok=True)

env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
template = env.get_template("base_config.j2")

load_dotenv()
USERNAME = os.getenv("USERNAME")
PASSWORD = os.getenv("PASSWORD")




# -------------------------------
# Inventory laden
# -------------------------------
with open(INVENTORY_FILE) as f:
    inventory = json.load(f)

print(type(inventory))
print(inventory)

def get_interfaces_with_vlan(device, vlan_id):
    return [
        intf["interface"]
        for intf in device["interfaces"]
        if intf["vlan"] == str(vlan_id)
    ]

def generate_vlan_change_config(interfaces, new_vlan):
    lines = []
    for intf in interfaces:
        lines.append(f"interface {intf}")
        lines.append(f" switchport access vlan {new_vlan}")
        lines.append("!")
    return "\n".join(lines)



# -------------------------------
# Config pushen
# -------------------------------
from netmiko import ConnectHandler

def push_vlan_change(device, config):
    conn = ConnectHandler(
        device_type="cisco_ios",
        host=device["ip"],
        port=device["port"],
        username=USERNAME,
        password=PASSWORD
    )

    output = conn.send_config_set(config.splitlines(), exit_config_mode=False)
    conn.exit_config_mode()
    conn.save_config()
    conn.disconnect()

    return output



# -------------------------------
# Alle switches configureren
# -------------------------------

for device in inventory:
    interfaces_to_change = get_interfaces_with_vlan(device, 13)

    if not interfaces_to_change:
        print(f"Geen VLAN 13 interfaces op {device['ip']}:{device['port']}")
        continue

    config = generate_vlan_change_config(interfaces_to_change, 666)

    print(f"\n--- VLAN wijziging voor {device['ip']}:{device['port']} ---")
    print(config)

    output = push_vlan_change(device, config)
    print(output)
