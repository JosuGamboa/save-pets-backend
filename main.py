import requests
import base64
import io
import shutil
import os
import time
import json 
from fastapi import FastAPI, Depends, HTTPException, File, UploadFile, WebSocket, WebSocketDisconnect, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import engine, get_db
import models
import schemas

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
# 🔑 CONFIGURACIÓN DE HUGGING FACE (IA REAL)
# ==========================================
# 🔥 CAMBIO CLAVE: Usamos instruct-pix2pix, el modelo ideal y gratuito para este trabajo
HF_API_URL = "https://router.huggingface.co/hf-inference/models/timbrooks/instruct-pix2pix"
# OJO: Asegúrate de que este token tenga el permiso "Make calls to Inference Providers"



# ==========================================
# 📡 DIRECTOR DE ORQUESTA (WebSocket Manager)
# ==========================================
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

# ==========================================
# 🔌 RUTA WEBSOCKET: CONEXIÓN EN TIEMPO REAL
# ==========================================
@app.websocket("/ws/productos")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    print("📱 ¡Un cliente de Flutter se ha conectado al WebSocket!")
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("📴 Un cliente se ha desconectado.")


# ==========================================
# 📦 MÓDULO DE TIENDA E INVENTARIO (POSTGRESQL)
# ==========================================

# 1. Ruta POST: Guardar producto (Desde React) y Avisar (A Flutter por WS)
@app.post("/api/productos", response_model=schemas.ProductoResponse, tags=["Inventario"])
async def crear_producto(producto: schemas.ProductoCreate, db: Session = Depends(get_db)):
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
    await manager.broadcast(json.dumps(producto_data)) 
    
    return nuevo_producto

# 2. Ruta GET: Leer catálogo desde la Base de Datos
@app.get("/api/productos", response_model=list[schemas.ProductoResponse], tags=["Inventario"])
def leer_productos(db: Session = Depends(get_db)):
    productos = db.query(models.Producto).all()
    return productos


# ==========================================
# 🎨 RUTA PUENTE: IA DE EDICIÓN DE MASCOTAS (IA REAL)
# ==========================================
@app.post("/api/v1/editar-mascota", tags=["IA"])
async def editar_imagen_ia(
    prompt: str = Form(...), 
    imagen: UploadFile = File(...) 
):
    print(f"🚀 Iniciando IA Real con Hugging Face. Instrucción: {prompt}")
    
    try:
        image_bytes = await imagen.read()

        payload = {
            "inputs": {
                "image": base64.b64encode(image_bytes).decode("utf-8"),
                "prompt": prompt
            }
        }

        # 3. Enviamos a las supercomputadoras de Hugging Face
        print("🪄 Enviando foto real a la nube de Hugging Face...")
        respuesta_hf = requests.post(HF_API_URL, headers=HEADERS, json=payload)

        # 4. Verificamos errores (🔥 DETECTOR MEJORADO)
        if respuesta_hf.status_code != 200:
            try:
                # Intentamos leer el error como JSON
                error_msg = respuesta_hf.json()
            except:
                # Si Hugging Face nos manda HTML o texto plano, lo leemos así:
                error_msg = respuesta_hf.text 
            
            raise Exception(f"Hugging Face devolvió el código {respuesta_hf.status_code}: {error_msg}")

        imagen_editada_b64 = base64.b64encode(respuesta_hf.content).decode("utf-8")

        print("✅ ¡Imagen editada por IA con éxito y lista para volver a Flutter!")
        
        return JSONResponse(content={
            "status": "success",
            "message": "IA aplicada con éxito",
            "image_base64": imagen_editada_b64 
        })

    except Exception as e:
        print(f"❌ Error en el puente: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# 🤖 RUTAS ORIGINALES: ESCÁNER IA (Legacy)
# ==========================================
@app.post("/api/v1/analizar-mascota")
async def analizar_mascota(imagen: UploadFile = File(...)):
    try:
        file_location = f"temp_{imagen.filename}"
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(imagen.file, buffer)
        
        print(f"📸 ¡Foto recibida desde Flutter!: {imagen.filename}")
        time.sleep(2) 
        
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
# 👤 RUTAS DE USUARIOS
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