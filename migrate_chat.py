import sqlite3
import os

DATABASE = 'database.db'

def add_messages_table():
    if not os.path.exists(DATABASE):
        print("Database does not exist. Run database.py first.")
        return

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (group_id) REFERENCES study_groups (id),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        conn.commit()
        print("Messages table added successfully.")
    except Exception as e:
        print(f"Error adding table: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    add_messages_table()
