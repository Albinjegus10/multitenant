#!/usr/bin/env python
"""
Create Master Database Script
This script creates the master database for multi-tenant architecture
"""

import os
import MySQLdb
from pathlib import Path

# Database configuration
DB_HOST = os.environ.get('DB_HOST', '127.0.0.1')
DB_PORT = int(os.environ.get('DB_PORT', '3306'))
DB_USER = os.environ.get('DB_USER', 'root')
DB_PASSWORD = os.environ.get('DB_PASSWORD', 'root')
MASTER_DB_NAME = os.environ.get('DB_NAME', 'multisaasedu_master')

def create_master_database():
    """Create the master database"""
    try:
        print(f"Connecting to MySQL server at {DB_HOST}:{DB_PORT}")
        
        # Connect to MySQL server (without specifying database)
        connection = MySQLdb.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            passwd=DB_PASSWORD,
            charset='utf8mb4'
        )
        
        cursor = connection.cursor()
        
        # Create master database
        print(f"Creating master database: {MASTER_DB_NAME}")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{MASTER_DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        
        print(f"Master database '{MASTER_DB_NAME}' created successfully!")
        
        cursor.close()
        connection.close()
        
        return True
        
    except Exception as e:
        print(f"Error creating master database: {e}")
        return False

if __name__ == '__main__':
    print("Creating Master Database for Multi-Tenant Architecture")
    print("=" * 55)
    
    if create_master_database():
        print("\nMaster database created successfully!")
        print("You can now run: python setup_multitenant_db.py")
    else:
        print("\nFailed to create master database!")
        print("Please check your MySQL connection settings.")