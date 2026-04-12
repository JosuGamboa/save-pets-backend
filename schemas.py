from pydantic import BaseModel
from typing import Optional

# ==========================================
# 1. ESQUEMAS DE USUARIO
# ==========================================
class UsuarioCreate(BaseModel):
    nombre_completo: str
    correo: str
    nombre_mascota: str

class UsuarioResponse(UsuarioCreate):
    id: int
    es_premium: bool

    class Config:
        from_attributes = True  # Esto le dice a FastAPI que traduzca desde la Base de Datos

# ==========================================
# 2. NUEVOS ESQUEMAS DE PRODUCTOS (TIENDA)
# ==========================================
class ProductoCreate(BaseModel):
    nombre: str
    precio: float
    categoria: str
    imagen_icono: Optional[str] = "CheckroomIcon"
    nombre_local: Optional[str] = "Fundación Unifranz"

class ProductoResponse(ProductoCreate):
    id: int

    class Config:
        from_attributes = True