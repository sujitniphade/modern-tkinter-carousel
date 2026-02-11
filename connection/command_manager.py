"""
connection/command_manager.py
Command management and device communication utilities
"""

import socket
from typing import Tuple

class CommandManager:
    """Manage device commands with IP and query handling"""

    BUILTIN_COMMANDS = {
        "*IDN?": "*IDN?",
        "REaD DaTa": "REaD DaTa",
        "REaD VO": "REaD VO",
        "REaD TemP": "REaD TemP",
        "REaD locals": "REaD locals",
        "SET GaiN:?": "SET GaiN:?"
    }

    GAIN_COMMANDS = ["SET GaiN:1", "SET GaiN:10", "SET GaiN:100"]

    @staticmethod
    def send_custom_command(ip: str, port: int, command: str, timeout: float = 2.0) -> Tuple[bool, str]:
        """Send custom command to device"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            sock.connect((ip, port))
            
            cmd_bytes = f"{command}\r\n".encode('ascii')
            sock.sendall(cmd_bytes)
            
            response = sock.recv(4096)
            sock.close()
            
            hex_response = ' '.join(f'{b:02X}' for b in response)
            ascii_response = response.decode('ascii', errors='ignore').strip()
            
            return True, f"Command: {command}\nIP: {ip}:{port}\nHex Response: {hex_response}\nASCII Response: {ascii_response}"
            
        except socket.timeout:
            return False, f"Timeout connecting to {ip}:{port}"
        except ConnectionRefusedError:
            return False, f"Connection refused by {ip}:{port}"
        except Exception as e:
            return False, f"Error: {str(e)}"

    @staticmethod
    def check_device_status(ip: str, port: int, timeout: float = 1.0) -> Tuple[bool, str]:
        """Check if device is online"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((ip, port))
            sock.close()
            
            if result == 0:
                return True, f"{ip}:{port} - Online ✓"
            else:
                return False, f"{ip}:{port} - Offline ✗"
        except:
            return False, f"{ip}:{port} - Error checking"