from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# PostgreSQL connection URL using your Docker credentials:
# Format: postgresql://username:password@host:port/database_name
SQLALCHEMY_DATABASE_URL = "postgresql+psycopg2://postgres:password@localhost:5432/lab_assets"

# Create the SQLAlchemy engine (the core interface to your database)
engine = create_engine(SQLALCHEMY_DATABASE_URL)

# Create a configured "SessionLocal" class for database sessions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for our database models (tables will inherit from this)
Base = declarative_base()

# Dependency function to get a database session for requests
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

import os
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")