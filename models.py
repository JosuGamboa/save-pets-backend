from sqlalchemy import Column, Integer, String, Boolean, Float
from database import Base

# --- TABLA DE USUARIOS ---
class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre_completo = Column(String, index=True)
    correo = Column(String, unique=True, index=True)
    nombre_mascota = Column(String)
    es_premium = Column(Boolean, default=False)

# --- NUEVA TABLA: PRODUCTOS DE LA TIENDA ---
class Producto(Base):
    __tablename__ = "productos"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, index=True)
    precio = Column(Float)
    categoria = Column(String)
    imagen_icono = Column(String, default="CheckroomIcon")
    nombre_local = Column(String, default="Fundación Unifranz")