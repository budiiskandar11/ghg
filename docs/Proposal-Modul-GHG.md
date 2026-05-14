# Proposal: Suite Modul Inventarisasi Gas Rumah Kaca (GHG) di Odoo

**Versi dokumen:** 1.0  
**Target platform:** Odoo 19  
**Lisensi modul inti:** LGPL-3  

---

## 1. Ringkasan eksekutif

Paket modul **project_ghg** menyediakan fondasi **inventarisasi emisi GRK** di Odoo: master data taksonomi (sektor IPCC, kategori, sumber, gas dan GWP), **faktor emisi** dan **harga faktor** (bahan bakar dan listrik), **fasilitas**, **unit operasi**, **aset kendaraan**, serta **pencatatan emisi** dengan agregasi ke **butir emisi** dan **pelaporan** bergaya **ISO 14064-1** (pernyataan inventori PDF). Antarmuka backend dilengkapi **dashboard** inventori dan **dashboard per tipe emisi**, serta **API HTTP JSON** untuk integrasi front-end eksternal (misalnya Next.js). Modul **GHG Website** menambahkan halaman publik edukasi dan ringkasan jejak karbon.

Tujuan proposal ini adalah mendeskripsikan **nilai bisnis**, **ruang lingkup fungsional**, dan **landasan teknis** agar keputusan investasi, rollout, atau audit arsitektur dapat dilakukan secara terstruktur.

---

## 2. Latar belakang dan masalah yang dipecahkan

Organisasi yang melaporkan emisi (CSR, compliance, supply chain, atau target net-zero) membutuhkan:

- **Satu sumber kebenaran** untuk faktor emisi, GWP, dan harga referensi per perusahaan / OU.
- **Pelacakan aktivitas** (energi, bahan bakar, listrik impor, perjalanan rel, dll.) ke **ton CO₂e** yang konsisten dengan metodologi IPCC / nasional.
- **Pelaporan** yang dapat diaudit dan diekspor, tidak hanya spreadsheet terpisah.

Odoo sebagai ERP sudah memegang **perusahaan**, **unit organisasi**, dan data operasional; modul GHG menambahkan **lapisan sustainability** yang terintegrasi dengan model tersebut.

---

## 3. Ruang lingkup produk

| Area | Deskripsi singkat |
|------|-------------------|
| **Konfigurasi sistem** | Seksi emisi, sektor IPCC, gas & GWP, kategori emisi, sumber emisi, jarak perjalanan kereta api, faktor emisi. |
| **Konfigurasi perusahaan** | Harga faktor (bahan bakar & listrik), tag dan kendaraan, fasilitas, operating unit (via modul `operating_unit`). |
| **Inventori** | Entri emisi, jalur khusus kategori 2.1 (listrik impor), butir emisi (agregasi gas / CO₂e). |
| **Pelaporan & analitik** | Wizard pernyataan inventori ISO 14064-1 (PDF), analisis butir emisi, dua dashboard backend. |
| **Integrasi & publik** | Endpoint `/ghg/api/footprint` dan `.json`; website edukasi + dashboard ringkas (modul terpisah). |

---

## 4. Komposisi modul

### 4.1 `ghg_base` (inti)

- **Kategori:** Sustainability  
- **Dependensi utama:** `base`, `web`, `uom`, `operating_unit`  
- **Ringkasan manifest:** inventori GHG dan pelaporan bergaya ISO 14064-1; backend siap integrasi Next.js.

**Model bisnis utama (contoh):** fasilitas, faktor emisi (+ baris per gas), entri emisi, butir emisi, harga faktor, gas emisi (GWP, horizon waktu, sumber penilaian AR4/AR5/AR6), sektor IPCC, seksi emisi, kategori/sumber emisi, jarak perjalanan kereta, kendaraan & tag, wizard laporan inventori, data dashboard.

**Fitur UI backend:**

- Menu **GHG emissions**: Dashboard, Dashboard per tipe emisi, Inventory, Reporting, **Configuration** (dibagi **System configuration** dan **Company configuration**).
- Aset front-end: SCSS + OWL/JS untuk dashboard inventori dan dashboard tipe emisi.

**Keamanan & multi-perusahaan:**

- Aturan rekaman (`ir.rule`) untuk fasilitas, entri emisi, butir emisi, dan harga faktor terhadap `company_id`.
- Hak akses standar lewat `ir.model.access.csv` dan grup keamanan kustom sesuai kebutuhan modul.

**Pelaporan:**

- Laporan QWeb untuk **pernyataan inventori** (PDF) terdaftar di manifest.

**API publik (catatan produksi):**

- `GET /ghg/api/footprint` dan `/ghg/api/footprint.json` — data ringkas footprint; dokumentasi di kode menekankan pembatasan `company_id` di lingkungan produksi.

### 4.2 `ghg_website` (opsional)

- **Dependensi:** `website`, `ghg_base`  
- Halaman materi konsep inventarisasi karbon dan halaman publik terkait jejak karbon; menu website dan aset SCSS frontend.

---

## 5. Manfaat bagi pengguna bisnis

1. **Konsistensi metodologi** — GWP, horizon, dan referensi faktor dapat distandarkan per organisasi.  
2. **Jejak audit** — Dari master faktor dan harga ke entri dan butir emisi hingga PDF pernyataan.  
3. **Segmentasi lokasi & OU** — Fasilitas dan operating unit mendukung struktur grup / cabang.  
4. **Fleksibilitas saluran** — API JSON mendukung portal eksternal atau laporan executive tanpa login penuh ke Odoo (dengan pengamanan yang tepat).  
5. **Edukasi stakeholder** — Modul website melengkapi tim internal dengan konten publik.

---

## 6. Asumsi dan keterbatasan

- **Odoo 19** dan dependensi yang tercantum di manifest; upgrade major memerlukan uji regresi.  
- **Operating unit** mengasumsikan modul komunitas `operating_unit` tersedia dan dikonfigurasi (grup multi-OU untuk menu terkait).  
- Endpoint API publik saat ini **auth="public"**; untuk produksi perlu kebijakan pembatasan perusahaan / token / rate limit sesuai risiko.  
- Modul diposisikan sebagai **application: False** — biasanya dipasang sebagai bagian dari stack sustainability di atas Odoo inti.

---

## 7. Saran roadmap (di luar ruang lingkup saat ini)

Prioritas dapat disepakati bersama bisnis, contoh:

- Pembatasan dan autentikasi API (API key per perusahaan, CORS selektif).  
- Import massal faktor / harga dari CSV resmi lembaga.  
- Alokasi emisi ke produk / pesanan (carbon accounting lanjutan).  
- Notifikasi ambang batas emisi atau integrasi target SBTi.

---

## 8. Penutup

Suite **project_ghg** memberikan **modul inti inventori dan pelaporan GRK** di Odoo dengan struktur master data yang selaras praktik IPCC, dukungan multi-perusahaan, dan ekstensi website serta API untuk kebutuhan komunikasi dan integrasi digital. Proposal ini dapat dilampirkan pada dokumen RFP internal, BRD ringkas, atau lampiran kontrak lisensi pengembangan.

*Dokumen ini menggambarkan kapabilitas berdasarkan struktur repositori `project_ghg` pada saat penyusunan; detail field dan alur bisnis dapat dilengkapi dari spesifikasi teknis atau user guide terpisah.*
