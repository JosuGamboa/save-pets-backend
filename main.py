from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Creamos la aplicación
app = FastAPI(
    title="Save Pets API",
    description="El cerebro detrás de la plataforma Save Pets",
    version="1.0.0"
)

# Le damos permiso a tu React (que corre en el puerto 5173) para conectarse aquí
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"], # Si luego lo subes a internet, aquí pones tu dominio .com
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- RUTAS DE PRUEBA ---

@app.get("/")
def ruta_principal():
    return {"mensaje": "¡El cerebro de Save Pets está en línea! 🧠🐾"}

@app.get("/api/usuarios-free")
def obtener_usuarios_free():
    # Más adelante, aquí haremos el "SELECT * FROM usuarios" hacia PostgreSQL.
    # Por ahora, devolvemos esta lista para que tu React la consuma.
    return [
        {"id": 1, "nombre": "Carlos Mendoza", "mascota": "Max (Golden)", "estado": "Activo"},
        {"id": 2, "nombre": "Lucía Fernández", "mascota": "Luna (Gato)", "estado": "Límite Alcanzado"},
        {"id": 3, "nombre": "Roberto Gómez", "mascota": "Rocky (Bulldog)", "estado": "Activo"}
    ]