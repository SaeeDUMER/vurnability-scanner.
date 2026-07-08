import tkinter as tk
from tkinter import ttk
import threading
import socket
import subprocess
import re
from concurrent.futures import ThreadPoolExecutor

# ---------------- CONFIG ----------------
PORTS = [21,22,23,53,80,110,139,443,445,3306,3389,8080]

devices = []


# ---------------- FAST PING ----------------
def ping(ip):
    try:
        return subprocess.run(
            ["ping", "-n", "1", "-w", "250", ip],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        ).returncode == 0
    except:
        return False


# ---------------- DEVICE NAME ----------------
def get_name(ip):
    try:
        return socket.gethostbyaddr(ip)[0]
    except:
        return "Unknown"


# ---------------- MAC + VENDOR ----------------
def get_mac_vendor(ip):
    try:
        arp = subprocess.check_output(["arp", "-a"], text=True)

        mac = None
        for line in arp.splitlines():
            if ip in line:
                parts = line.split()
                for p in parts:
                    if re.match(r"^[0-9a-fA-F:-]{17}$", p):
                        mac = p
                        break

        if not mac:
            return "Unknown", "Unknown"

        oui = mac.upper().replace("-", ":")[0:8]

        vendors = {
            "00:1A:79": "Apple",
            "FC:FB:FB": "Samsung",
            "B8:27:EB": "Raspberry Pi",
            "3C:52:82": "Dell",
            "00:50:56": "VMware"
        }

        return mac, vendors.get(oui, "Unknown Vendor")

    except:
        return "Unknown", "Unknown"


# ---------------- FAST PORT SCAN ----------------
def scan_ports(ip):
    open_ports = []

    def check(port):
        try:
            s = socket.socket()
            s.settimeout(0.15)
            s.connect((ip, port))
            s.close()
            return port
        except:
            return None

    with ThreadPoolExecutor(max_workers=20) as exe:
        results = exe.map(check, PORTS)

    for r in results:
        if r:
            open_ports.append(r)

    return open_ports


# ---------------- SCAN DEVICE ----------------
def scan_device(ip):
    if not ping(ip):
        return None

    name = get_name(ip)
    mac, vendor = get_mac_vendor(ip)
    ports = scan_ports(ip)

    return (ip, name, mac, vendor, ports)


# ---------------- MAIN SCAN ----------------
def scan_network():
    global devices
    devices = []

    table.delete(*table.get_children())
    details.delete("1.0", tk.END)

    base = ip_entry.get()
    start = int(start_entry.get())
    end = int(end_entry.get())

    ip_list = [f"{base}.{i}" for i in range(start, end + 1)]

    status.set("Running FAST SOC Scan...")

    with ThreadPoolExecutor(max_workers=50) as exe:
        results = exe.map(scan_device, ip_list)

    for r in results:
        if r:
            devices.append(r)
            ip, name, mac, vendor, ports = r

            table.insert("", "end",
                         values=(ip, name, mac, vendor, len(ports)))

    status.set("SCAN COMPLETE ✔")
    show_details()


# ---------------- DETAILS ----------------
def show_details():
    details.delete("1.0", tk.END)

    for ip, name, mac, vendor, ports in devices:
        details.insert(tk.END, f"\nDEVICE: {ip}\n")
        details.insert(tk.END, f"NAME: {name}\n")
        details.insert(tk.END, f"MAC: {mac}\n")
        details.insert(tk.END, f"VENDOR: {vendor}\n")
        details.insert(tk.END, f"OPEN PORTS: {ports}\n")
        details.insert(tk.END, "-"*40 + "\n")


# ---------------- UI ----------------
root = tk.Tk()
root.title("FAST SOC NETWORK INVENTORY")
root.geometry("1150x650")
root.configure(bg="#0b0f14")


tk.Label(root,
         text="FAST SOC NETWORK INTELLIGENCE DASHBOARD",
         font=("Arial", 16, "bold"),
         fg="#00ffcc",
         bg="#0b0f14").pack(pady=10)


status = tk.StringVar()
status.set("READY")

tk.Label(root, textvariable=status,
         fg="white", bg="#0b0f14").pack()


# INPUT
top = tk.Frame(root, bg="#0b0f14")
top.pack()

ip_entry = tk.Entry(top, width=25)
ip_entry.insert(0, "192.168.1")
ip_entry.grid(row=0, column=0, padx=10)

start_entry = tk.Entry(top, width=5)
start_entry.insert(0, "1")
start_entry.grid(row=0, column=1)

end_entry = tk.Entry(top, width=5)
end_entry.insert(0, "50")
end_entry.grid(row=0, column=2)

tk.Button(top,
          text="START FAST SCAN",
          bg="#00ffcc",
          fg="black",
          command=lambda: threading.Thread(target=scan_network, daemon=True).start()
          ).grid(row=0, column=3, padx=10)


# MAIN
main = tk.Frame(root, bg="#0b0f14")
main.pack(fill="both", expand=True)


# TABLE
table = ttk.Treeview(main,
                     columns=("IP", "NAME", "MAC", "VENDOR", "PORTS"),
                     show="headings")

for c in ("IP", "NAME", "MAC", "VENDOR", "PORTS"):
    table.heading(c, text=c)
    table.column(c, width=180)

table.pack(side="left", fill="both", expand=True)


# DETAILS
details = tk.Text(main, bg="black", fg="lime", width=50)
details.pack(side="right", fill="both", expand=True)


root.mainloop()