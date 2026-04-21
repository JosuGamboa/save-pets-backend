from fastapi import FastAPI, Depends, HTTPException, File, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, File, UploadFile, Form
import requests, shutil, os
from sqlalchemy.orm import Session
from database import engine, get_db
import models
import schemas
import shutil
import os
import time
import json 

# Crea las tablas en PostgreSQL si no existen
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Save Pets API")

# --- CONFIGURACIÓN DE CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"], 
    allow_headers=["*"], 
)

# --- DIRECTOR DE ORQUESTA (WebSocket Manager) ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        # Envía el mensaje a todos los celulares/webs conectados
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

# 1. Ruta POST: Guardar producto (Desde React) y Avisar (A Flutter)
@app.post("/api/productos", response_model=schemas.ProductoResponse, tags=["Inventario"])
async def crear_producto(producto: schemas.ProductoCreate, db: Session = Depends(get_db)): # <-- OJO: le pusimos 'async'
    nuevo_producto = models.Producto(
        nombre=producto.nombre,
        precio=producto.precio,
        categoria=producto.categoria,
        imagen_icono=producto.imagen_icono,
        nombre_local=producto.nombre_local
    )
    
    db.add(nuevo_producto)
    db.commit()
    db.refresh(nuevo_producto)
    
    print(f"🛍️ ¡Producto guardado en PostgreSQL!: {nuevo_producto.nombre}")

    # 🔥 LA MAGIA: Avisamos por WebSocket a los celulares conectados
    producto_data = {
        "id": nuevo_producto.id,
        "nombre": nuevo_producto.nombre,
        "precio": nuevo_producto.precio,
        "categoria": nuevo_producto.categoria,
        "imagen_icono": nuevo_producto.imagen_icono
    }
    # Convertimos el diccionario a un texto JSON y lo enviamos
    await manager.broadcast(json.dumps(producto_data)) 
    
    return nuevo_producto

# ==========================================
# 📦 MÓDULO DE TIENDA E INVENTARIO (POSTGRESQL)
# ==========================================

# 1. Ruta POST: Guardar producto en la Base de Datos (Desde React)
@app.post("/api/productos", response_model=schemas.ProductoResponse, tags=["Inventario"])
def crear_producto(producto: schemas.ProductoCreate, db: Session = Depends(get_db)):
    nuevo_producto = models.Producto(
        nombre=producto.nombre,
        precio=producto.precio,
        categoria=producto.categoria,
        imagen_icono=producto.imagen_icono,
        nombre_local=producto.nombre_local
    )
    
    db.add(nuevo_producto)
    db.commit()
    db.refresh(nuevo_producto)
    
    print(f"🛍️ ¡Producto guardado en PostgreSQL!: {nuevo_producto.nombre} (Bs. {nuevo_producto.precio})")
    return nuevo_producto

# 2. Ruta GET: Leer catálogo desde la Base de Datos (Para React y Flutter)
@app.get("/api/productos", response_model=list[schemas.ProductoResponse], tags=["Inventario"])
def leer_productos(db: Session = Depends(get_db)):
    productos = db.query(models.Producto).all()
    return productos


# ==========================================
# 🤖 RUTAS ORIGINALES: ESCÁNER IA PARA FLUTTER
# ==========================================
@app.post("/api/v1/analizar-mascota")
async def analizar_mascota(
    imagen: UploadFile = File(...),
    prompt: str = Form(...)
):
    try:
        # Guardar temporalmente la imagen
        file_location = f"temp_{imagen.filename}"
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(imagen.file, buffer)

        print(f"📸 ¡Foto recibida desde Flutter!: {imagen.filename}")
        print(f"🎨 Prompt recibido: {prompt}")

        # Llamada a Hugging Face (ejemplo con texto, ajusta según tu modelo)
        response = requests.post(
            "https://api-inference.huggingface.co/models/TU-MODELO",
            headers={"Authorization": f"Bearer TU_TOKEN"},
            json={"inputs": prompt}
        )
        
        # Limpieza
        if os.path.exists(file_location):
            os.remove(file_location)

        return {
            "status": "success",
            "message": "Procesado correctamente",
            "huggingface_result": response.json()
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ==========================================
# 👤 RUTAS ORIGINALES: USUARIOS
# ==========================================
@app.post("/usuarios/", response_model=schemas.UsuarioResponse)
def crear_usuario(usuario: schemas.UsuarioCreate, db: Session = Depends(get_db)):
    usuario_existente = db.query(models.Usuario).filter(models.Usuario.correo == usuario.correo).first()
    if usuario_existente:
        raise HTTPException(status_code=400, detail="Este correo ya está registrado en Save Pets")
    
    nuevo_usuario = models.Usuario(
        nombre_completo=usuario.nombre_completo,
        correo=usuario.correo,
        nombre_mascota=usuario.nombre_mascota
    )
    
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return nuevo_usuario

@app.get("/usuarios/", response_model=list[schemas.UsuarioResponse])
def leer_usuarios(db: Session = Depends(get_db)):
    return db.query(models.Usuario).all()

# ==========================================
# 🔌 RUTA WEBSOCKET: CONEXIÓN EN TIEMPO REAL
# ==========================================
@app.websocket("/ws/productos")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    print("📱 ¡Un cliente de Flutter se ha conectado al WebSocket!")
    try:
        while True:
            # Mantenemos la conexión abierta. 
            # (Flutter solo va a escuchar, no enviará nada por aquí)
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("📴 Un cliente se ha desconectado.")