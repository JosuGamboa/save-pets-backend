from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# 🚨 IMPORTANTE: Cambia "tu_contraseña" por la clave que usas para entrar a pgAdmin
SQLALCHEMY_DATABASE_URL = "postgresql://postgres:Admin123@localhost:5432/savepets_db"

# Creamos el motor de la base de datos
engine = create_engine(SQLALCHEMY_DATABASE_URL)

# Creamos la fábrica de "sesiones" (para abrir y cerrar la conexión en cada consulta)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Clase base de la cual heredarán todas nuestras tablas
Base = declarative_base()

# Función para obtener la conexión y cerrarla cuando termine
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()