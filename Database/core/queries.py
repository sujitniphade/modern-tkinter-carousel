"""
Centralized Database Queries Manager
"""

import threading
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple
# from contextlib import contextmanager

from .connection import connection_pool
# from login.config_manager import config_manager


class DatabaseQueryManager:
    """Singleton database query manager"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self._create_tables()
    
    def _migrate_login_logs_table(self):
        """Add user_agent column if it doesn't exist"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                
                # Check if column exists - FIX: Use connection_pool.db_config
                cursor.execute("""
                    SELECT COUNT(*) 
                    FROM information_schema.COLUMNS 
                    WHERE TABLE_SCHEMA = %s 
                    AND TABLE_NAME = 'login_logs' 
                    AND COLUMN_NAME = 'user_agent'
                """, (connection_pool.db_config.get('database', 'voltage_readings'),))  # <-- FIXED
                
                exists = cursor.fetchone()[0] > 0
                
                if not exists:
                    cursor.execute("""
                        ALTER TABLE login_logs 
                        ADD COLUMN user_agent TEXT AFTER ip_address
                    """)
                    conn.commit()
                    print("✅ Added user_agent column to login_logs table")
                
                cursor.close()
        except Exception as e:
            print(f"❌ Migration error: {e}")

    def _create_tables(self):
        """Create all necessary tables"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()              
                
                # Create device_readings table (partitioned)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS device_readings (
                        id BIGINT AUTO_INCREMENT,
                        device_id VARCHAR(50) NOT NULL,  -- <-- Already VARCHAR, this is correct
                        timestamp DATETIME(3) NOT NULL,
                        iteration_number INT NOT NULL,
                        response_time_ms DECIMAL(10, 2),
                        raw_hex_response TEXT NOT NULL,
                        device_status TINYINT DEFAULT 0,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (id, device_id, timestamp),
                        INDEX idx_device_time (device_id, timestamp),
                        INDEX idx_device_status (device_id, device_status),
                        INDEX idx_timestamp (timestamp),
                        INDEX idx_iteration (iteration_number)
                    ) ENGINE=InnoDB 
                    ROW_FORMAT=COMPRESSED 
                    KEY_BLOCK_SIZE=8
                    PARTITION BY RANGE COLUMNS(timestamp) (
                        PARTITION p_202501 VALUES LESS THAN ('2025-02-01 00:00:00'),
                        PARTITION p_202502 VALUES LESS THAN ('2025-03-01 00:00:00'),
                        PARTITION p_202503 VALUES LESS THAN ('2025-04-01 00:00:00'),
                        PARTITION p_future VALUES LESS THAN MAXVALUE
                    );
                """)
                
                # Create device_events table - FIX: Change device_id to VARCHAR
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS device_events (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        device_id VARCHAR(50) NOT NULL,  -- <-- FIXED: Changed from INT to VARCHAR(50)
                        event_type ENUM('CONNECT', 'DISCONNECT', 'ERROR', 'ALERT') NOT NULL,  -- <-- ADDED more types
                        event_time DATETIME(3) NOT NULL,
                        description TEXT,  -- <-- ADDED description field
                        severity ENUM('INFO', 'WARNING', 'ERROR', 'CRITICAL') DEFAULT 'INFO',  -- <-- ADDED severity
                        INDEX idx_device_event (device_id, event_time),
                        INDEX idx_event_type (event_type)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """)
                
                # Create threshold_alerts table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS threshold_alerts (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        device_id VARCHAR(50) NOT NULL,  -- <-- Already VARCHAR, this is correct
                        graph_name VARCHAR(20) NOT NULL,
                        alert_type ENUM('LC_HIGH', 'LC_LOW', 'SPARK_HIGH', 'SPARK_LOW', 'VOLTAGE_HIGH', 
                                    'VOLTAGE_LOW', 'TEMP_HIGH', 'TEMP_LOW', 'SPARK_CROSS_LC') NOT NULL,
                        alert_value DECIMAL(10, 4) NOT NULL,
                        threshold_value DECIMAL(10, 4) NOT NULL,
                        alert_time DATETIME(3) NOT NULL,
                        resolved BOOLEAN DEFAULT FALSE,
                        resolved_at TIMESTAMP NULL,
                        INDEX idx_device_graph (device_id, graph_name),
                        INDEX idx_alert_type (alert_type),
                        INDEX idx_alert_time (alert_time),
                        INDEX idx_resolved (resolved)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """)
                
                conn.commit()
                cursor.close()
                
                print("✅ Database tables created successfully")
                
                # Run migration
                self._migrate_login_logs_table()
                
                # Create default admin user
                self._create_default_admin()
                
        except Exception as e:
            print(f"❌ Create tables error: {e}")
            import traceback
            traceback.print_exc()
            
    
    def _hash_password(self, password: str) -> str:
        """Hash password with salt"""
        salt = secrets.token_hex(16)
        pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return f"{salt}${pwd_hash.hex()}"
    
    def _verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against hash"""
        try:
            salt, stored_hash = password_hash.split('$')
            pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
            return pwd_hash.hex() == stored_hash
        except:
            return False
    
    def _create_default_admin(self):
        """Create default admin user if not exists"""
        try:
            if not self.user_exists('admin'):
                password_hash = self._hash_password('admin123')
                
                with connection_pool.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO users (username, password_hash, full_name, email, role)
                        VALUES (%s, %s, %s, %s, %s)
                    """, ('admin', password_hash, 'System Administrator', 'admin@alcon.com', 'admin'))
                    conn.commit()
                    cursor.close()
                    
                    print("✅ Default admin user created (username: admin, password: admin123)")
        except Exception as e:
            print(f"❌ Create default admin error: {e}")
    
    # ============================================
    # USER MANAGEMENT QUERIES
    # ============================================
    
    def authenticate_user(self, username: str, password: str) -> Tuple[bool, Optional[Dict], str]:
        """Authenticate user"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor(dictionary=True)
                
                # Get user with case-insensitive username
                cursor.execute("""
                    SELECT id, username, password_hash, full_name, email, role, 
                        is_active, login_attempts, locked_until
                    FROM users 
                    WHERE LOWER(username) = LOWER(%s)
                """, (username,))
                
                user = cursor.fetchone()
                
                if not user:
                    cursor.close()
                    return False, None, "Invalid username or password"
                
                # Check if account is locked
                if user['locked_until'] and datetime.now() < user['locked_until']:
                    cursor.close()
                    lock_time = user['locked_until'].strftime('%H:%M:%S')
                    return False, None, f"Account locked until {lock_time}"
                
                # Check if account is active
                if not user['is_active']:
                    cursor.close()
                    return False, None, "Account is disabled"
                
                # Verify password
                if not self._verify_password(password, user['password_hash']):
                    # Increment failed attempts
                    new_attempts = user['login_attempts'] + 1
                    
                    if new_attempts >= 5:
                        # Lock account for 15 minutes
                        locked_until = datetime.now() + timedelta(minutes=15)
                        cursor.execute("""
                            UPDATE users 
                            SET login_attempts = %s, locked_until = %s
                            WHERE id = %s
                        """, (new_attempts, locked_until, user['id']))
                        conn.commit()
                        cursor.close()
                        return False, None, "Too many failed attempts. Account locked for 15 minutes."
                    else:
                        cursor.execute("""
                            UPDATE users 
                            SET login_attempts = %s
                            WHERE id = %s
                        """, (new_attempts, user['id']))
                        conn.commit()
                        cursor.close()
                        return False, None, f"Invalid username or password ({5 - new_attempts} attempts remaining)"
                
                # Success - Reset login attempts and update last login
                cursor.execute("""
                    UPDATE users 
                    SET login_attempts = 0, locked_until = NULL, last_login = NOW()
                    WHERE id = %s
                """, (user['id'],))
                conn.commit()
                
                # Log successful login - FIXED: Pass default values for ip and user_agent
                try:
                    self._log_login(user['id'], username, True, 
                                ip_address='127.0.0.1',  # <-- FIXED: Default IP
                                user_agent='Desktop App')  # <-- FIXED: Default user agent
                except Exception as log_error:
                    print(f"⚠️ Login log warning: {log_error}")
                    # Continue even if log fails
                
                cursor.close()
                
                # Prepare user data without sensitive info
                user_data = {
                    'id': user['id'],
                    'username': user['username'],
                    'full_name': user['full_name'],
                    'email': user['email'],
                    'role': user['role'],
                    'last_login': datetime.now().isoformat()
                }
                
                return True, user_data, "Login successful"
                
        except Exception as e:
            print(f"❌ Authentication error: {e}")
            import traceback
            traceback.print_exc()
            return False, None, f"Authentication error: {str(e)}"
    
    def _log_login(self, user_id: int, username: str, success: bool, 
                   ip_address: str = None, user_agent: str = None):
        """Log login attempt - FIXED: Proper error handling"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                try:
                    cursor.execute("""
                        INSERT INTO login_logs (user_id, username, success, ip_address, user_agent)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (user_id, username, success, ip_address, user_agent))
                    conn.commit()
                finally:
                    cursor.close()
        except Exception as e:
            # Log error but don't raise it
            print(f"⚠️ Login log error (non-critical): {e}")
    
    def user_exists(self, username: str) -> bool:
        """Check if user exists"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1 FROM users WHERE LOWER(username) = LOWER(%s)", (username,))
                exists = cursor.fetchone() is not None
                cursor.close()
                return exists
        except Exception as e:
            print(f"❌ User exists check error: {e}")
            return False
    
    def create_user(self, username: str, password: str, full_name: str, 
                    email: str, role: str = 'viewer') -> Tuple[bool, str]:
        """Create new user"""
        try:
            if self.user_exists(username):
                return False, f"User '{username}' already exists"
            
            password_hash = self._hash_password(password)
            
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO users (username, password_hash, full_name, email, role)
                    VALUES (%s, %s, %s, %s, %s)
                """, (username, password_hash, full_name, email, role))
                conn.commit()
                cursor.close()
                
                return True, f"User '{username}' created successfully"
                
        except Exception as e:
            print(f"❌ Create user error: {e}")
            return False, f"Error creating user: {str(e)}"
    
    def get_all_users(self) -> List[Dict]:
        """Get all users"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor(dictionary=True)
                cursor.execute("""
                    SELECT id, username, full_name, email, role, 
                           is_active, created_at, last_login
                    FROM users 
                    ORDER BY username
                """)
                users = cursor.fetchall()
                cursor.close()
                return users
        except Exception as e:
            print(f"❌ Get all users error: {e}")
            return []
    
    def update_user(self, user_id: int, **kwargs) -> Tuple[bool, str]:
        """Update user"""
        try:
            valid_fields = ['full_name', 'email', 'role', 'is_active']
            updates = {k: v for k, v in kwargs.items() if k in valid_fields}
            
            if not updates:
                return False, "No valid fields to update"
            
            set_clause = ', '.join([f"{field} = %s" for field in updates.keys()])
            values = list(updates.values())
            values.append(user_id)
            
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f"""
                    UPDATE users 
                    SET {set_clause}
                    WHERE id = %s
                """, values)
                conn.commit()
                cursor.close()
                
                return True, "User updated successfully"
                
        except Exception as e:
            print(f"❌ Update user error: {e}")
            return False, f"Error updating user: {str(e)}"
    
    def change_password(self, user_id: int, new_password: str) -> Tuple[bool, str]:
        """Change user password"""
        try:
            password_hash = self._hash_password(new_password)
            
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE users 
                    SET password_hash = %s, login_attempts = 0, locked_until = NULL
                    WHERE id = %s
                """, (password_hash, user_id))
                conn.commit()
                cursor.close()
                
                return True, "Password changed successfully"
                
        except Exception as e:
            print(f"❌ Change password error: {e}")
            return False, f"Error changing password: {str(e)}"
    
    # ============================================
    # DEVICE DATA QUERIES
    # ============================================
    
    def save_device_reading(self, device_id: str, iteration: int, 
                           response_time: float, hex_data: str) -> bool:
        """Save device reading"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO device_readings 
                    (device_id, timestamp, iteration_number, response_time_ms, raw_hex_response)
                    VALUES (%s, NOW(3), %s, %s, %s)
                """, (device_id, iteration, response_time, hex_data))
                
                conn.commit()
                cursor.close()
                return True
                
        except Exception as e:
            print(f"❌ Save device reading error: {e}")
            return False
    
    def save_device_event(self, device_id: str, event_type: str, 
                     description: str = None, severity: str = 'INFO') -> bool:
        """Save device event"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO device_events 
                    (device_id, event_type, event_time, description, severity)
                    VALUES (%s, %s, NOW(3), %s, %s)
                """, (device_id, event_type, description, severity))
                
                conn.commit()
                cursor.close()
                return True
                
        except Exception as e:
            print(f"❌ Save device event error: {e}")
            return False
    
    def save_threshold_alert(self, device_id: str, graph_name: str, alert_type: str,
                            alert_value: float, threshold_value: float) -> bool:
        """Save threshold alert"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO threshold_alerts 
                    (device_id, graph_name, alert_type, alert_value, threshold_value, alert_time)
                    VALUES (%s, %s, %s, %s, %s, NOW(3))
                """, (device_id, graph_name, alert_type, alert_value, threshold_value))
                
                conn.commit()
                cursor.close()
                return True
                
        except Exception as e:
            print(f"❌ Save threshold alert error: {e}")
            return False
    
    
    # In Database/core/queries.py
    # def get_device_readings(self, device_id: str, limit: int = None,
    #                     start_time: datetime = None, end_time: datetime = None,
    #                     offset: int = 0):  # ✅ ADD THIS
    #     """Get device readings with pagination"""
    #     try:
    #         with connection_pool.get_connection() as conn:
    #             cursor = conn.cursor(dictionary=True)
                
    #             query = """
    #                 SELECT * FROM device_readings
    #                 WHERE device_id = %s
    #             """
    #             params = [device_id]
                
    #             if start_time:
    #                 query += " AND timestamp >= %s"
    #                 params.append(start_time)
                
    #             if end_time:
    #                 query += " AND timestamp <= %s"
    #                 params.append(end_time)
                
    #             query += " ORDER BY timestamp DESC LIMIT %s OFFSET %s"
    #             params.extend([limit, offset])
                
    #             cursor.execute(query, params)
    #             results = cursor.fetchall()
    #             cursor.close()
    #             return results
                
    #     except Exception as e:
    #         print(f"❌ Query error: {e}")
    #         return []


