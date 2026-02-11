"""
Database Connection Pool with MariaDB
"""

import mariadb
import threading
from contextlib import contextmanager
from typing import Optional, Dict, Any
import time
import traceback
from login.config_manager import config_manager

class DatabaseConnectionPool:
    """MariaDB connection pool with health checking"""
    
    def __init__(self, pool_name: str = "main", pool_size: int = 3):
        self.pool_name = pool_name
        self.pool_size = pool_size
        self.connections = []
        self.lock = threading.Lock()
        self.initialized = False
        self.last_health_check = time.time()
        self.connection_stats = {
            'created': 0,
            'released': 0,
            'errors': 0,
            'active': 0
        }
        
        # Get database config from config manager
        self.db_config = self._get_db_config()
        
        self._initialize_pool()
    
    def _get_db_config(self) -> Dict[str, Any]:
        """Get database configuration from config manager"""
        try:
            db_config = config_manager.get_database_config()
            return {
                'host': db_config.get('host', '10.7.0.252'),
                'user': db_config.get('user', 'root'),
                'password': db_config.get('password', 'redhat'),
                'database': db_config.get('name', 'voltage_readings'),
                'port': db_config.get('port', 3306),
                'autocommit': False,
                'connect_timeout': 5
            }
        except Exception as e:
            print(f"❌ Database config error: {e}")
            return {
                'host': '10.7.0.252',
                'user': 'root',
                'password': 'redhat',
                'database': 'voltage_readings',
                'port': 3306,
                'autocommit': False,
                'connect_timeout': 5
            }
    
    def _initialize_pool(self):
        """Initialize connection pool"""
        try:
            print(f"🔄 Initializing database pool '{self.pool_name}'...")
            
            for i in range(self.pool_size):
                conn = self._create_new_connection()
                if conn:
                    self.connections.append(conn)
                    self.connection_stats['created'] += 1
            
            if self.connections:
                self.initialized = True
                print(f"✅ Database pool '{self.pool_name}' initialized with {len(self.connections)} connections")
            else:
                print(f"❌ Database pool '{self.pool_name}' initialization failed")
                
        except Exception as e:
            print(f"❌ Database pool initialization error: {e}")
            traceback.print_exc()
    
    def _create_new_connection(self) -> Optional[mariadb.Connection]:
        try:
            # ✅ autocommit=True 
            config = self.db_config.copy()
            config['autocommit'] = True  # ✅ CHANGE THIS
            
            conn = mariadb.connect(**config)
            
            cursor = conn.cursor()
            try:
                # ❌ REMOVE: cursor.execute("SET SESSION autocommit=0")
                cursor.execute("SET SESSION unique_checks=0")
                cursor.execute("SET SESSION foreign_key_checks=0")
                
                
                try:
                    cursor.execute("SET GLOBAL innodb_flush_log_at_trx_commit=2")
                    print("✓ Set innodb_flush_log_at_trx_commit=2")
                except mariadb.Error as e:
                    if "Access denied" in str(e):
                        print("⚠️ Cannot set GLOBAL variable (need privileges)")
                    pass
                    
            finally:
                cursor.close()
            
            self.connection_stats['created'] += 1
            return conn
            
        except mariadb.Error as e:
            print(f"❌ MariaDB connection error: {e}")
            self.connection_stats['errors'] += 1
            return None
        except Exception as e:
            print(f"❌ General connection error: {e}")
            self.connection_stats['errors'] += 1
            return None
    
    @contextmanager
    def get_connection(self):
        """Get connection from pool (context manager)"""
        conn = None
        try:
            with self.lock:
                if self.connections:
                    conn = self.connections.pop()
                else:
                    conn = self._create_new_connection()
            
            if conn:
                # Test connection
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.close()
                
                self.connection_stats['active'] += 1
                yield conn
                
        except mariadb.Error as e:
            print(f"❌ Connection error: {e}")
            
            # Try to create new connection
            try:
                new_conn = self._create_new_connection()
                if new_conn:
                    yield new_conn
                    conn = new_conn
                else:
                    raise
            except:
                raise
        finally:
            if conn:
                self.connection_stats['active'] -= 1
                self.connection_stats['released'] += 1
                
                with self.lock:
                    if len(self.connections) < self.pool_size:
                        # Return connection to pool
                        self.connections.append(conn)
                    else:
                        # Close excess connection
                        try:
                            conn.close()
                        except:
                            pass
    
    def get_stats(self) -> Dict[str, Any]:
        """Get connection pool statistics"""
        with self.lock:
            return {
                'pool_name': self.pool_name,
                'pool_size': self.pool_size,
                'available_connections': len(self.connections),
                'total_created': self.connection_stats['created'],
                'total_released': self.connection_stats['released'],
                'total_errors': self.connection_stats['errors'],
                'active_connections': self.connection_stats['active'],
                'initialized': self.initialized
            }
    
    def health_check(self) -> bool:
        """Perform health check on pool"""
        try:
            with self.lock:
                # Test all connections
                healthy_connections = []
                for conn in self.connections:
                    try:
                        cursor = conn.cursor()
                        cursor.execute("SELECT 1")
                        cursor.close()
                        healthy_connections.append(conn)
                    except:
                        try:
                            conn.close()
                        except:
                            pass
                
                self.connections = healthy_connections
                
                # Refill pool if needed
                while len(self.connections) < self.pool_size:
                    new_conn = self._create_new_connection()
                    if new_conn:
                        self.connections.append(new_conn)
                
                self.last_health_check = time.time()
                return True
                
        except Exception as e:
            print(f"❌ Health check error: {e}")
            return False
    
    def close_all(self):
        """Close all connections in pool"""
        try:
            with self.lock:
                print(f"🔌 Closing all connections in pool '{self.pool_name}'...")
                
                while self.connections:
                    conn = self.connections.pop()
                    try:
                        conn.close()
                    except:
                        pass
                
                self.initialized = False
                print(f"✅ All connections closed in pool '{self.pool_name}'")
                
        except Exception as e:
            print(f"❌ Close all connections error: {e}")


# Global connection pool instance
connection_pool = DatabaseConnectionPool(pool_name="main", pool_size=3)