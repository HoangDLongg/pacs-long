# models/patient.py — MOVED TO RISK (not imported by any active file)
# Original location: backend-v2/models/patient.py
# Reason: SQLAlchemy ORM model, but all DB access uses raw psycopg2 SQL
from sqlalchemy import Column, Integer, String, Date, DateTime, Text
from sqlalchemy.sql import func
from database.base import Base


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(String(50), unique=True, nullable=False, index=True)
    full_name = Column(String(100), nullable=False)
    birth_date = Column(Date)
    gender = Column(String(1))     # 'M' or 'F'
    phone = Column(String(20))
    address = Column(Text)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<Patient {self.patient_id}: {self.full_name}>"