# Database/core/queries.py मध्ये

    def get_device_readings(self, device_id: str, limit: int = None,
                            start_time: datetime = None, end_time: datetime = None,
                            offset: int = 0):
        """Get device readings with pagination - FIXED: No default limit"""
        try:
            print(f"[DB QUERY] Device: {device_id}")
            print(f"[DB QUERY] Start: {start_time}")
            print(f"[DB QUERY] End: {end_time}")
            print(f"[DB QUERY] Limit: {limit}")
            
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor(dictionary=True)
                
                # First, check total available records
                count_query = "SELECT COUNT(*) as total FROM device_readings WHERE device_id = %s"
                count_params = [device_id]
                
                if start_time:
                    count_query += " AND timestamp >= %s"
                    count_params.append(start_time)
                
                if end_time:
                    count_query += " AND timestamp <= %s"
                    count_params.append(end_time)
                
                cursor.execute(count_query, count_params)
                total_count = cursor.fetchone()['total']
                print(f"[DB QUERY] Total available records: {total_count}")
                
                # Now get the data
                query = "SELECT * FROM device_readings WHERE device_id = %s"
                params = [device_id]
                
                if start_time:
                    query += " AND timestamp >= %s"
                    params.append(start_time)
                
                if end_time:
                    query += " AND timestamp <= %s"
                    params.append(end_time)
                
                # ✅ FIX: ORDER BY ASC (oldest first) for proper timeline
                query += " ORDER BY timestamp ASC"  
                
                if limit is not None:
                    query += " LIMIT %s OFFSET %s"
                    params.extend([limit, offset])
                
                cursor.execute(query, params)
                results = cursor.fetchall()
                cursor.close()
                
                print(f"[DB QUERY] Returning {len(results)} records")
                if results:
                    print(f"[DB QUERY] Time range in result: {results[0]['timestamp']} to {results[-1]['timestamp']}")
                
                return results
                
        except Exception as e:
            print(f"❌ Query error: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    # ✅ NEW: Get total count
    def get_device_readings_count(self, device_id: str,
                                start_time: datetime = None,
                                end_time: datetime = None) -> int:
        """Get total count of records"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                
                query = "SELECT COUNT(*) FROM device_readings WHERE device_id = %s"
                params = [device_id]
                
                if start_time:
                    query += " AND timestamp >= %s"
                    params.append(start_time)
                
                if end_time:
                    query += " AND timestamp <= %s"
                    params.append(end_time)
                
                cursor.execute(query, params)
                count = cursor.fetchone()[0]
                cursor.close()
                return count
                
        except Exception as e:
            print(f"❌ Count error: {e}")
            return 0

    def get_recent_alerts(self, device_id: str = None, limit: int = 50, 
                         unresolved_only: bool = False) -> List[Dict]:
        """Get recent alerts"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor(dictionary=True)
                
                query = "SELECT * FROM threshold_alerts"
                params = []
                
                where_clauses = []
                if device_id:
                    where_clauses.append("device_id = %s")
                    params.append(device_id)
                
                if unresolved_only:
                    where_clauses.append("resolved = FALSE")
                
                if where_clauses:
                    query += " WHERE " + " AND ".join(where_clauses)
                
                query += " ORDER BY alert_time DESC LIMIT %s"
                params.append(limit)
                
                cursor.execute(query, params)
                results = cursor.fetchall()
                cursor.close()
                return results
                
        except Exception as e:
            print(f"❌ Get recent alerts error: {e}")
            return []
    
    def get_device_stats(self, device_id: str) -> Dict[str, Any]:
        """Get device statistics"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor(dictionary=True)
                
                # Get total readings
                cursor.execute("""
                    SELECT COUNT(*) as total_readings,
                           MIN(timestamp) as first_reading,
                           MAX(timestamp) as last_reading,
                           AVG(response_time_ms) as avg_response_time
                    FROM device_readings
                    WHERE device_id = %s
                """, (device_id,))
                stats = cursor.fetchone()
                
                # Get today's readings
                cursor.execute("""
                    SELECT COUNT(*) as today_readings
                    FROM device_readings
                    WHERE device_id = %s 
                    AND DATE(timestamp) = CURDATE()
                """, (device_id,))
                today_stats = cursor.fetchone()
                
                # Get alert stats - FIXED: Handle NULL values
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_alerts,
                        COALESCE(SUM(CASE WHEN resolved = FALSE THEN 1 ELSE 0 END), 0) as active_alerts
                    FROM threshold_alerts
                    WHERE device_id = %s
                """, (device_id,))
                alert_stats = cursor.fetchone()
                
                cursor.close()
                
                result = {
                    'device_id': device_id,
                    'total_readings': stats['total_readings'] if stats else 0,
                    'first_reading': stats['first_reading'] if stats else None,
                    'last_reading': stats['last_reading'] if stats else None,
                    'avg_response_time': float(stats['avg_response_time']) if stats and stats['avg_response_time'] else 0.0,
                    'today_readings': today_stats['today_readings'] if today_stats else 0,
                    'total_alerts': alert_stats['total_alerts'] if alert_stats else 0,
                    'active_alerts': alert_stats['active_alerts'] if alert_stats else 0
                }
                
                return result
                
        except Exception as e:
            print(f"❌ Get device stats error: {e}")
            return {}
    
    def cleanup_old_data(self, days_to_keep: int = 30) -> Tuple[int, int]:
        """Cleanup old data (archive or delete)"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                
                # Count records to delete
                cursor.execute("""
                    SELECT COUNT(*) as count
                    FROM device_readings
                    WHERE timestamp < %s
                """, (cutoff_date,))
                count_result = cursor.fetchone()
                total_to_delete = count_result[0] if count_result else 0
                
                if total_to_delete == 0:
                    return 0, 0
                
                # Delete in batches to avoid lock
                deleted_count = 0
                batch_size = 10000
                
                while deleted_count < total_to_delete:
                    cursor.execute("""
                        DELETE FROM device_readings
                        WHERE timestamp < %s
                        LIMIT %s
                    """, (cutoff_date, batch_size))
                    
                    batch_deleted = cursor.rowcount
                    deleted_count += batch_deleted
                    
                    conn.commit()
                    
                    if batch_deleted < batch_size:
                        break
                
                cursor.close()
                
                print(f"🧹 Cleaned up {deleted_count} old records (older than {days_to_keep} days)")
                return deleted_count, total_to_delete
                
        except Exception as e:
            print(f"❌ Cleanup old data error: {e}")
            return 0, 0
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor(dictionary=True)
                
                stats = {}
                
                # Table row counts
                tables = ['users', 'login_logs', 'device_readings', 'device_events', 'threshold_alerts']
                for table in tables:
                    cursor.execute(f"SELECT COUNT(*) as row_count FROM {table}")
                    table_stats = cursor.fetchone()
                    stats[table] = {
                        'row_count': table_stats['row_count'] if table_stats else 0
                    }
                
                # Get table sizes from information_schema
                db_name = connection_pool.db_config.get('database', 'voltage_readings')
                cursor.execute("""
                    SELECT 
                        TABLE_NAME,
                        ROUND(((DATA_LENGTH + INDEX_LENGTH) / 1024 / 1024), 2) AS size_mb
                    FROM information_schema.TABLES
                    WHERE TABLE_SCHEMA = %s
                    AND TABLE_NAME IN ('users', 'login_logs', 'device_readings', 'device_events', 'threshold_alerts')
                """, (db_name,))
                
                size_results = cursor.fetchall()
                for row in size_results:
                    table_name = row['TABLE_NAME']
                    if table_name in stats:
                        stats[table_name]['size_mb'] = row['size_mb']
                
                # Connection pool stats
                pool_stats = connection_pool.get_stats()
                stats['connection_pool'] = pool_stats
                
                cursor.close()
                return stats
                
        except Exception as e:
            print(f"❌ Get database stats error: {e}")
            return {}

    # Add to DatabaseQueryManager
    def _auto_create_partitions(self):
        """Auto-create next 3 months partitions"""
        try:
            with connection_pool.get_connection() as conn:
                cursor = conn.cursor()
                
                current_date = datetime.now()
                
                for i in range(1, 4):
                    next_month = current_date + timedelta(days=32*i)
                    partition_name = f"p_{next_month.strftime('%Y%m')}"
                    partition_date = (next_month.replace(day=1) + timedelta(days=32)).replace(day=1)
                    
                    # Check if exists
                    cursor.execute("""
                        SELECT PARTITION_NAME 
                        FROM information_schema.PARTITIONS
                        WHERE TABLE_NAME = 'device_readings'
                        AND PARTITION_NAME = %s
                    """, (partition_name,))
                    
                    if not cursor.fetchone():
                        # Create partition
                        cursor.execute(f"""
                            ALTER TABLE device_readings
                            REORGANIZE PARTITION p_future INTO (
                                PARTITION {partition_name} VALUES LESS THAN ('{partition_date.strftime('%Y-%m-%d')} 00:00:00'),
                                PARTITION p_future VALUES LESS THAN MAXVALUE
                            )
                        """)
                        conn.commit()
                        print(f"✅ Created partition: {partition_name}")
                
                cursor.close()
                
        except Exception as e:
            print(f"❌ Partition creation error: {e}")

# Global query manager instance
db_queries = DatabaseQueryManager()