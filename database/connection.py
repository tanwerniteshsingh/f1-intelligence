
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is not configured in .env")

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

if __name__ == "__main__":
    with engine.connect() as connection:
        print("Database connection successful!")

        result = connection.exec_driver_sql(
            "SELECT COUNT(*) FROM races"
        )

        print("Total races:", result.scalar())
