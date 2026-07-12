import sqlite3
import os

db_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'trekking.db')
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

columns = [
    ('profile_image_url', 'VARCHAR(300)'),
    ('expertise', 'VARCHAR(200)'),
    ('bio', 'TEXT'),
    ('instagram_url', 'VARCHAR(200)'),
    ('facebook_url', 'VARCHAR(200)'),
    ('youtube_url', 'VARCHAR(200)'),
    ('experience_years', 'INTEGER DEFAULT 0'),
    ('average_rating', 'FLOAT DEFAULT 0.0')
]

for col_name, col_type in columns:
    try:
        cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}")
        print(f"Added column {col_name}")
    except sqlite3.OperationalError as e:
        print(f"Column {col_name} might already exist: {e}")

conn.commit()
conn.close()
print("Database schema updated successfully.")
