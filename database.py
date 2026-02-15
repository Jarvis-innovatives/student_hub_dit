import sqlite3
import os

DATABASE = 'database.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    if not os.path.exists(DATABASE):
        conn = get_db()
        with open('schema.sql', 'r') as f:
            conn.executescript(f.read())
        
        # Seed courses
        cursor = conn.cursor()
        courses = [
            ('CS 101', 'Introduction to Computer Science'),
            ('CS 201', 'Data Structures and Algorithms'),
            ('MATH 101', 'Calculus I'),
            ('PHYS 101', 'General Physics'),
            ('ENG 101', 'English Composition')
        ]
        cursor.executemany('INSERT OR IGNORE INTO courses (code, name) VALUES (?, ?)', courses)
        conn.commit()
        conn.close()
        print("Database initialized.")

if __name__ == '__main__':
    init_db()
