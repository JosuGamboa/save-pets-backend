from fastapi import FastAPI, Depends, HTTPException, File, UploadFile, WebSocket, WebSocketDisconnect, Form
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from fastapi.responses import JSONResponse
from database import engine, get_db
import models
import schemas
import shutil
import os
import time
import json 
import requests
import base64
import io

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

# ==========================================
# 🔑 CONFIGURACIÓN DE HUGGING FACE (IA)
# ==========================================
HF_API_URL = ""
# OJO: Asegúrate de que este token tenga el permiso "Make calls to Inference Providers"
HF_TOKEN = "" 
HEADERS = {"Authorization": f"Bearer {HF_TOKEN}"}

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
# 🎨 RUTA PUENTE: IA DE EDICIÓN DE MASCOTAS (QWEN)
# ==========================================
@app.post("/api/v1/editar-mascota", tags=["IA"])
async def editar_imagen_ia(
    prompt: str = Form(...), 
    imagen: UploadFile = File(...) 
):
    print(f"🚀 Iniciando puente con Hugging Face. Instrucción: {prompt}")
    
    try:
        image_bytes = await imagen.read()

        payload = {
            "inputs": {
                "image": base64.b64encode(image_bytes).decode("utf-8"),
                "prompt": prompt
            }
        }

        print("🪄 Enviando a la nube de Hugging Face... (Puede tardar si el modelo está despertando)")
        respuesta_hf = requests.post(HF_API_URL, headers=HEADERS, json=payload)

        if respuesta_hf.status_code != 200:
            error_msg = respuesta_hf.json()
            if "estimated_time" in error_msg:
                tiempo = error_msg["estimated_time"]
                raise Exception(f"El modelo se está despertando. Intenta de nuevo en {tiempo:.0f} segundos.")
            raise Exception(f"Error de HF: {error_msg}")

        imagen_editada_b64 = base64.b64encode(respuesta_hf.content).decode("utf-8")

        print("✅ ¡Imagen editada con éxito y lista para volver a la App!")
        
        return JSONResponse(content={
            "status": "success",
            "message": "Magia aplicada con éxito",
            "image_base64": imagen_editada_b64 
        })

    except Exception as e:
        print(f"❌ Error en el puente: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# 🤖 RUTAS ORIGINALES: ESCÁNER IA PARA FLUTTER
# ==========================================
@app.post("/api/v1/analizar-mascota")
async def analizar_mascota(imagen: UploadFile = File(...)):
    try:
        file_location = f"temp_{imagen.filename}"
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(imagen.file, buffer)
        
        print(f"📸 ¡Foto recibida desde Flutter!: {imagen.filename}")
        time.sleep(2) # Simulación
        
        if os.path.exists(file_location):
            os.remove(file_location)
            
        return {
            "status": "success", 
            "message": "¡Conexión exitosa! Python recibió la foto de tu mascota.",
            "filename": imagen.filename
        }
    except Exception as e:
        return {"status": "error", "message": f"Error: {str(e)}"}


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