"""
NetPulse - Network info at a glance
Numpad 7 to toggle
"""

import queue
import os
import socket
import subprocess
import threading
import tkinter as tk
import re

import keyboard
import psutil
import requests

action_queue = queue.Queue()

class NetPulse:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.window = None
        self.loading = False

        self.root.after(100, self.check_queue)

        # Numpad 7 (scan code 71) to toggle
        def on_key(e):
            if e.event_type == 'down' and e.scan_code == 71:
                action_queue.put('toggle')
        keyboard.hook(on_key)

        print("NetPulse running. Numpad 7 to toggle.")

    def check_queue(self):
        try:
            while True:
                msg = action_queue.get_nowait()
                if msg == 'toggle':
                    self.toggle_window()
                elif msg == 'refresh':
                    self.refresh_info()
                elif isinstance(msg, tuple) and msg[0] == 'update':
                    self.update_display(msg[1])
        except queue.Empty:
            pass
        self.root.after(100, self.check_queue)

    def toggle_window(self):
        if self.window and self.window.winfo_viewable():
            self.window.withdraw()
        else:
            self.show_window()

    def show_window(self):
        if self.window is None:
            self.create_window()
        self.window.deiconify()
        self.window.lift()
        self.refresh_info()

    def create_window(self):
        self.window = tk.Toplevel(self.root)
        self.window.title("NetPulse")
        self.window.geometry("400x500")
        self.window.minsize(350, 400)
        self.window.configure(bg='#1a1a2e')
        self.window.attributes('-topmost', True)

        # Header
        header_frame = tk.Frame(self.window, bg='#1a1a2e')
        header_frame.pack(fill='x', padx=15, pady=(15, 10))

        title = tk.Label(header_frame, text="NetPulse",
                        fg='#00d9ff', bg='#1a1a2e', font=('Consolas', 14, 'bold'))
        title.pack(side='left')

        refresh_btn = tk.Button(
            header_frame,
            text="↻ Refresh",
            font=('Consolas', 9),
            bg='#16213e',
            fg='#888',
            activebackground='#00d9ff',
            activeforeground='#1a1a2e',
            relief='flat',
            cursor='hand2',
            padx=10,
            command=lambda: action_queue.put('refresh')
        )
        refresh_btn.pack(side='right')

        # Scrollable content
        container = tk.Frame(self.window, bg='#1a1a2e')
        container.pack(fill='both', expand=True, padx=15, pady=(0, 15))

        canvas = tk.Canvas(container, bg='#1a1a2e', highlightthickness=0)
        scrollbar = tk.Scrollbar(container, orient='vertical', command=canvas.yview)
        self.content_frame = tk.Frame(canvas, bg='#1a1a2e')

        self.content_frame.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.create_window((0, 0), window=self.content_frame, anchor='nw', width=370)
        canvas.configure(yscrollcommand=scrollbar.set)

        def on_mousewheel(e):
            canvas.yview_scroll(int(-1*(e.delta/120)), 'units')
        canvas.bind_all('<MouseWheel>', on_mousewheel)

        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        # Loading label
        self.loading_label = tk.Label(
            self.content_frame,
            text="Loading...",
            fg='#888',
            bg='#1a1a2e',
            font=('Consolas', 11)
        )
        self.loading_label.pack(pady=20)

        self.window.bind('<Escape>', lambda e: self.window.withdraw())
        self.window.protocol("WM_DELETE_WINDOW", self.window.withdraw)

    def refresh_info(self):
        if self.loading:
            return
        self.loading = True

        # Clear content
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        self.loading_label = tk.Label(
            self.content_frame,
            text="Gathering network info...",
            fg='#888',
            bg='#1a1a2e',
            font=('Consolas', 11)
        )
        self.loading_label.pack(pady=20)

        # Gather info in background
        threading.Thread(target=self.gather_info, daemon=True).start()

    def gather_info(self):
        info = {}

        # External IP
        try:
            response = requests.get('https://api.ipify.org?format=json', timeout=5)
            info['external_ip'] = response.json()['ip']
        except:
            info['external_ip'] = "Unavailable"

        # Local IP and hostname
        try:
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            info['hostname'] = hostname
            info['local_ip'] = local_ip
        except:
            info['hostname'] = "Unknown"
            info['local_ip'] = "Unknown"

        # Network interfaces
        info['interfaces'] = []
        try:
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()

            for iface, addr_list in addrs.items():
                iface_info = {'name': iface, 'addresses': [], 'is_up': False}

                if iface in stats:
                    iface_info['is_up'] = stats[iface].isup
                    iface_info['speed'] = stats[iface].speed

                for addr in addr_list:
                    if addr.family == socket.AF_INET:
                        iface_info['addresses'].append(('IPv4', addr.address))
                    elif addr.family == socket.AF_INET6:
                        iface_info['addresses'].append(('IPv6', addr.address[:32] + '...' if len(addr.address) > 32 else addr.address))
                    elif addr.family == psutil.AF_LINK:
                        iface_info['mac'] = addr.address

                info['interfaces'].append(iface_info)
        except Exception as e:
            info['interfaces_error'] = str(e)

        # WiFi info (Windows)
        try:
            result = subprocess.run(
                ['netsh', 'wlan', 'show', 'interfaces'],
                capture_output=True, text=True, timeout=5
            )
            output = result.stdout

            ssid_match = re.search(r'SSID\s*:\s*(.+)', output)
            signal_match = re.search(r'Signal\s*:\s*(\d+)%', output)
            radio_match = re.search(r'Radio type\s*:\s*(.+)', output)
            auth_match = re.search(r'Authentication\s*:\s*(.+)', output)
            channel_match = re.search(r'Channel\s*:\s*(\d+)', output)
            speed_match = re.search(r'Receive rate \(Mbps\)\s*:\s*([\d.]+)', output)

            info['wifi'] = {
                'ssid': ssid_match.group(1).strip() if ssid_match else None,
                'signal': signal_match.group(1) + '%' if signal_match else None,
                'radio': radio_match.group(1).strip() if radio_match else None,
                'auth': auth_match.group(1).strip() if auth_match else None,
                'channel': channel_match.group(1) if channel_match else None,
                'speed': speed_match.group(1) + ' Mbps' if speed_match else None,
            }
        except:
            info['wifi'] = None

        # Network IO
        try:
            io = psutil.net_io_counters()
            info['io'] = {
                'bytes_sent': self.format_bytes(io.bytes_sent),
                'bytes_recv': self.format_bytes(io.bytes_recv),
                'packets_sent': f"{io.packets_sent:,}",
                'packets_recv': f"{io.packets_recv:,}",
            }
        except:
            info['io'] = None

        # DNS servers
        try:
            result = subprocess.run(
                ['ipconfig', '/all'],
                capture_output=True, text=True, timeout=5
            )
            dns_matches = re.findall(r'DNS Servers[^\n]*:\s*([\d.]+)', result.stdout)
            info['dns'] = dns_matches[:4] if dns_matches else []
        except:
            info['dns'] = []

        action_queue.put(('update', info))

    def format_bytes(self, bytes):
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes < 1024:
                return f"{bytes:.1f} {unit}"
            bytes /= 1024
        return f"{bytes:.1f} PB"

    def update_display(self, info):
        self.loading = False

        # Clear loading
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        # Primary IPs section
        self.add_section("Primary")
        self.add_item("External IP", info.get('external_ip', 'Unknown'), highlight=True)
        self.add_item("Local IP", info.get('local_ip', 'Unknown'), highlight=True)
        self.add_item("Hostname", info.get('hostname', 'Unknown'))

        # WiFi section
        if info.get('wifi') and info['wifi'].get('ssid'):
            wifi = info['wifi']
            self.add_section("WiFi")
            self.add_item("SSID", wifi['ssid'], highlight=True)
            if wifi.get('signal'):
                self.add_item("Signal", wifi['signal'])
            if wifi.get('speed'):
                self.add_item("Speed", wifi['speed'])
            if wifi.get('channel'):
                self.add_item("Channel", wifi['channel'])
            if wifi.get('radio'):
                self.add_item("Radio", wifi['radio'])
            if wifi.get('auth'):
                self.add_item("Security", wifi['auth'])

        # Interfaces section
        self.add_section("Interfaces")
        for iface in info.get('interfaces', []):
            if not iface.get('is_up'):
                continue
            if 'Loopback' in iface['name']:
                continue

            status = "🟢" if iface.get('is_up') else "🔴"
            speed = f" ({iface.get('speed', 0)} Mbps)" if iface.get('speed') else ""

            self.add_item(f"{status} {iface['name']}", speed, bold=True)

            if iface.get('mac'):
                self.add_subitem("MAC", iface['mac'])

            for addr_type, addr in iface.get('addresses', []):
                self.add_subitem(addr_type, addr)

        # Network IO
        if info.get('io'):
            io = info['io']
            self.add_section("Traffic (since boot)")
            self.add_item("↑ Sent", io['bytes_sent'])
            self.add_item("↓ Received", io['bytes_recv'])
            self.add_item("Packets ↑", io['packets_sent'])
            self.add_item("Packets ↓", io['packets_recv'])

        # DNS
        if info.get('dns'):
            self.add_section("DNS Servers")
            for dns in info['dns']:
                self.add_item("", dns)

    def add_section(self, title):
        frame = tk.Frame(self.content_frame, bg='#1a1a2e')
        frame.pack(fill='x', pady=(15, 5))

        label = tk.Label(frame, text=title.upper(),
                        fg='#00d9ff', bg='#1a1a2e', font=('Consolas', 10, 'bold'))
        label.pack(anchor='w')

        # Divider
        div = tk.Frame(frame, bg='#16213e', height=1)
        div.pack(fill='x', pady=(3, 0))

    def add_item(self, label, value, highlight=False, bold=False):
        frame = tk.Frame(self.content_frame, bg='#0d1117')
        frame.pack(fill='x', pady=1)

        if label:
            lbl = tk.Label(frame, text=label,
                          fg='#888', bg='#0d1117', font=('Consolas', 10),
                          width=15, anchor='w')
            lbl.pack(side='left', padx=(10, 5), pady=5)

        val_color = '#00ff88' if highlight else '#c9d1d9'
        val_font = ('Consolas', 10, 'bold') if bold else ('Consolas', 10)

        val = tk.Label(frame, text=value,
                      fg=val_color, bg='#0d1117', font=val_font,
                      anchor='w', cursor='hand2')
        val.pack(side='left', fill='x', expand=True, pady=5, padx=(0, 10))

        # Click to copy
        val.bind('<Button-1>', lambda e, v=value: self.copy_value(v))

    def add_subitem(self, label, value):
        frame = tk.Frame(self.content_frame, bg='#0d1117')
        frame.pack(fill='x', pady=0)

        spacer = tk.Label(frame, text="", bg='#0d1117', width=2)
        spacer.pack(side='left')

        lbl = tk.Label(frame, text=label,
                      fg='#555', bg='#0d1117', font=('Consolas', 9),
                      width=13, anchor='w')
        lbl.pack(side='left', padx=(10, 5), pady=2)

        val = tk.Label(frame, text=value,
                      fg='#888', bg='#0d1117', font=('Consolas', 9),
                      anchor='w', cursor='hand2')
        val.pack(side='left', fill='x', expand=True, pady=2, padx=(0, 10))

        val.bind('<Button-1>', lambda e, v=value: self.copy_value(v))

    def copy_value(self, value):
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        print(f"Copied: {value}")

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = NetPulse()
    app.run()
