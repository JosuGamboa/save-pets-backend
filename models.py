from sqlalchemy import Column, Integer, String, Boolean
from database import Base

class Usuario(Base):
    __tablename__ = "usuarios"

    # Aquí estaba el error. Cambiamos "primary key" por "primary_key"
    id = Column(Integer, primary_key=True, index=True)
    nombre_completo = Column(String, index=True)
    correo = Column(String, unique=True, index=True)
    nombre_mascota = Column(String)
    es_premium = Column(Boolean, default=False)