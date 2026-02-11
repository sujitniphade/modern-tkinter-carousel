"""
connection/device_connector.py
Device connection and communication
"""

import socket
import threading
import time
import contextlib
from typing import Optional, Tuple, Callable, List
    # Use config timeout
from login.config_manager import config_manager
class OptimizedDeviceConnector:
    """Device connector with FIXED threading"""
    
    def __init__(self, config):
        self.config = config
        self.socket: Optional[socket.socket] = None
        self.lock = threading.RLock()
        self.connected = False
        self.last_reconnect = 0
        self.reconnect_count = 0
        self.device_id = None
        self.last_successful_read = time.time()
        self.connection_lost_time = None
        self.consecutive_failures = 0
        self.max_consecutive_failures = 8
        self.gain_sent = False
        self.connection_callbacks = []
        self.gain_factor = 100
        self.last_gain_response = None

    def add_connection_callback(self, callback: Callable):
        """Add connection status callback"""
        self.connection_callbacks.append(callback)

    def _notify_connection_change(self, connected: bool):
        """Notify connection change"""
        for callback in self.connection_callbacks:
            try:
                callback(connected)
            except Exception as e:
                print(f"❌ Connection callback error: {e}")

    def close(self):
        """✅ FIXED: Complete cleanup"""
        try:
            with self.lock:
                self.connected = False
                self.gain_sent = False
                
                # Close socket
                if self.socket:
                    with contextlib.suppress(Exception):
                        self.socket.shutdown(socket.SHUT_RDWR)
                    with contextlib.suppress(Exception):
                        self.socket.close()
                    self.socket = None
                
                # ✅ Notify connection change
                self._notify_connection_change(False)
                
            print(f"✅ {self.config.device_ip}: Connection closed")
            
        except Exception as e:
            print(f"❌ Close error: {e}")

    def connect(self) -> Tuple[bool, Optional[str]]:
        """Connect to device"""
        self.close()
        
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            
        
            perf_config = config_manager.get_performance_config()
            s.settimeout(perf_config.connection_timeout)
            
            print(f"🔌 Connecting to {self.config.device_ip}:{self.config.device_port}...")
            
            try:
                s.connect((self.config.device_ip, self.config.device_port))
            except socket.timeout:
                print(f"⏱️ Connection timeout for {self.config.device_ip}")
                s.close()
                return False, None
            except ConnectionRefusedError:
                print(f"🚫 Connection refused by {self.config.device_ip}")
                s.close()
                return False, None
            except OSError as e:
                print(f"❌ OS Error connecting to {self.config.device_ip}: {e}")
                s.close()
                return False, None
            
            with self.lock:
                self.socket = s
                self.connected = True
                self.reconnect_count = 0
                self.consecutive_failures = 0
                self.last_successful_read = time.time()
                self.connection_lost_time = None
                self.gain_sent = False
            
            print(f"✅ Connected to {self.config.device_ip}")
            
            device_id = f"{self.config.device_ip}:{self.config.device_port}"
            self.device_id = device_id
            
            self._notify_connection_change(True)
            
            return True, device_id
            
        except Exception as e:
            print(f"❌ Connection failed for {self.config.device_ip}: {e}")
            with contextlib.suppress(Exception):
                if 's' in locals():
                    s.close()
            
            self.connected = False
            self._notify_connection_change(False)
            return False, None

    def send_gain_once(self) -> bool:
        """Send GaiN:1 command ONCE when monitoring starts"""
        if self.gain_sent:
            return True
        
        try:
            cmd = "SET GaiN:1\r\n"
            command_bytes = cmd.encode('ascii')
            
            with self.lock:
                if not self.socket:
                    return False
                
                self.socket.settimeout(1.5)
                self.socket.sendall(command_bytes)
                response = self.socket.recv(self.config.buffer_size)
            
            self.gain_sent = True
            self.gain_factor = 1
            print(f"✅ GaiN:1 sent to {self.config.device_ip} (gain_factor={self.gain_factor})")
            return True
            
        except Exception as e:
            print(f"❌ GaiN:1 error: {e}")
            return False

    def send_gain_command(self, gain_command: str) -> Tuple[bool, Optional[str]]:
        """Send specific gain command"""
        try:
            if "SET GaiN:" in gain_command:
                try:
                    gain_value = int(gain_command.split(":")[1])
                    self.gain_factor = gain_value
                    print(f"📊 Gain factor updated to: {self.gain_factor}")
                except (ValueError, IndexError):
                    pass
            
            cmd = f"{gain_command}\r\n"
            command_bytes = cmd.encode('ascii')
            
            with self.lock:
                if not self.socket:
                    return False, "Socket not available"
                
                self.socket.settimeout(2.0)
                self.socket.sendall(command_bytes)
                
                try:
                    response = self.socket.recv(self.config.buffer_size)
                    ascii_response = response.decode('ascii', errors='ignore').strip()
                    return True, ascii_response
                except socket.timeout:
                    return False, "Timeout waiting for response"
                
        except Exception as e:
            print(f"❌ Send gain command error: {e}")
            return False, str(e)

    def query_gain(self) -> Tuple[bool, Optional[str]]:
        """Query current gain setting"""
        try:
            cmd = "SET GaiN:?\r\n"
            command_bytes = cmd.encode('ascii')
            
            with self.lock:
                if not self.socket:
                    return False, "Socket not available"
                
                self.socket.settimeout(2.0)
                self.socket.sendall(command_bytes)
                
                try:
                    response = self.socket.recv(self.config.buffer_size)
                    ascii_response = response.decode('ascii', errors='ignore').strip()
                    self.last_gain_response = ascii_response
                    
                    if ascii_response and "GaiN:" in ascii_response:
                        try:
                            gain_str = ascii_response.split(":")[1]
                            self.gain_factor = int(gain_str)
                            print(f"📊 Current gain factor from device: {self.gain_factor}")
                        except (ValueError, IndexError):
                            pass
                    
                    return True, ascii_response
                except socket.timeout:
                    return False, "Timeout waiting for response"
                
        except Exception as e:
            print(f"❌ Query gain error: {e}")
            return False, str(e)

    def send_command(self) -> Tuple[Optional[bytes], float, bool]:
        """Send REaD DaTa command with inline reconnection"""
        if not self.socket or not self.connected:
            current_time = time.time()
            backoff_time = min(10.0, 2.0 * (1.5 ** self.reconnect_count))
            
            if current_time - self.last_reconnect > backoff_time:
                self.last_reconnect = current_time
                print(f"🔄 Inline reconnecting to {self.config.device_ip}...")
                
                success, _ = self.connect()
                if success:
                    self.reconnect_count = 0
                    self.consecutive_failures = 0
                    self.send_gain_once()
                else:
                    self.reconnect_count += 1
            
            return None, 0.0, False
        
        try:
            cmd = self.config.command.strip() + "\r\n"
            command_bytes = cmd.encode('ascii')
            start_time = time.perf_counter()
            
            with self.lock:
                if not self.socket:
                    return None, 0.0, False
                
                self.socket.settimeout(1.2)
                self.socket.sendall(command_bytes)
                response = self.socket.recv(self.config.buffer_size)
            
            response_time_ms = (time.perf_counter() - start_time) * 1000
            self.last_successful_read = time.time()
            self.consecutive_failures = 0
            
            return response, response_time_ms, True
            
        except socket.timeout:
            self.consecutive_failures += 1
            if self.consecutive_failures >= self.max_consecutive_failures:
                self._handle_connection_loss()
            return None, 0.0, False
            
        except Exception as e:
            self.consecutive_failures += 1
            self._handle_connection_loss()
            return None, 0.0, False
        
    def _handle_connection_loss(self):
        """Handle connection loss"""
        with self.lock:
            if not self.connection_lost_time:
                self.connection_lost_time = time.time()
                print(f"🔌 Connection lost: {self.config.device_ip}")
                self._notify_connection_change(False)
            
            self.connected = False
            self.gain_sent = False
            if self.socket:
                with contextlib.suppress(Exception):
                    self.socket.shutdown(socket.SHUT_RDWR)
                with contextlib.suppress(Exception):
                    self.socket.close()
                self.socket = None