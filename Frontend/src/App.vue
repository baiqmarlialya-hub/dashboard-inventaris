<script setup>
import { ref, computed, onMounted } from 'vue'

const API_URL = 'http://127.0.0.1:8000/barang'
const AMBANG_MENIPIS = 5

// --- State Utama (ref) ---
const barangList = ref([])
const isLoading = ref(false)
const errorMessage = ref('')
const searchQuery = ref('')
const sortOrder = ref('asc') // 'asc' (A-Z) | 'desc' (Z-A)
const isSubmitting = ref(false)

// State Lokal Form Tambah Barang
const form = ref({
  nama: '',
  kategori: '',
  jumlah_stok: 0,
  lokasi_gudang: ''
})

// --- Penentuan Status Stok & Class Badge ---
const getStockStatus = (stok) => {
  if (stok === 0) return { label: 'Habis', className: 'badge-habis' }
  if (stok <= AMBANG_MENIPIS) return { label: 'Menipis', className: 'badge-menipis' }
  return { label: 'Aman', className: 'badge-aman' }
}

// --- 4 Tile Ringkasan (Computed dari data penuh backend) ---
const totalBarang = computed(() => barangList.value.length)

const totalMenipisDanHabis = computed(() =>
  barangList.value.filter((item) => item.jumlah_stok <= AMBANG_MENIPIS).length
)

const jumlahKategori = computed(() =>
  new Set(barangList.value.map((item) => item.kategori.trim().toLowerCase())).size
)

const totalUnit = computed(() =>
  barangList.value.reduce((total, item) => total + item.jumlah_stok, 0)
)

// --- Computed Berantai: Filter Pencarian -> Urutkan A-Z / Z-A ---
const filteredBarang = computed(() => {
  const keyword = searchQuery.value.trim().toLowerCase()
  if (!keyword) return barangList.value

  return barangList.value.filter(
    (item) =>
      item.nama.toLowerCase().includes(keyword) ||
      item.kategori.toLowerCase().includes(keyword)
  )
})

const sortedBarang = computed(() => {
  return [...filteredBarang.value].sort((a, b) => {
    const hasilBanding = a.nama.localeCompare(b.nama, 'id', { sensitivity: 'base' })
    return sortOrder.value === 'asc' ? hasilBanding : -hasilBanding
  })
})

// --- Fitur Bonus: Ringkasan Stok per Kategori (CSS Bar) ---
const stokPerKategori = computed(() => {
  const rekap = barangList.value.reduce((acc, item) => {
    acc[item.kategori] = (acc[item.kategori] || 0) + item.jumlah_stok
    return acc
  }, {})

  const daftarKategori = Object.entries(rekap).map(([kategori, total]) => ({
    kategori,
    total
  }))
  const nilaiTertinggi = daftarKategori.reduce(
    (max, item) => (item.total > max ? item.total : max),
    0
  )

  return daftarKategori
    .map((item) => ({
      ...item,
      persentase: nilaiTertinggi > 0 ? Math.round((item.total / nilaiTertinggi) * 100) : 0
    }))
    .sort((a, b) => b.total - a.total)
})

// --- Komunikasi Backend (Native Fetch + async/await + try/catch) ---
const fetchBarang = async () => {
  isLoading.value = true
  errorMessage.value = ''
  try {
    const response = await fetch(API_URL)
    if (!response.ok) {
      throw new Error(`Gagal mengambil data dari server (HTTP ${response.status})`)
    }
    barangList.value = await response.json()
  } catch (err) {
    errorMessage.value = err.message || 'Tidak dapat terhubung ke server FastAPI.'
  } finally {
    isLoading.value = false
  }
}

const addBarang = async () => {
  isSubmitting.value = true
  errorMessage.value = ''
  try {
    const payload = {
      nama: form.value.nama.trim(),
      kategori: form.value.kategori.trim(),
      jumlah_stok: parseInt(form.value.jumlah_stok, 10),
      lokasi_gudang: form.value.lokasi_gudang.trim()
    }

    const response = await fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}))
      throw new Error(errData.detail?.[0]?.msg || `Gagal menambah barang (HTTP ${response.status})`)
    }

    form.value = { nama: '', kategori: '', jumlah_stok: 0, lokasi_gudang: '' }
    await fetchBarang()
  } catch (err) {
    errorMessage.value = err.message || 'Terjadi kesalahan saat menyimpan data.'
  } finally {
    isSubmitting.value = false
  }
}

const deleteBarang = async (id) => {
  errorMessage.value = ''
  try {
    const response = await fetch(`${API_URL}/${id}`, {
      method: 'DELETE'
    })
    if (!response.ok) {
      throw new Error(`Gagal menghapus barang (HTTP ${response.status})`)
    }
    await fetchBarang()
  } catch (err) {
    errorMessage.value = err.message || 'Gagal menghapus data dari server.'
  }
}

