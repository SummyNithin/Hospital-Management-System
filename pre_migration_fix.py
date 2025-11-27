# pre_migration_fix.py
from sqlalchemy import create_engine, inspect, text

# Replace with your actual MySQL database credentials
DB_URI = "mysql+pymysql://username:password@localhost/dbname"

engine = create_engine(DB_URI)

with engine.connect() as conn:
    inspector = inspect(conn)

    # Get all indexes for the 'users' table
    indexes = [idx['name'] for idx in inspector.get_indexes('users')]

    if 'email' in indexes:
        print("Dropping 'email' index...")
        conn.execute(text("ALTER TABLE users DROP INDEX email"))
        print("Index dropped successfully.")
    else:
        print("No 'email' index found. Nothing to drop.")
