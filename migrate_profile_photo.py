import sqlite3
import os

DATABASE = 'database.db'

def migrate():
    """Add profile_photo column to users table"""
    if not os.path.exists(DATABASE):
        print("Database does not exist. Please run the app first to create it.")
        return
    
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Check if column already exists
    cursor.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in cursor.fetchall()]
    
    if 'profile_photo' not in columns:
        print("Adding profile_photo column to users table...")
        cursor.execute('ALTER TABLE users ADD COLUMN profile_photo TEXT')
        conn.commit()
        print("Migration completed successfully!")
    else:
        print("profile_photo column already exists. No migration needed.")
    
    conn.close()

if __name__ == '__main__':
    migrate()
