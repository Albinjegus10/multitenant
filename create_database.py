#!/usr/bin/env python
"""
Create the master database for multi-tenant application
"""
import mysql.connector
from mysql.connector import Error

def create_database():
    try:
        # Connect to MySQL server (without specifying database)
        connection = mysql.connector.connect(
            host='127.0.0.1',
            user='root',
            password='root'  # Change this to your MySQL root password
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            # Create the database
            cursor.execute("CREATE DATABASE IF NOT EXISTS multitenant_edu CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print("Database 'multitenant_edu' created successfully!")
            
            # Show databases to confirm
            cursor.execute("SHOW DATABASES")
            databases = cursor.fetchall()
            print("\nAvailable databases:")
            for db in databases:
                print(f"   - {db[0]}")
                
    except Error as e:
        print(f"Error: {e}")
        
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()
            print("\nMySQL connection closed.")

if __name__ == "__main__":
    create_database()