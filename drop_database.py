#!/usr/bin/env python
"""
Drop the empty multitenant_edu database
"""
import mysql.connector
from mysql.connector import Error

def drop_database():
    try:
        # Connect to MySQL server (without specifying database)
        connection = mysql.connector.connect(
            host='127.0.0.1',
            user='root',
            password='root'  # Change this to your MySQL root password
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            # Drop the database
            cursor.execute("DROP DATABASE IF EXISTS multitenant_edu")
            print("Database 'multitenant_edu' dropped successfully!")
                
    except Error as e:
        print(f"Error: {e}")
        
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()
            print("MySQL connection closed.")

if __name__ == "__main__":
    drop_database()