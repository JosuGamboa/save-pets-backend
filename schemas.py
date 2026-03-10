from pydantic import BaseModel

# 1. Esto es lo que React nos va a enviar cuando alguien se registre
class UsuarioCreate(BaseModel):
    nombre_completo: str
    correo: str
    nombre_mascota: str

# 2. Esto es lo que nosotros le responderemos a React (incluyendo su ID de BD)
class UsuarioResponse(UsuarioCreate):
    id: int
    es_premium: bool

    class Config:
        from_attributes = True  # Esto le dice a FastAPI que traduzca desde la Base de Datos