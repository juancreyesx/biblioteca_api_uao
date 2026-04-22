from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from typing import List
import json
import os
from datetime import datetime

app = FastAPI(
    title="API de Biblioteca Universitaria",
    description="Gestión de catálogo de libros y préstamos",
    version="1.0.0"
)

current_year = datetime.now().year
DB_FILE = "database.json"

# --- MODELO DE DATOS ---
class Libro(BaseModel):
    id: str = Field(..., description="ID único del libro")
    titulo: str = Field(..., min_length=1, description="El título no puede estar vacío")
    autor: str = Field(..., min_length=1, description="El autor no puede estar vacío")
    categoria: str = Field(..., min_length=1)
    anio_publicacion: int = Field(..., le=current_year, description="El año no puede ser en el futuro")
    total_ejemplares: int = Field(..., gt=0, description="Debe haber al menos 1 ejemplar")
    ejemplares_disponibles: int = Field(..., ge=0, description="No pueden ser negativos")

# --- FUNCIONES DE PERSISTENCIA ---
def cargar_datos() -> List[dict]:
    if not os.path.exists(DB_FILE):
        return []
    with open(DB_FILE, "r", encoding="utf-8") as file:
        return json.load(file)

def guardar_datos(datos: List[dict]):
    with open(DB_FILE, "w", encoding="utf-8") as file:
        json.dump(datos, file, indent=4, ensure_ascii=False)

# --- ENDPOINTS CRUD ---

@app.post("/libros", response_model=Libro, status_code=status.HTTP_201_CREATED)
def crear_libro(libro: Libro):
    libros = cargar_datos()
    
    if any(l["id"] == libro.id for l in libros):
        raise HTTPException(status_code=400, detail="Ya existe un libro con ese ID.")
    
    if libro.ejemplares_disponibles > libro.total_ejemplares:
        raise HTTPException(status_code=400, detail="Los disponibles no pueden superar el total.")
        
    libros.append(libro.model_dump())
    guardar_datos(libros)
    return libro

@app.get("/libros", response_model=List[Libro])
def listar_libros():
    return cargar_datos()

@app.get("/libros/{id}", response_model=Libro)
def consultar_libro(id: str):
    libros = cargar_datos()
    for libro in libros:
        if libro["id"] == id:
            return libro
    raise HTTPException(status_code=404, detail="Libro no encontrado.")

@app.put("/libros/{id}", response_model=Libro)
def actualizar_libro(id: str, libro_actualizado: Libro):
    libros = cargar_datos()
    for index, libro in enumerate(libros):
        if libro["id"] == id:
            if libro_actualizado.ejemplares_disponibles > libro_actualizado.total_ejemplares:
                raise HTTPException(status_code=400, detail="Los disponibles no pueden superar el total.")
            
            libro_dict = libro_actualizado.model_dump()
            libro_dict["id"] = id 
            libros[index] = libro_dict
            guardar_datos(libros)
            return libro_dict
            
    raise HTTPException(status_code=404, detail="Libro no encontrado.")

@app.delete("/libros/{id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_libro(id: str):
    libros = cargar_datos()
    for index, libro in enumerate(libros):
        if libro["id"] == id:
            libros.pop(index)
            guardar_datos(libros)
            return
    raise HTTPException(status_code=404, detail="Libro no encontrado.")

# --- ENDPOINT DE PRÉSTAMO ---

@app.post("/libros/{id}/prestar")
def prestar_libro(id: str):
    libros = cargar_datos()
    for index, libro in enumerate(libros):
        if libro["id"] == id:
            if libro["ejemplares_disponibles"] > 0:
                libro["ejemplares_disponibles"] -= 1
                libros[index] = libro
                guardar_datos(libros)
                return {"mensaje": f"Préstamo exitoso. Quedan {libro['ejemplares_disponibles']} ejemplares."}
            else:
                raise HTTPException(status_code=400, detail="No hay ejemplares disponibles para préstamo.")
                
    raise HTTPException(status_code=404, detail="Libro no encontrado.")