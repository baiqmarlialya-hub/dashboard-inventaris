import json
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, StrictInt

app = FastAPI(
    title="API Inventaris Kantor Konsultan (Jimbaran & Canggu)",
    description=(
        "REST API in-memory untuk memantau stok cadangan perangkat IT dan "
        "barang habis pakai (consumables) pada cabang Jimbaran & Canggu."
    ),
    version="1.0.0",
)

# Aktifkan CORS agar frontend Vue lokal (port 5173) dapat mengakses backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Skema Pydantic (Validasi Request & Response) ---
class BarangBase(BaseModel):
    nama: str = Field(..., min_length=1, description="Nama barang atau perangkat")
    kategori: str = Field(..., min_length=1, description="Kategori inventaris")
    jumlah_stok: StrictInt = Field(
        ..., ge=0, description="Jumlah stok (wajib angka bulat >= 0, bukan string)"
    )
    lokasi_gudang: str = Field(
        ..., min_length=1, description="Cabang dan ruang penyimpanan (Jimbaran / Canggu)"
    )


class BarangCreate(BarangBase):
    pass


class BarangUpdate(BaseModel):
    nama: Optional[str] = Field(None, min_length=1)
    kategori: Optional[str] = Field(None, min_length=1)
    jumlah_stok: Optional[StrictInt] = Field(None, ge=0)
    lokasi_gudang: Optional[str] = Field(None, min_length=1)


class Barang(BarangBase):
    id: int


# --- Penyimpanan In-Memory dari seed.json ---
SEED_FILE = Path(__file__).parent / "seed.json"
inventaris_db: List[dict] = []


def load_seed_data() -> None:
    global inventaris_db
    with open(SEED_FILE, "r", encoding="utf-8") as file:
        inventaris_db = json.load(file)


load_seed_data()


# --- Endpoints REST API ---
@app.get(
    "/barang",
    response_model=List[Barang],
    tags=["Inventaris"],
    summary="Ambil seluruh daftar barang",
    description="Mengembalikan semua data stok barang inventaris yang tersimpan di memori.",
)
def get_all_barang():
    return inventaris_db


@app.post(
    "/barang",
    response_model=Barang,
    status_code=status.HTTP_201_CREATED,
    tags=["Inventaris"],
    summary="Tambah barang baru",
    description="Menambahkan item barang baru ke daftar inventaris dengan ID otomatis.",
)
def create_barang(payload: BarangCreate):
    next_id = max((item["id"] for item in inventaris_db), default=0) + 1
    new_item = {"id": next_id, **payload.model_dump()}
    inventaris_db.append(new_item)
    return new_item


@app.delete(
    "/barang/{barang_id}",
    tags=["Inventaris"],
    summary="Hapus barang berdasarkan ID",
    description="Menghapus item barang dari memori berdasarkan ID yang diberikan.",
)
def delete_barang(barang_id: int):
    for index, item in enumerate(inventaris_db):
        if item["id"] == barang_id:
            deleted_item = inventaris_db.pop(index)
            return {"message": "Barang berhasil dihapus", "data": deleted_item}
    raise HTTPException(status_code=404, detail=f"Barang dengan ID {barang_id} tidak ditemukan")


@app.patch(
    "/barang/{barang_id}",
    response_model=Barang,
    tags=["Inventaris"],
    summary="Update stok atau detail barang (Fitur Bonus)",
    description="Memperbarui sebagian field barang (misalnya jumlah_stok) berdasarkan ID.",
)
def update_barang(barang_id: int, payload: BarangUpdate):
    for item in inventaris_db:
        if item["id"] == barang_id:
            updated_fields = payload.model_dump(exclude_unset=True)
            item.update(updated_fields)
            return item
    raise HTTPException(status_code=404, detail=f"Barang dengan ID {barang_id} tidak ditemukan")