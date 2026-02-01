import socket
import psutil
import os

def get_wsl_ip():
    """Detects the primary eth0 IP of the WSL instance."""
    interfaces = psutil.net_if_addrs()
    if 'eth0' in interfaces:
        for addr in interfaces['eth0']:
            if addr.family == socket.AF_INET:
                return addr.address
    return None

def generate_bridge_command(port=8000):
    wsl_ip = get_wsl_ip()
    if not wsl_ip:
        return "Error: Could not detect WSL IP on eth0."

    powershell_cmd = (
        f'netsh interface portproxy add v4tov4 '
        f'listenport={port} listenaddress=0.0.0.0 '
        f'connectport={port} connectaddress={wsl_ip}'
    )
    
    return powershell_cmd

if __name__ == "__main__":
    print("\n" + "="*60)
    print(" WSL2 NETWORK BRIDGE HELPER")
    print("="*60)
    print("To allow your iPhone to access this server, you must run the following")
    print("command in a Windows PowerShell (Run as Administrator):")
    print("\n" + generate_bridge_command())
    print("\nTo see existing bridges:")
    print("netsh interface portproxy show all")
    print("\nTo remove this bridge later:")
    print(f"netsh interface portproxy delete v4tov4 listenport=8000 listenaddress=0.0.0.0")
    print("="*60 + "\n")