// Fitur Bonus: Update cepat stok (+/- 1) via PATCH
const adjustStok = async (item, perubahan) => {
  const stokBaru = Math.max(0, item.jumlah_stok + perubahan)
  errorMessage.value = ''
  try {
    const response = await fetch(`${API_URL}/${item.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ jumlah_stok: stokBaru })
    })
    if (!response.ok) {
      throw new Error(`Gagal memperbarui stok (HTTP ${response.status})`)
    }
    await fetchBarang()
  } catch (err) {
    errorMessage.value = err.message || 'Gagal memperbarui stok barang.'
  }
}

const toggleSort = () => {
  sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc'
}

onMounted(fetchBarang)
</script>

<template>
  <div class="container">
    <header class="header">
      <h1>Dashboard Inventaris Kantor Konsultan</h1>
      <p class="subtitle">Monitoring Stok Cadangan IT & Consumables — Cabang Jimbaran & Canggu</p>
    </header>

    <!-- 4 Tile Ringkasan -->
    <section class="summary-grid" aria-label="Ringkasan Stok Inventaris">
      <div class="tile">
        <span class="tile-label">Total Barang</span>
        <strong class="tile-value">{{ totalBarang }}</strong>
      </div>
      <div class="tile tile-warning">
        <span class="tile-label">Stok Menipis + Habis</span>
        <strong class="tile-value">{{ totalMenipisDanHabis }}</strong>
      </div>
      <div class="tile">
        <span class="tile-label">Jumlah Kategori</span>
        <strong class="tile-value">{{ jumlahKategori }}</strong>
      </div>
      <div class="tile">
        <span class="tile-label">Total Unit</span>
        <strong class="tile-value">{{ totalUnit }}</strong>
      </div>
    </section>

    <!-- Form Tambah Barang Baru -->
    <section class="card">
      <h2>Tambah Barang Inventaris</h2>
      <form class="add-form" @submit.prevent="addBarang">
        <input v-model="form.nama" type="text" placeholder="Nama barang (cth: Mouse Logitech)" required />
        <input v-model="form.kategori" type="text" placeholder="Kategori (cth: Aksesoris Komputer)" required />
        <input v-model.number="form.jumlah_stok" type="number" min="0" placeholder="Stok" required />
        <input v-model="form.lokasi_gudang" type="text" placeholder="Lokasi (cth: Jimbaran - Ruang IT)" required />
        <button type="submit" class="btn-primary" :disabled="isSubmitting">
          {{ isSubmitting ? 'Menyimpan...' : '+ Tambah' }}
        </button>
      </form>
    </section>

    <!-- Toolbar Pencarian & Urutkan -->
    <section class="toolbar">
      <input
        v-model="searchQuery"
        type="search"
        class="search-input"
        placeholder="Cari berdasarkan nama atau kategori barang..."
      />
      <button type="button" class="btn-secondary" @click="toggleSort">
        Urutkan Nama: {{ sortOrder === 'asc' ? 'A → Z' : 'Z → A' }}
      </button>
    </section>

    <!-- Indikator Status Pengambilan Data (Error / Loading / Empty / Data) -->
    <div v-if="errorMessage" class="status-box status-error">
      <span>⚠️ {{ errorMessage }}</span>
      <button type="button" class="btn-secondary" @click="fetchBarang">Muat Ulang</button>
    </div>

    <div v-else-if="isLoading" class="status-box status-loading">
      Memuat data inventaris dari backend...
    </div>

    <div v-else-if="sortedBarang.length === 0" class="status-box status-empty">
      Tidak ada barang yang cocok dengan kata kunci "{{ searchQuery }}".
    </div>

    <section v-else class="table-wrapper">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Nama Barang</th>
            <th>Kategori</th>
            <th>Stok</th>
            <th>Status</th>
            <th>Lokasi Gudang</th>
            <th>Aksi</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in sortedBarang" :key="item.id">
            <td>#{{ item.id }}</td>
            <td><strong>{{ item.nama }}</strong></td>
            <td>{{ item.kategori }}</td>
            <td>
              <div class="stok-controls">
                <button type="button" class="btn-mini" title="Kurangi stok" @click="adjustStok(item, -1)">-</button>
                <span class="stok-number">{{ item.jumlah_stok }}</span>
                <button type="button" class="btn-mini" title="Tambah stok" @click="adjustStok(item, 1)">+</button>
              </div>
            </td>
            <td>
              <span class="badge" :class="getStockStatus(item.jumlah_stok).className">
                {{ getStockStatus(item.jumlah_stok).label }}
              </span>
            </td>
            <td>{{ item.lokasi_gudang }}</td>
            <td>
              <button type="button" class="btn-danger" @click="deleteBarang(item.id)">
                Hapus
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </section>

    <!-- Fitur Bonus: Visualisasi Stok per Kategori (CSS Native) -->
    <section v-if="stokPerKategori.length > 0" class="card">
      <h2>Ringkasan Stok per Kategori</h2>
      <div v-for="kat in stokPerKategori" :key="kat.kategori" class="bar-row">
        <div class="bar-label">
          <span>{{ kat.kategori }}</span>
          <strong>{{ kat.total }} unit</strong>
        </div>
        <div class="bar-track">
          <div class="bar-fill" :style="{ width: kat.persentase + '%' }"></div>
        </div>
      </div>
    </section>
  </div>
</template>

<style>
*,
*::before,
*::after {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  background-color: #f3f4f6;
  color: #111827;
}
</style>

<style scoped>
.container {
  max-width: 1140px;
  margin: 0 auto;
  padding: 1.5rem 1rem;
}

.header {
  margin-bottom: 1.5rem;
}

.header h1 {
  margin: 0 0 0.25rem;
  font-size: 1.75rem;
}

.subtitle {
  margin: 0;
  color: #4b5563;
}

/* 4 Tile Ringkasan - Desktop (>= 1024px) */
.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.tile {
  background: #ffffff;
  border-radius: 10px;
  padding: 1rem 1.25rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.tile-warning {
  border-left: 4px solid #f59e0b;
}

.tile-label {
  font-size: 0.85rem;
  color: #6b7280;
}

.tile-value {
  font-size: 1.75rem;
}

.card {
  background: #ffffff;
  border-radius: 10px;
  padding: 1.25rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
  margin-bottom: 1.5rem;
}

.card h2 {
  margin: 0 0 1rem;
  font-size: 1.1rem;
}

/* Form Tambah */
.add-form {
  display: grid;
  grid-template-columns: 2fr 1.5fr 0.8fr 1.5fr auto;
  gap: 0.75rem;
}

input {
  width: 100%;
  padding: 0.6rem 0.75rem;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  font-size: 0.95rem;
}

/* Toolbar */
.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.search-input {
  flex: 1 1 240px;
}

/* Tombol */
button {
  cursor: pointer;
  border: none;
  border-radius: 6px;
  padding: 0.6rem 1rem;
  font-weight: 600;
  font-size: 0.9rem;
}

.btn-primary {
  background: #2563eb;
  color: #ffffff;
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-secondary {
  background: #e5e7eb;
  color: #1f2937;
}

.btn-danger {
  background: #fee2e2;
  color: #b91c1c;
  padding: 0.4rem 0.75rem;
}

.btn-mini {
  background: #e5e7eb;
  color: #111827;
  padding: 0.15rem 0.5rem;
}

/* Status UI */
.status-box {
  padding: 1.25rem;
  border-radius: 8px;
  text-align: center;
  margin-bottom: 1.5rem;
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  align-items: center;
  gap: 0.75rem;
}

.status-error {
  background: #fef2f2;
  color: #991b1b;
  border: 1px solid #fecaca;
}

.status-loading,
.status-empty {
  background: #ffffff;
  color: #6b7280;
}

/* Tabel */
.table-wrapper {
  background: #ffffff;
  border-radius: 10px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
  overflow-x: auto;
  margin-bottom: 1.5rem;
}

table {
  width: 100%;
  border-collapse: collapse;
  min-width: 680px;
}

th,
td {
  padding: 0.85rem 1rem;
  text-align: left;
  border-bottom: 1px solid #e5e7eb;
}

th {
  background: #f9fafb;
  font-size: 0.85rem;
  color: #4b5563;
}

.stok-controls {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}

.stok-number {
  min-width: 1.5rem;
  text-align: center;
  font-weight: 600;
}

/* Conditional Badges */
.badge {
  display: inline-block;
  padding: 0.25rem 0.65rem;
  border-radius: 999px;
  font-size: 0.8rem;
  font-weight: 600;
}

.badge-aman {
  background: #dcfce7;
  color: #166534;
}

.badge-menipis {
  background: #fef3c7;
  color: #92400e;
}

.badge-habis {
  background: #fee2e2;
  color: #991b1b;
}

/* Visualisasi Bar Kategori (CSS Native) */
.bar-row {
  margin-bottom: 0.75rem;
}

.bar-label {
  display: flex;
  justify-content: space-between;
  font-size: 0.9rem;
  margin-bottom: 0.25rem;
}

.bar-track {
  height: 10px;
  background: #e5e7eb;
  border-radius: 999px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  background: #2563eb;
  border-radius: 999px;
  transition: width 0.3s ease;
}

/* Breakpoint Tablet (768px - 1023px) */
@media (max-width: 1023px) {
  .summary-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .add-form {
    grid-template-columns: repeat(2, 1fr);
  }

  .add-form .btn-primary {
    grid-column: span 2;
  }
}

/* Breakpoint Mobile (< 768px, aman di 375px) */
@media (max-width: 767px) {
  .header h1 {
    font-size: 1.4rem;
  }

  .summary-grid {
    grid-template-columns: 1fr;
  }

  .add-form {
    grid-template-columns: 1fr;
  }

  .add-form .btn-primary {
    grid-column: span 1;
  }

  .toolbar button {
    width: 100%;
  }
}
</style>