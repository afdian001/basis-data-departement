# Spesifikasi Tabel Master — Basis Data Distributor

> **Mesin basis data (engine):** MySQL 8+ (penyimpanan InnoDB, penamaan `utf8mb4`)
> **Ruang lingkup:** daftar tabel master (16) **dan** tabel transaksi (12 dokumen, 23 tabel),
> skema, justifikasi, batasan, dan kondisi berhasil/gagal per tabel.
> **Di luar spek:** DDL/DML/DCL — file terpisah
> (`ddl_master.sql`, `dml_seed.sql`, `dcl_contoh.sql`; `ddl_transaksi.sql` menyusul).

---

## 1. Konteks Bisnis

### 1.1 Perusahaan & Pengguna

Sistem ini untuk **PT Maju Distribusi Sejahtera** (studi kasus), perusahaan distributor
makanan & minuman (FMCG) dengan:

| Atribut | Nilai |
|---------|-------|
| Skala | 3 gudang (1 pusat + 2 cabang), ±2.000 kode barang, ±500 pelanggan |
| Alur utama | Beli dari pemasok → simpan di gudang → jual ke pelanggan → kirim → tagih |
| Pengguna sistem | Bagian penjualan (membuat pesanan), SPV (menyetujui & memantau), gudang (stok & kirim), bagian keuangan (tagihan, harga, piutang/utang) |

### 1.2 Mengapa Butuh Tabel Master

Tabel master adalah **kata-kata dasar** sistem. Tanpa master yang benar:

- **Transaksi tidak bisa divalidasi** — pesanan penjualan tidak dapat diperiksa
  keabsahannya tanpa tahu harga, stok, dan status pelanggan.
- **Laporan tidak akurat** — laporan penjualan per kategori/penjual/kota akan gagal
  kalau klasifikasinya salah.
- **Kontrol hilang** — batas kredit, tempo pembayaran, dan wewenang (siapa boleh
  menyetujui apa) tidak bisa ditegakkan.
- **Data ganda/ragu** — "Toko Barokah" vs "Toko Barokah Cabang 2" jadi dua master
  berbeda, piutang terpecah.

**Prinsip:** setiap entitas di dunia nyata yang (a) punya identitas stabil,
(b) dirujuk berulang oleh transaksi, dan (c) sifatnya berubah lebih jarang daripada
transaksinya → **tabel master**.

### 1.3 Prinsip Desain yang Berlaku untuk Semua Tabel

| Prinsip | Penjelasan |
|---------|-----------|
| Identitas eksplisit | Kunci utama berupa kode `CHAR` panjang tetap (bukan nomor urut otomatis) — mudah dipakai manual oleh admin |
| Hapus lunak | Kolom `status`; tidak ada kolom waktu-hapus → transaksi lama yang menunjuk master tetap bisa ditelusuri |
| Jejak audit | `tgl_dibuat` + `tgl_diubah` (mengisi otomatis) di tabel yang sering berubah (`barang`, `pelanggan`, `stok`); tabel referensi statis tidak perlu, log penuh lewat tabel audit terpisah |
| Konsistensi rujukan | Semua antar-kode memakai kunci asing + aturan "larang hapus bila masih dirujuk" — master tidak boleh punya dependensi aktif |
| Satu tabel melayani banyak proses | Mis. `pelanggan` dipakai bagian penjualan, keuangan, dan pengiriman sekaligus |

---

## 2. Daftar Tabel Master (16)

| No | Tabel | Kelompok | Peran Singkat |
|----|---------|----------|---------------|
| 1 | `departemen` | Struktur organisasi | Pengelompokan karyawan |
| 2 | `kota` | Geografis | Rujukan lokasi pelanggan/pemasok/gudang |
| 3 | `pemasok` | Pihak eksternal | Asal barang (sisi pembelian) |
| 4 | `karyawan` | SDM | Pelaku operasional + pemberi wewenang |
| 5 | `barang` | Produk | Objek bisnis utama (sisi jual & beli) |
| 6 | `pelanggan` | Pihak eksternal | Tujuan barang (sisi penjualan) |
| 7 | `gudang` | Logistik | Lokasi fisik penyimpanan stok |
| 8 | `stok` | Logistik | Jumlah barang per gudang |
| 9 | `satuan` | Produk | Satuan ukur (buah/dus/kg/liter) |
| 10 | `konversi_satuan` | Produk | Rasio konversi satuan per barang |
| 11 | `kategori_barang` | Produk | Klasifikasi barang berjenjang |
| 12 | `harga_jual` | Harga | Daftar harga dasar per barang–satuan–periode |
| 13 | `pricelist_pelanggan` | Harga | Harga khusus per pelanggan |
| 14 | `mata_uang` | Keuangan | Rujukan mata uang |
| 15 | `kurs` | Keuangan | Nilai tukar harian |
| 16 | `kontak` | Hubungan | Orang kontak per pelanggan/pemasok |

**Urutan ketergantungan (untuk pembuatan data/dokumen):**
`kota` → `departemen` → `mata_uang` → `satuan` → `karyawan` → `pelanggan` → `pemasok` → `gudang` → `kategori_barang` → `barang` → `stok` → `konversi_satuan` → `harga_jual` → `pricelist_pelanggan` → `kurs` → `kontak`.

---

## 3. Spesifikasi per Tabel

> Format tiap tabel: **Alasan ada → Dipakai oleh → Skema → Batasan → Kondisi berhasil → Kondisi gagal → Kasus & contoh**.
### 3.1 `departemen`

**Alasan ada:** Karyawan tidak bisa dikelompokkan tanpa wadah. Departemen adalah unit
penggajian, pusat biaya, dan struktur hierarki. Tanpa tabel ini, laporan
"pendapatan vs biaya per departemen" dan wewenang berbasis unit organisasi tidak
mungkin dilakukan.

**Dipakai oleh:** `karyawan.kode_departemen` (kunci asing, wajib diisi).

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_departemen` | CHAR(3) | Kunci utama | Mis. `FIN`, `SLS`, `GUD`, `LOG`, `HRD`, `DIR` |
| `nama_departemen` | VARCHAR(50) | Unik, wajib diisi | Mis. *Keuangan* |
| `keterangan` | VARCHAR(100) | | Opsional |

**Batasan:**
- Kode maksimal 3 karakter, huruf besar A–Z tanpa tanda baca.
- Jumlah baris realistis 5–20; ini bukan entitas bertransaksi.
- Tidak boleh dihapus bila masih dirujuk karyawan (aturan kunci asing "larang
  hapus bila dirujuk").
- Nama unik agar tidak terjadi duplikasi.

**Kondisi berhasil:**
- Departemen baru `SLS` dibuat → langsung bisa dipakai di form karyawan.
- Karyawan pindah departemen: cukup memperbarui `karyawan.kode_departemen`,
  laporan bersejarah tetap bisa dihitung ulang.

**Kondisi gagal:**
- Menyimpan kode `SLS` dua kali → **ditolak** (kunci utama duplikat).
- Menghapus departemen `FIN` padahal masih ada 50 karyawan → **ditolak** (kunci
  asing); karyawannya harus dipindahkan dulu.
- Kode `s` (1 huruf, kecil) → **ditolak di sisi aplikasi** (pola `[A-Z]{3}`).
  Basis data sendiri membolehkannya karena tipe CHAR(3); aturan ini ditegakkan
  oleh aplikasi.

**Kasus & contoh:**
> *Kasus reorganisasi:* divisi penjualan dipecah menjadi `SLS` (Penjualan) dan
> `SPV` (Supervisi). Data awal:
>
> | kode_departemen | nama_departemen |
> |---|---|
> | `FIN` | Keuangan |
> | `SLS` | Penjualan |
> | `GUD` | Gudang |
> | `LOG` | Logistik |
> | `HRD` | Kepegawaian |
>
> Dari 12 orang penjual, sebagian dipindah ke `SPV` → cukup memperbarui data
> karyawan, bukan menghapus departemen.

---

### 3.2 `kota`

**Alasan ada:** Distributor bekerja lintas wilayah. Kota adalah **rujukan lokasi**
minimal untuk pelanggan, pemasok, gudang, dan wilayah kerja penjual. Laporan
"penjualan per kota", pengoptimalan rute pengiriman, dan penentuan gudang sumber
(gudang terdekat) semuanya membutuhkan ini. dipilih level kota (bukan provinsi
atau kecamatan) sebagai jalan tengah: cukup rinci untuk laporan, tidak
sepecah kecamatan yang menuntut pemeliharaan data BPS.

**Dipakai oleh:** `pemasok`, `pelanggan`, `gudang`, `karyawan` (semuanya merujuk
`kode_kota`).

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_kota` | CHAR(6) | Kunci utama | Kode BPS 6 digit (4 digit + `00`), mis. `317500` (Jakarta Pusat) |
| `nama_kota` | VARCHAR(50) | Unik per provinsi, wajib diisi | Mis. *Jakarta Barat* |
| `kode_provinsi` | CHAR(2) | | Kode BPS provinsi, mis. `31` |
| `nama_provinsi` | VARCHAR(50) | | Mis. *DKI Jakarta* |
| `status` | ENUM('aktif','nonaktif') | Bawaan 'aktif' | Kota dinonaktifkan, tidak dihapus |

**Batasan:**
- Kode mengikuti kode BPS (6 digit: 4 digit kode kota/kabupaten + `00`) →
  tidak bentrok, sumber datanya jelas (BPS).
- Keunikan nama berlaku **per provinsi**: kunci unik (`kode_provinsi`,
  `nama_kota`). Kota bernama sama di provinsi berbeda diperbolehkan; nama
  sama di provinsi yang sama tetap satu baris (kode BPS-nya yang bedanya).
- Tidak ada hierarki kota–kota di sini; provinsi hanya atribut untuk menyaring.

**Kondisi berhasil:**
- Data BPS dimuat massal (±900 kota/kabupaten) → semua `kode_kota` unik, laporan
  per provinsi berjalan.
- Pelanggan di *Bandung* → `kode_kota='327301'` → otomatis masuk laporan
  "penjualan Jawa Barat".

**Kondisi gagal:**
- Impor data BPS berulang (baris ganda) → **ditolak** karena kunci utama
  duplikat; gunakan `INSERT ... ON DUPLICATE KEY UPDATE` agar aman.
- Menyimpan kota dengan `kode_kota='BANDUNG'` → **gagal di sisi aplikasi**
  (harus 6 digit numerik BPS) — sistem menolak karena kode tidak standar akan
  merusak penyambungan data dengan data BPS lainnya.
- Menghapus `327301` padahal masih ada 40 pelanggan → **ditolak**; kota hanya
  dinonaktifkan.

**Kasus & contoh:**
> *Kasus rute pengiriman:* gudang pusat `G001` di Cikarang, cabang `G002` di
> Bandung. Sistem harus tahu bahwa pelanggan *Toko Barokah*
> (`kode_kota='357102'`, Surabaya) tidak mungkin dilayani cepat dari Bandung —
> keputusan "barang diambil dari gudang mana" berawal dari kolom `kode_kota` di
> master pelanggan dan master gudang.

| kode_kota | nama_kota | kode_provinsi | nama_provinsi |
|---|---|---|---|
| `317500` | Jakarta Pusat | `31` | DKI Jakarta |
| `327301` | Kota Bandung | `32` | Jawa Barat |
| `357102` | Kota Surabaya | `35` | Jawa Timur |

---

### 3.3 `pemasok`

**Alasan ada:** Sisi pembelian distributor = pemasok. Tanpa master ini:
- surat order pembelian (PO) tidak tahu harus dikirim dan ditagih ke siapa;
- harga beli per barang tidak memiliki sumber;
- bagian keuangan tidak bisa menilai kinerja pemasok (ketepatan pengiriman,
  diskon).

Satu baris `pemasok` mewakili **satu entitas hukum** (PT/Toko/CV), bukan orang
khususnya — orangnya ada di tabel `kontak`.

**Dipakai oleh:** `barang.kode_pemasok` (pemasok utama), `kontak`, dan
`purchase_order` (§4.1).

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_pemasok` | CHAR(5) | Kunci utama | Mis. `P0001` |
| `nama_pemasok` | VARCHAR(100) | Unik, wajib diisi | Mis. *PT Aqua Nusantara* |
| `alamat` | VARCHAR(150) | | |
| `no_telepon` | VARCHAR(20) | | |
| `email` | VARCHAR(100) | | |
| `kode_kota` | CHAR(6) | Kunci asing ke `kota`, wajib diisi | Kota domisili |
| `npwp` | VARCHAR(20) | | Untuk faktur pajak |
| `top_default` | TINYINT UNSIGNED | Bawaan 30 | Tempo pembayaran bawaan (hari), 0–120 |
| `status` | ENUM('aktif','nonaktif','blacklist') | Bawaan 'aktif' | |

**Batasan:**
- Satu entitas hukum = satu baris (nama unik + pemeriksaan NPWP di aplikasi).
- `top_default` 0–120 hari; di atas 120 ditolak (di luar kebijakan perusahaan).
- `blacklist`: tidak boleh dipakai untuk PO baru; data bersejarah tetap utuh.
- `nonaktif`: tidak boleh dipakai transaksi baru, boleh diaktifkan kembali.
- NPWP tidak wajib untuk pemasok kecil di bawah ambang batas, tetapi wajib bila
  melampauinya (divalidasi di aplikasi saat membuat faktur pajak).

**Kondisi berhasil:**
- Pemasok baru disetujui bagian keuangan → disimpan sebagai `P0007`, status
  `aktif`, tempo bawaan 30 hari → langsung bisa dipilih di form barang dan PO.
- Pemasok sering terlambat mengirim → status `nonaktif` → PO baru menolak
  memilihnya, PO lama tetap bisa diproses.

**Kondisi gagal:**
- Menyimpan `P0007` dengan nama *PT Aqua Nusantara* padahal sudah ada `P0001`
  bernama sama → **ditolak** karena nama unik; admin harus memeriksa apakah
  entitasnya sama (salah ketik) atau berbeda cabang (perlu nama berbeda).
- PO baru memilih pemasok berstatus `blacklist` → **ditolak sistem** dengan
  pesan: "Pemasok berstatus blacklist tidak dapat dipakai pada dokumen baru".
- Mengubah `top_default` menjadi 150 → **gagal validasi** (rentang 0–120).

**Kasus & contoh:**
> *Kasus dua entitas kemiripan:* "PT Aqua Nusantara" (`P0001`, induk perusahaan,
> Bandung) dan "PT Aqua Nusantara – Divisi Ekspor" (`P0009`, kontrak terpisah,
> Jakarta). Sistem memaksakan dua baris terpisah karena NPWP dan fakturnya
> berbeda; laporan "pembelian per pemasok" pun tidak tercampur.
>
> *Kasus daftar hitam:* `P0004` sering mengirim barang yang sudah kedaluwarsa
> → status `blacklist`. PO-2026-0331 yang masih berjalan (dibuat sebelum
> masuk daftar hitam) tetap sah; PO baru menolak `P0004`.

| kode_pemasok | nama_pemasok | kode_kota | top_default | status |
|---|---|---|---|---|
| `P0001` | PT Aqua Nusantara | `327301` | 30 | aktif |
| `P0004` | PT Snack Cendekia | `357102` | 14 | blacklist |
| `P0009` | PT Aqua Nusantara – Divisi Ekspor | `317500` | 45 | aktif |

---

### 3.4 `karyawan`

**Alasan ada:** Karyawan adalah **pelakunya** hampir semua proses: penjual membuat
pesanan penjualan, gudang memproses pengiriman, SPV menyetujui, bagian keuangan
menyetujui harga. Tanpa master ini:
- tidak ada jejak "siapa yang melakukan apa" (kolom pembuat di transaksi tidak
  punya rujukan);
- wewenang berbasis peran tidak bisa ditegakkan;
- hierarki (atasan langsung) untuk laporan dan rantai persetujuan lenyap;
- komisi penjual tidak bisa dihitung.

Konsep penting dari spesifikasi awal: **"karawan" = karyawan yang punya
departemen** — diwujudkan dengan kolom `kode_departemen` yang wajib diisi.

**Dipakai oleh:** `pelanggan` (penjual & SPV penanggung jawab), `gudang`
(penanggung jawab), `karyawan` (atasan, merujuk dirinya sendiri), dan
semua tabel transaksi §4 (kolom pembuat, pengesah, kurir, penghitung).

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_karyawan` | CHAR(5) | Kunci utama | Mis. `K0001` |
| `nama_karyawan` | VARCHAR(50) | Wajib diisi | |
| `jabatan` | VARCHAR(50) | | Bebas, mis. *Staff Pemasaran* |
| `role` | ENUM('sales','spv','gudang','finance','admin','manajer','direktur') | Wajib diisi | Peran fungsional untuk wewenang |
| `kode_departemen` | CHAR(3) | Kunci asing ke `departemen`, wajib diisi | Wajib memiliki departemen |
| `kode_atasan` | CHAR(5) | Kunci asing ke `karyawan`, boleh kosong | Atasan langsung (direktur = kosong) |
| `kode_kota` | CHAR(6) | Kunci asing ke `kota`, boleh kosong | Kota domisili (satu kota per karyawan — batasan desain) |
| `tgl_masuk` | DATE | Wajib diisi | |
| `no_telepon` | VARCHAR(20) | | |
| `email` | VARCHAR(100) | Unik, boleh kosong | |
| `status` | ENUM('aktif','cuti','resign','phk') | Bawaan 'aktif' | |

**Batasan:**
- `role` dan `jabatan` sengaja dipisah: `jabatan` label bebas untuk tampilan,
  `role` nilai tetap untuk logika wewenang. (Jangan memakai `jabatan` untuk
  wewenang — orang akan mengubahnya, lalu sistemnya yang patah.)
- `kode_atasan` tidak boleh membentuk **lingkaran** (A atasannya B, B atasannya
  A) — dicek oleh aplikasi saat disimpan.
- Karyawan `resign`/`phk` **tidak boleh** menjadi penjual/SPV baru bagi
  pelanggan, tetapi boleh tetap tercatat sebagai pembuat dokumen lama
  (keutuhan data bersejarah).
- Satu karyawan = satu departemen, satu peran (multi-peran belum didukung;
  bila perlu, buat tabel penghubung).
- `kode_atasan` harus kosong atau menunjuk karyawan lain (tidak boleh
  menunjuk dirinya sendiri).

**Kondisi berhasil:**
- Penjual `K0012` masuk → peran `sales`, departemen `SLS`, atasannya SPV
  `K0005` → tiga hari kemudian bisa menjadi penjual penanggung jawab pelanggan
  di Surabaya.
- SPV `K0005` resign → status `resign`; pesanan SO-2026-1204 yang ia setujui
  tetap sah dan dapat dilacak; sistem menolak `K0005` sebagai SPV baru.
- Query rantai persetujuan: `K0012 → K0005 → K0003 (manajer) → kosong`,
  memakai CTE rekursif pada kolom `kode_atasan`.

**Kondisi gagal:**
- Menyimpan `K0020` dengan `kode_departemen='XXX'` (tidak ada di `departemen`)
  → **ditolak** kunci asing.
- Mengisi `kode_atasan='K0020'` pada `K0020` (dirinya sendiri) → **gagal
  validasi aplikasi**.
- Mengisi atasan `K0005` = `K0012` padahal atasan `K0012` = `K0005` (lingkaran)
  → **gagal validasi aplikasi** ("rantai persetujuan menggantung" — dokumen
  tidak akan pernah bisa disetujui).
- Mengubah peran `K0005` dari `spv` ke `sales` padahal ia adalah SPV penanggung
  jawab 20 pelanggan → sistem memberi peringatan dan menolak sampai penugasan
  ulang selesai (aturan bisnis di sisi aplikasi).
- Menyimpan dua baris dengan `email='andi@perusahaan.id'` → **ditolak** karena
  email unik.

**Kasus & contoh:**
> *Kasus wewenang harga:* penjual `K0012` memasukkan pesanan dengan diskon 8%
> → sistem memeriksa perannya `sales` (diskon maksimal 3%) → **ditolak**,
> dinaikkan ke atasannya `K0005` (peran `spv`, diskon maksimal 10%) →
> disetujui → dokumen tersimpan dengan `approved_by='K0005'`. Seluruh alur ini
> hanya mungkin karena kolom peran dan atasan ada di master.
>
> *Kasus komisi:* akhir bulan, laporan "komisi penjual" = jumlah omzet per
> `kode_sales` × 1,5%, dikelompokkan per `kode_kota` wilayah — tidak bisa
> dihitung bila penjual tidak tercatat di master pelanggan lewat master
> karyawan ini.

| kode_karyawan | nama | role | dep | atasan | status |
|---|---|---|---|---|---|
| `K0001` | Budi Santoso | direktur | `DIR` | kosong | aktif |
| `K0003` | Siti Rahayu | manajer | `SLS` | `K0001` | aktif |
| `K0005` | Andi Wijaya | spv | `SLS` | `K0003` | aktif |
| `K0012` | Dewi Lestari | sales | `SLS` | `K0005` | aktif |
### 3.5 `barang`

**Alasan ada:** Barang adalah **inti dari** bisnis distribusi — pembelian, stok,
penjualan, pengiriman, dan penagihan semuanya berputar di sini. Spesifikasi
awal menegaskan barang memiliki **nama, jenis, asal (pemasok), tujuan**;
semuanya diwujudkan, dengan perbaikan: "jenis" dinormalisasi menjadi
`kategori_barang` (lihat 3.11) agar laporan tidak kacau oleh teks bebas.

**Dipakai oleh:** `stok`, `konversi_satuan`, `harga_jual`, `pricelist_pelanggan`,
`pemasok` (asal), `pelanggan` (tujuan bawaan).

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_barang` | CHAR(6) | Kunci utama | Mis. `B00001` |
| `nama_barang` | VARCHAR(100) | Wajib diisi | Mis. *SariKaya Original 250ml* |
| `kode_barkode` | CHAR(13) | Unik, boleh kosong | EAN/GTIN-13, mis. `8998860012345`; kosong untuk barang tanpa kode |
| `kode_kategori` | CHAR(5) | Kunci asing ke `kategori_barang`, wajib diisi | Klasifikasi (pengganti kolom `jenis` teks bebas) |
| `kode_satuan_base` | CHAR(3) | Kunci asing ke `satuan`, wajib diisi | Satuan dasar stok (mis. `PCS`) |
| `kode_pemasok` | CHAR(5) | Kunci asing ke `pemasok`, wajib diisi | **Asal** barang (pemasok utama) |
| `kode_tujuan` | CHAR(6) | Kunci asing ke `pelanggan`, boleh kosong | **Tujuan** bawaan: pelanggan utama |
| `berat_per_unit` | DECIMAL(10,3) | Bawaan 0 | kg per satuan dasar (untuk perencanaan muatan) |
| `volume_per_unit` | DECIMAL(10,3) | Bawaan 0 | m³ per satuan dasar |
| `harga_beli_avg` | DECIMAL(15,2) | Bawaan 0 | Harga beli rata-rata (metode rata-rata bergerak) |
| `status` | ENUM('aktif','nonaktif','discontinued') | Bawaan 'aktif' | |
| `tgl_dibuat` | DATETIME | Otomatis saat disimpan | Jejak audit |
| `tgl_diubah` | DATETIME | Otomatis saat diperbarui | Jejak audit |

**Batasan:**
- **Kode tidak pernah dipakai ulang** — termasuk setelah `discontinued`.
  Barang lama "dimatikan" lewat `status`, barisnya tetap. (Aturan aplikasi;
  basis data menjamin keunikannya.)
- **Satu barang = satu pemasok utama** dalam lingkup ini. Multi-pemasok
  (mis. dua pabrik untuk merek sama) belum didukung — tercatat sebagai
  batasan desain.
- `berat_per_unit` dan `volume_per_unit` ≥ 0.
- `harga_beli_avg` **hanya** berubah lewat transaksi penerimaan barang
  (rata-rata bergerak); edit manual dilarang (aturan aplikasi) — kalau bisa
  diedit manual, laporan laba jadi tidak bisa dipercaya.
- `discontinued`: tidak boleh masuk pesanan penjualan/pembelian baru, tetapi
  masih boleh untuk barang kembali dan sisa stok.
- `kode_barkode` (EAN/GTIN-13) unik bila diisi; boleh kosong untuk barang
  tanpa kode (mis. gula curah). Dipakai saat penerimaan barang dan picking.

**Kondisi berhasil:**
- Pesanan penjualan untuk `B00001` 5 dus → sistem mengonversi otomatis
  5 × 24 = 120 `PCS`, memeriksa kecukupan stok.
- Laporan margin: harga jual dus `43.500` − `harga_beli_avg` per `PCS` × 24
  → margin per dus benar.

**Kondisi gagal:**
- Membuat barang baru dengan kode `B00001` yang sudah dipakai produk lama →
  **ditolak** kunci utama; admin dibuat sadar bahwa itu duplikasi, bukan
  kebetulan.
- Pesanan penjualan baru memilih barang berstatus `discontinued` → **ditolak
  sistem**.
- Barang baru disimpan tanpa `kode_satuan_base` → **gagal validasi** (stok dan
  harga tidak bisa dihitung tanpa satuan dasar).
- Dua barang memakai `kode_barkode` sama → **ditolak** kunci unik; barcode
  sama artinya produk yang sama, harus satu kode barang.

**Kasus & contoh:**
> *Kasus peluncuran produk:* pabrik memberi produk baru "NesWise 250ml". Alur
> master yang harus ada **sebelum** barang bisa dijual:
> 1. kategori `MINMN` → `MNSFT` sudah ada ✓;
> 2. barang `B00500` dibuat, satuan dasar `PCS`, pemasok `P0001`, berat
>    0,30 kg;
> 3. konversi `1 dus = 12 PCS` dibuat;
> 4. harga jual ecer/grosir per `dus` dibuat;
> 5. PO ke `P0001` → penerimaan → stok dan `harga_beli_avg` terbentuk.
> Lewatkan langkah 3? Pesanan dalam dus **gagal** karena belum ada konversi.
>
> *Kasus penghentian:* "NesWise" dihentikan pabriknya → `status='discontinued'`.
> Sisa stok masih bisa dikirim (dijual habis), tetapi pesanan penjualan baru
> menolaknya. Kode `B00500` tidak akan pernah dipakai untuk produk lain.

| kode_barang | nama_barang | kat | satuan_base | pemasok | tujuan_default | status |
|---|---|---|---|---|---|---|
| `B00001` | AquaFresh 600ml | `MNSFT` | `PCS` | `P0001` | kosong | aktif |
| `B00002` | Gula Kristal 500g | `PBR` | `KG` | `P0002` | kosong | aktif |
| `B00500` | NesWise 250ml | `MNSFT` | `PCS` | `P0001` | kosong | discontinued |

---

### 3.6 `pelanggan`

**Alasan ada:** Pelanggan adalah **tujuan barang** (menyempurnakan spesifikasi
awal: barang memiliki asal *dan* tujuan). Tanpa master ini: pesanan tidak
memiliki alamat pengiriman, piutang tidak bisa dihitung per entitas, batas
kredit dan tempo tidak bisa dikendalikan, dan satu toko bisa tercatat dua kali
dengan nama berbeda ("Toko Barokah" vs "Toko Barokah Cg. Slamet") — piutang
terpecah, pelanggan merasa sering ditagih ganda.

**Dipakai oleh:** `barang.kode_tujuan` (tujuan bawaan), `kontak`,
`sales_order` (§4.3), `delivery_order` (§4.4), `sales_invoice` (§4.5),
`ar_payment` (§4.10).

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_pelanggan` | CHAR(6) | Kunci utama | Mis. `C00001` |
| `nama_pelanggan` | VARCHAR(100) | Wajib diisi | |
| `nama_pemilik` | VARCHAR(50) | | |
| `alamat_kirim` | VARCHAR(200) | Wajib diisi | Dasar pengiriman |
| `alamat_tagih` | VARCHAR(200) | | Bila berbeda dari alamat kirim |
| `kode_kota` | CHAR(6) | Kunci asing ke `kota`, wajib diisi | Dasar laporan per kota & rute |
| `kode_sales` | CHAR(5) | Kunci asing ke `karyawan`, boleh kosong | Penjual penanggung jawab |
| `kode_spv` | CHAR(5) | Kunci asing ke `karyawan`, boleh kosong | SPV pembina |
| `npwp` | VARCHAR(20) | | Untuk faktur pajak |
| `email` | VARCHAR(100) | | Tujuan tagihan/laporan |
| `no_telepon` | VARCHAR(20) | | |
| `limit_kredit` | DECIMAL(15,2) | Bawaan 0 | 0 = bayar di tempat (COD) |
| `top` | TINYINT UNSIGNED | Bawaan 30 | Tempo pembayaran (hari), 0–180 |
| `tipe_pelanggan` | ENUM('ecer','grosir','key_account','modern_trade','ecommerce') | Bawaan 'ecer' | Menentukan jenjang harga & layanan bawaan |
| `status` | ENUM('aktif','nonaktif','blocked','blacklist') | Bawaan 'aktif' | |
| `tgl_bergabung` | DATE | | |
| `tgl_dibuat` | DATETIME | Otomatis saat disimpan | Jejak audit |
| `tgl_diubah` | DATETIME | Otomatis saat diperbarui | Jejak audit |

**Batasan:**
- `limit_kredit` ≥ 0; nilai 0 = hanya transaksi bayar di tempat. `top`
  0–180 hari.
- `alamat_kirim` wajib — surat pengiriman tanpa alamat tidak bisa diproses
  kurir/gudang.
- `blocked`: tidak bisa membuat pesanan baru, piutang lama tetap ditagih.
  `blacklist`: ditahan karena kecurangan/penyalahgunaan berat — hanya manajer
  yang boleh memberi status ini.
- `tipe_pelanggan` menentukan jenjang harga bawaan: `modern_trade`/
  `key_account` memakai harga khusus bila ada; `ecer` memakai harga ecer.
- **Prinsip salinan (snapshot):** perubahan master (alamat, kota, batas) tidak
  mengubah dokumen lama — dokumen menyimpan salinannya saat dibuat (aturan
  aplikasi).

**Kondisi berhasil:**
- Pesanan `C00002` (batas 50 juta) dengan piutang terbuka 48 juta + pesanan
  baru 5 juta = 53 juta > 50 juta → pesanan berstatus **ditahan**, perlu
  persetujuan manajer (peran `manajer`).
- Laporan piutang berdasar umur tagihan per pelanggan + rata-rata hari
  penagihan (DSO) keluar otomatis dari `top` & status pembayaran.

**Kondisi gagal:**
- Pesanan penjualan baru ke pelanggan berstatus `blocked` → **ditolak sistem**.
- Menyimpan `C00007` dengan `kode_kota='99999'` (kota tidak ada) → **ditolak**
  kunci asing; admin harus menambah kota di master dulu (prinsip master lebih
  dulu).
- Dua pelanggan "Toko Barokah" di kota berbeda → sistem **memberi peringatan**
  duplikasi nama; kalau memang entitas berbeda, beri pembeda — kalau salah
  ketik, gabungkan.

**Kasus & contoh:**
> *Kasus pengendalian kredit:* `C00002` PT Retail Nusantara (`key_account`,
> batas 50 juta, tempo 60 hari). 15/12/2026: pesanan baru 8 juta, piutang
> terbuka 45 juta → total 53 juta > batas → pesanan ditahan, SPV
> mengesahkan → dilanjutkan. 14/2/2027: tagihan melewati tempo 60 hari tanpa
> pembayaran → sistem otomatis membuat tugas penagihan untuk penjual
> penanggung jawab + pengingat lewat email; lewat 3 siklus →
> `status='blocked'` sampai pembayaran masuk.
>
> *Kasus bayar di tempat:* `C00010` warung kelontong, `limit_kredit=0` →
> semua pesannya harus dibayar saat pengiriman (bayar di tempat); sistem
> menolak pilihan "tempo".

| kode_pelanggan | nama_pelanggan | tipe | limit_kredit | top | status |
|---|---|---|---|---|---|
| `C00001` | Toko Berkah | ecer | 0 | 0 | aktif |
| `C00002` | PT Retail Nusantara | key_account | 50000000 | 60 | aktif |
| `C00007` | Minimarket Sinar Jaya | modern_trade | 25000000 | 45 | blocked |

---

### 3.7 `gudang`

**Alasan ada:** Distributor dengan lebih dari satu lokasi fisik harus tahu
**stoknya ada di mana** sebelum menjual atau mengirim. Gudang adalah sumber
dan tujuan semua pergerakan stok (penerimaan, pengiriman, transfer). Tanpa
tabel ini, stok jadi "satu tumpukan" — laporan per cabang dan transfer internal
tidak mungkin dilakukan.

**Dipakai oleh:** `stok` (kunci gabungan), `delivery_order` (§4.4), `stock_transfer` (§4.6), `stock_opname` (§4.7).

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_gudang` | CHAR(4) | Kunci utama | `G001` pusat, `G002` cabang, `KSG1` konsinyasi, `T001` transit, `RJ1` barang kembali |
| `nama_gudang` | VARCHAR(50) | Wajib diisi | |
| `tipe_gudang` | ENUM('pusat','cabang','konsinyasi','transit','reject') | Wajib diisi | Menentukan operasi yang diizinkan |
| `kode_kota` | CHAR(6) | Kunci asing ke `kota` | Lokasi fisik |
| `alamat` | VARCHAR(200) | | |
| `penanggung_jawab` | CHAR(5) | Kunci asing ke `karyawan`, boleh kosong | Kepala gudang (peran gudang) |
| `kapasitas_maks` | DECIMAL(12,2) | Bawaan 0 | Patokan perencanaan (bukan keterbatasan keras) |
| `status` | ENUM('aktif','tutup','maintenance') | Bawaan 'aktif' | |

**Batasan:**
- `tipe_gudang` membatasi operasi yang sah (aturan aplikasi):
  - `pusat`/`cabang`: semua operasi (terima, kirim, transfer, hitung fisik);
  - `konsinyasi`: stok milik pelanggan/mitra — hanya perhitungan dan
    pengembalian;
  - `transit`: hanya tempat persinggahan, tidak menerima pengiriman keluar;
  - `reject`: hanya barang kembali/rusak.
- `penanggung_jawab` harus karyawan berstatus `aktif` dengan peran `gudang`.
- Gudang tidak boleh ditutup (`status='tutup'`) selama masih ada stok
  terbuka.

**Kondisi berhasil:**
- Transfer internal `B00001` dari `G001` ke `G002` sebanyak 500 `PCS`: stok
  `G001` berkurang, `G002` bertambah, total perusahaan tetap — terlihat di
  laporan.
- Surat pengiriman hanya keluar dari gudang yang memang memiliki stok di
  lokasi tersebut.

**Kondisi gagal:**
- Surat pengiriman dari gudang berstatus `maintenance` → **ditolak sistem**
  (gudang sedang dalam perbaikan).
- Mengatur `status='tutup'` pada `G002` yang masih menyimpan 340 kode barang
  → **ditahan**; stok harus dipindahkan dulu/didorong habis.
- Mengisi `penanggung_jawab='K0099'` (karyawan bagian penjualan) → **gagal
  validasi** peran.

**Kasus & contoh:**
> *Kasus konsinyasi:* distributor menempatkan 1.000 karton di rak mitra
> modern trade (gudang `KSG1`, tipe `konsinyasi`). Barang itu **bukan stok
> milik distributor** sampai terjual — laporan laba rugi memisahkan stok
> konsinyasi dari stok sendiri. Penagihan bulannya memakai data penjualan rak
> mitra (perhitungan), bukan surat pengiriman biasa.

| kode_gudang | nama_gudang | tipe | kota | PIC | status |
|---|---|---|---|---|---|
| `G001` | Gudang Pusat Cikarang | pusat | `327401` | `K0021` | aktif |
| `G002` | Cabang Bandung | cabang | `327301` | `K0022` | aktif |
| `KSG1` | Rak Indomart area CBD | konsinyasi | `317500` | kosong | aktif |

---

### 3.8 `stok`

**Alasan ada:** Tabel ini menjawab pertanyaan yang paling sering muncul di
distributor: **"stoknya masih berapa?"** — per barang per gudang. Ia
membatasi penjualan (mencegah terjual melebihi stok), memicu pesanan ulang
(stok di bawah minimum), dan menjadi dasar stock opname (perhitungan fisik
stok). Bukan tabel master murni (nilainya berubah tiap transaksi), tetapi
diletakkan di sini karena seluruh logika ketersediaan bergantung padanya.

**Dipakai oleh:** validasi kuantitas pesanan penjualan/pengiriman (§4.3–4.4),
laporan pesanan ulang, stock opname.

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_barang` | CHAR(6) | Bagian kunci gabungan, kunci asing ke `barang` | |
| `kode_gudang` | CHAR(4) | Bagian kunci gabungan, kunci asing ke `gudang` | |
| `qty_on_hand` | DECIMAL(12,3) | Bawaan 0 | Stok fisik tercatat |
| `qty_allocated` | DECIMAL(12,3) | Bawaan 0 | Terkunci untuk pesanan yang belum dikirim |
| `qty_available` | DECIMAL(12,3) | Kolom hasil hitung: `qty_on_hand` − `qty_allocated` (tersimpan) | Hanya dibaca |
| `qty_min` | DECIMAL(12,3) | Bawaan 0 | Titik pesan ulang |
| `qty_max` | DECIMAL(12,3) | Bawaan 0 | Batas atas level stok |
| `lokasi_rak` | VARCHAR(20) | | Mis. `A3-07` |
| `tgl_last_opname` | DATE | | Tanggal stock opname terakhir |
| `tgl_dibuat` | DATETIME | Otomatis saat disimpan | |
| `tgl_diubah` | DATETIME | Otomatis saat diperbarui | |

> **Kunci unik:** (`kode_barang`, `kode_gudang`) — satu baris per pasangan.

**Batasan:**
- `qty_on_hand` ≥ 0, `qty_allocated` ≥ 0, dan `qty_allocated` ≤
  `qty_on_hand` (dicek keterbatasan basis data — stok fisik tidak mungkin
  negatif, dan tidak bisa terkunci melebihi yang ada).
- `qty_available` adalah **kolom hasil hitung** — tidak bisa diisi manual;
  salah ketik angka tidak mungkin terjadi.
- Perubahan hanya lewat transaksi resmi (penerimaan, pengiriman keluar,
  transfer, stock opname) — tidak ada "edit stok manual" (aturan aplikasi;
  kalau ada, akuntansinya hancur).
- `qty_min` ≤ `qty_max`.

**Kondisi berhasil:**
- Cek ketersediaan pesanan 300 `PCS` `B00001` di `G001`: tersedia 700 →
  **cukup**, `qty_allocated` naik 300 saat pesanan disetujui.
- Tersedia 400 < `qty_min` 500 → penanda pesanan ulang menyala di dasbor
  pembelia.

**Kondisi gagal:**
- Pesanan disetujui untuk 800 `PCS` padahal tersedia 700 → **ditolak sistem**
  ("stok tidak mencukupi, tersedia 700 PCS").
- Mencoba memperbarui `qty_on_hand` langsung menjadi 9999 (memotong jalur
  transaksi) → **ditolak** (hanya pemicu transaksi resmi yang boleh
  mengubahnya).
- Setelah stock opname fisik: tercatat 700, fisik 694 → selisih 6 `PCS`
  dicatat lewat transaksi stock opname (bukan edit manual),
  `tgl_last_opname` diperbarui.

**Kasus & contoh — alur angka `B00001` di `G001`:**

| Peristiwa | tercatat | terkunci | tersedia |
|---|---|---|---|
| Awal | 1000 | 0 | 1000 |
| Pesanan-0142 disetujui (300 PCS) | 1000 | 300 | 700 |
| Pengiriman-0088 dikirim (300 PCS) | 700 | 0 | 700 |
| Penerimaan-0031 terima 500 | 1200 | 0 | 1200 |
| Pesanan-0151 disetujui (400) | 1200 | 400 | 800 |
### 3.9 `satuan`

**Alasan ada:** Distributor menyimpan barang dalam satuan dasar (PCS, KG)
tapi menjualnya dalam satuan dagang (dus, karton, keping). Tanpa daftar
satuan standar, form akan menulis satuan secara bebas ("kotak", "carton",
"dus") dan konversi menjadi mustahil. Tabel ini menjadi kamus satuan.

**Dipakai oleh:** `barang` (satuan dasar), `konversi_satuan` (dari/ke),
`harga_jual` & `pricelist_pelanggan` (harga per satuan).

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_satuan` | CHAR(3) | Kunci utama | `PCS`, `DUS`, `KRT`, `KG`, `LTR`, `KPK` |
| `nama_satuan` | VARCHAR(30) | Wajib diisi | Mis. *Pieces*, *Dus*, *Karton* |
| `tipe` | ENUM('jumlah','berat','volume','panjang') | | Untuk validasi konversi |

**Batasan:**
- Kode 3 huruf besar; tidak ada makna ganda (`KRT` dan `DUS` jelas berbeda).
- Satuan yang sudah dipakai di barang/konversi/harga **tidak boleh diubah
  namanya atau dihapus** (aturan aplikasi) — ganti dengan menambah satuan
  baru + konversi.
- `tipe` dipakai untuk validasi: konversi `PCS` (jumlah) ke `LTR` (volume)
  tidak sah tanpa faktor densitas — ditolak.

**Kondisi berhasil:**
- Semua barang memiliki `kode_satuan_base` yang valid.
- Harga per satuan konsisten: harga `KRT` ≈ harga `DUS` × faktor konversi
  (dicek dengan toleransi di aplikasi).

**Kondisi gagal:**
- Barang baru memakai satuan dasar `KTB` (salah ketik, tidak ada di master)
  → **ditolak** kunci asing; sistem menampilkan daftar satuan yang valid.
- Konversi `1 LTR = 12 PCS` → **gagal validasi tipe** (volume vs jumlah
  tidak bisa dikonversi).

**Kasus & contoh:**

| kode_satuan | nama_satuan | tipe |
|---|---|---|
| `PCS` | Pieces | jumlah |
| `DUS` | Dus | jumlah |
| `KRT` | Karton | jumlah |
| `KG` | Kilogram | berat |
| `KPK` | Keping | berat |
| `LTR` | Liter | volume |

> *Kasus:* gula kristal disimpan dalam `KG` tapi dijual per keping (500 g)
> dan dus 10 kg. Konversinya per barang, bukan rasio global (lihat 3.10).

---

### 3.10 `konversi_satuan`

**Alasan ada:** Barang berbeda punya rasio berbeda untuk satuan yang sama:
1 dus air mineral = 24 `PCS`, 1 dus mi instan = 40 `PCS`. Konversi harus
**per barang**, bukan satu rasio global. Tanpa tabel ini, pesanan dalam dus
tidak bisa dicek stoknya (stok dalam PCS), dan harga per satuan tidak bisa
divalidasi.

**Dipakai oleh:** validasi kuantitas pesanan penjualan/pengiriman, laporan
stok dalam satuan dagang, pengecekan harga.

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_barang` | CHAR(6) | Bagian kunci gabungan, kunci asing ke `barang` | Konversi spesifik per barang |
| `dari_satuan` | CHAR(3) | Bagian kunci gabungan, kunci asing ke `satuan` | Satuan asal |
| `ke_satuan` | CHAR(3) | Bagian kunci gabungan, kunci asing ke `satuan` | Satuan tujuan |
| `faktor` | DECIMAL(15,6) | Wajib diisi, > 0 | `1 dari_satuan = faktor × ke_satuan` |
| `arahan` | ENUM('ke_kecil','ke_besar') | | Petunjuk arah standar (untuk tampilan) |
| `is_default` | BOOLEAN | Bawaan FALSE | Konversi bawaan untuk barang ini |

**Batasan:**
- `faktor` > 0, presisi hingga 6 desimal (untuk konversi berat pecah,
  mis. 0,5).
- Satu pasangan (barang, asal, tujuan) hanya satu baris (kunci gabungan).
- Maksimal satu `is_default=TRUE` per (barang, satuan tujuan) — dua bawaan
  membuat sistem bingung; dicek oleh aplikasi.
- Satuan dasar barang tidak butuh baris konversi (dasar ke dasar = 1,
  tersirat).
- Konversi antar `tipe` satuan yang tidak kompatibel ditolak (lihat 3.9).

**Kondisi berhasil:**
- Pesanan 10 `KRT` `B00001` → sistem menghitung 10 × 5 (karton→dus) × 24
  (dus→PCS) = 1.200 `PCS` → cek stok dasar → harga per karton diambil dari
  `harga_jual`.
- Laporan stok dalam satuan dagang: 720 `PCS` gula → 30 dus (720/24).

**Kondisi gagal:**
- Pesanan dalam satuan `KRT` untuk barang yang konversi karton-nya belum
  dibuat → **ditolak sistem**, pesan: "satuan KRT belum dikonversi untuk
  B00005 — lengkapi master konversi".
- Menyimpan `faktor=0` → **ditolak** keterbatasan.
- Konversi dua arah `DUS→KRT = 5` dan `KRT→DUS = 0,1` → sistem memberi
  peringatan inkonsistensi (5 × 0,1 ≠ 1; harus 0,2).

**Kasus & contoh:**

| kode_barang | dari | ke | faktor |
|---|---|---|---|
| `B00001` (AquaFresh 600ml) | `DUS` | `PCS` | 24 |
| `B00001` | `KRT` | `DUS` | 5 |
| `B00002` (Gula Kristal) | `KPK` | `KG` | 0,5 |
| `B00002` | `DUS` | `KG` | 10 |

> *Kasus rantai konversi:* dari `KRT` ke `PCS` tidak ada baris langsung —
> sistem menyusun rantai `KRT→DUS→PCS` (5 × 24 = 120). Kalau rantainya
> terputus (tidak ada baris DUS), konversi gagal dan form pesanan
> menampilkan satuan yang tersedia.

---

### 3.11 `kategori_barang`

**Alasan ada:** Pengganti kolom `jenis` teks bebas di spesifikasi awal. Teks
bebas bikin laporan terpecah: "minuman", "Minuman", "mnmn" jadi tiga
kelompok. Kategori berbentuk **pohon** (induk → anak) sehingga laporan bisa
per jenjang: Minuman → Soft Drink → Isotonik. Tanpa tabel ini, pengelompokan
laporan tidak konsisten dan navigasi katalog ribuan kode barang mustahil.

**Dipakai oleh:** `barang.kode_kategori`.

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_kategori` | CHAR(5) | Kunci utama | Mis. `MINMN`, `MNSFT`, `MNISO` |
| `nama_kategori` | VARCHAR(50) | Wajib diisi | |
| `parent_kode` | CHAR(5) | Kunci asing ke `kategori_barang`, boleh kosong | Kategori induk (kosong = akar) |
| `level` | TINYINT UNSIGNED | Bawaan 0 | 0=akar, maksimal 3 |
| `urutan` | SMALLINT UNSIGNED | Bawaan 0 | Urutan tampil antar saudara |
| `status` | ENUM('aktif','nonaktif') | Bawaan 'aktif' | |

**Batasan:**
- Pohon **tidak boleh berdaur** (A induk B dan B induk A) — dicek aplikasi
  sebelum disimpan (CTE rekursif tanpa pengaman akan berputar tanpa ujung).
- Kedalaman maksimal **3 jenjang** (cukup untuk FMCG: kelas → sub-kelas →
  rincian).
- Kategori yang masih punya anak `aktif` tidak boleh `nonaktif` —
  pindahkan anaknya dulu (aturan aplikasi).
- Memindahkan kategori barang yang punya dokumen terbuka: boleh, tapi
  dokumen yang sudah ditutup memakai kategori saat itu (prinsip salinan —
  lihat bagian 6, asumsi 1).

**Kondisi berhasil:**
- Query pohon (CTE rekursif) keluar rapi: `MINMN → MNSFT → MNISO → [barang]`.
- Laporan penjualan jenjang 1: Minuman 40%, Pangan 35%, Lain-lain 25% —
  konsisten di semua laporan karena memakai kategori, bukan teks.

**Kondisi gagal:**
- Mengisi `parent_kode` `MNSFT` ke `MNISO` padahal induk `MNISO` adalah
  `MNSFT` → **ditolak** (akan terjadi daur).
- Barang baru dengan `kode_kategori='XXX'` tidak ada di master → **ditolak**
  kunci asing.
- `level` diisi 5 → **gagal validasi** (maksimal 3).

**Kasus & contoh:**

| kode | nama | induk | jenjang |
|---|---|---|---|
| `MINMN` | Minuman | kosong | 0 |
| `MNSFT` | Soft Drink | `MINMN` | 1 |
| `MNISO` | Isotonik | `MNSFT` | 2 |
| `PBR` | Pangan | kosong | 0 |
| `PBRMI` | Mi Instan | `PBR` | 1 |

> *Kasus rebranding:* pabrik memisahkan "Isotonik" dari "Soft Drink" menjadi
> jenjang 2 baru. Cukup tambah baris `MNISO` lalu pindahkan 6 barang — 120
> barang lain tidak tersentuh. Di era kolom `jenis` teks bebas, perubahan
> ini berarti koreksi 126 baris secara manual.

---

### 3.12 `harga_jual`

**Alasan ada:** Harga distributor **bukan satu angka per barang** — berubah
per satuan (PCS vs dus), per jenjang (ecer/grosir), per periode (promosi),
dan punya riwayat. Tanpa tabel harga yang terstruktur, setiap pesanan harus
ditetapkan harganya secara manual: lambat, tidak konsisten, dan tidak bisa
diaudit. Tabel ini adalah **sumber tunggal** harga dasar.

**Dipakai oleh:** perhitungan harga pesanan penjualan/faktur (§4.3, §4.5),
pengecekan diskon, laporan tren harga.
**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_barang` | CHAR(6) | Bagian kunci gabungan, kunci asing ke `barang` | |
| `kode_satuan` | CHAR(3) | Bagian kunci gabungan, kunci asing ke `satuan` | Satuan penjualan |
| `harga` | DECIMAL(15,2) | Wajib diisi, ≥ 0 | Harga per satuan |
| `berlaku_mulai` | DATE | Bagian kunci gabungan | |
| `berlaku_sampai` | DATE | | Kosong = masih berlaku |
| `tipe_harga` | ENUM('ecer','grosir','promo','khusus') | Bawaan 'ecer' | |
| `min_qty` | DECIMAL(12,3) | Bawaan 1 | Batas bawah jenjang (untuk grosir) |
| `status` | ENUM('aktif','nonaktif') | Bawaan 'aktif' | |

> **Kunci unik:** (`kode_barang`, `kode_satuan`, `berlaku_mulai`,
> `tipe_harga`).

**Batasan:**
- `harga` ≥ 0; diskon tidak disimpan sebagai harga negatif.
- Periode tidak boleh **tumpang-tindih** untuk kunci yang sama (dicek
  aplikasi: `berlaku_mulai` baris baru harus lebih besar dari
  `berlaku_sampai` baris sebelumnya).
- Harga satuan dagang harus masuk akal dibanding satuan dasar (dicek
  toleransi aplikasi, mis. harga karton ∈ [harga dus × 5 × 0,95 … 1,05])
  — peringatan, bukan penghambat.
- Harga di bawah `harga_beli_avg` (merugi) → **peringatan + wajib
  persetujuan manajer** (kebijakan bisa dimatikan per perusahaan).
- Harga tidak berlaku surut: pesanan tanggal 10/12 memakai harga yang
  berlaku tanggal 10/12, bukan harga terbaru (prinsip salinan).

**Kondisi berhasil:**
- Pesanan tanggal 10/12/2026, pelanggan grosir, kuantitas 15 dus `B00001`
  → sistem memilih harga grosir (min_qty 10 ✓) `43.500`; kalau tanggal
  20/12, promosi sudah habis → kembali ke `43.500` biasa.
- Riwayat harga: "kapan harga dus B00001 pernah 40.000?" → query per
  periode, jawabannya ada di sini.

**Kondisi gagal:**
- Menyimpan harga ecer mulai 1/12 padahal periode ecer 1/12–15/12 sudah ada
  → **gagal validasi tumpang-tindih**.
- Promosi 42.000 mulai 1/12 s.d. 1/12 (satu hari) tapi diinput
  `berlaku_sampai` lebih kecil dari `berlaku_mulai` → **ditolak**.
- Harga satuan `KRT` untuk barang yang belum punya konversi karton →
  **ditolak**, karena harga satuan yang tidak bisa dijual = data sampah.

**Kasus & contoh — `B00001` (dus):**

| periode | tipe | min_qty | harga |
|---|---|---|---|
| mulai 1/1/2026 | ecer | 1 | 45.000 |
| mulai 1/1/2026 | grosir | 10 | 43.500 |
| 1/12/2026 – 15/12/2026 | promo | 1 | 42.000 |

> *Kasus prioritas:* pesanan tanggal 12/12 (masa promosi) oleh pelanggan
> utama yang punya daftar harga khusus `41.000` (lihat 3.13) → harga
> akhir `41.000` (khusus > promosi > grosir > ecer).
### 3.13 `pricelist_pelanggan`

**Alasan ada:** Pelanggan utama (key account) dan modern trade **mempunyai
harga yang dinegosiasikan**, sering di bawah harga grosir. Tanpa tabel ini,
harga khusus dicatat manual di setiap pesanan penjualan (diskon dadakan):
tidak terpusat, tidak ada persetujuan, dan tidak bisa diaudit "siapa yang
memberi diskon ke mana". Tabel ini = harga negosiasi per pelanggan, lengkap
dengan **siapa yang mengesahkannya**.

**Dipakai oleh:** perhitungan harga pesanan penjualan/faktur — prioritas
tertinggi di atas `harga_jual` (§4.3, §4.5).

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_pelanggan` | CHAR(6) | Bagian kunci gabungan, kunci asing ke `pelanggan` | |
| `kode_barang` | CHAR(6) | Bagian kunci gabungan, kunci asing ke `barang` | |
| `kode_satuan` | CHAR(3) | Bagian kunci gabungan, kunci asing ke `satuan` | |
| `harga_khusus` | DECIMAL(15,2) | Wajib diisi, ≥ 0 | Harga khusus |
| `berlaku_mulai` | DATE | Bagian kunci gabungan | |
| `berlaku_sampai` | DATE | | |
| `kode_sales` | CHAR(5) | Kunci asing ke `karyawan`, wajib diisi | Pengaju/pengesah |
| `status` | ENUM('aktif','nonaktif') | Bawaan 'aktif' | |

> **Kunci unik:** (`kode_pelanggan`, `kode_barang`, `kode_satuan`,
> `berlaku_mulai`).

**Batasan:**
- `harga_khusus` ≥ 0; aturan "tidak boleh di atas harga ecer" bisa
  diaktifkan (bawaan: aktif — daftar harga pelanggan untuk diskon, bukan
  premium).
- Periode tidak tumpang-tindih per kunci yang sama (dicek aplikasi).
- `kode_sales` wajib — tidak ada harga khusus tanpa penanggung jawab
  (jejak audit).
- Harga khusus untuk pelanggan `nonaktif` ditolak.

**Kondisi berhasil:**
- Pesanan `C00002` (pelanggan utama) untuk `B00001` dus otomatis `41.000`,
  bukan `43.500` — tercatat pengesahnya `K0010`.
- Laporan "total diskon khusus per penjual per periode" bisa dibuat — dasar
  negosiasi dan evaluasi kinerja penjual pelanggan utama.

**Kondisi gagal:**
- Daftar harga untuk `C00007` yang berstatus `blocked` → **ditolak sistem**.
- Tanggal pesanan 15/12/2026, daftar harga berlaku mulai 1/1/2027 → tidak
  terpakai; sistem kembali ke `harga_jual` (promosi bila masih dalam masa
  berlaku) — bukan galat, tapi perilaku yang harus dipahami penjual.
- Menyimpan dua daftar harga dengan kunci dan periode sama → **gagal
  validasi tumpang-tindih**.

**Kasus & contoh:**
> *Kasus negosiasi:* PT Retail Nusantara (`C00002`) meminta harga dus
> `B00001` menjadi 41.000 dengan komitmen volume 200 dus/bulan. Bagian
> keuangan + manajer menyetujui → daftar harga disimpan berlaku mulai
> 1/1/2027, `approved_by` `K0003`. Setiap pesanan `C00002` otomatis 41.000
> selama periode; setelah 31/12/2027 kembali ke harga standar.

| kode_pelanggan | kode_barang | satuan | harga | periode | pengesah |
|---|---|---|---|---|---|
| `C00002` | `B00001` | `DUS` | 41000 | mulai 1/1/2027 | `K0003` |
| `C00002` | `B00002` | `DUS` | 58000 | mulai 1/1/2027 | `K0003` |

---

### 3.14 `mata_uang`

**Alasan ada:** Distributor ini **mengimpor** kemasan dan bahan (pembayaran
USD/SGD) — pembukuannya butuh satu **mata uang dasar** (IDR) dan cara
konversi. Tanpa tabel ini: transaksi valuta asing tidak tercatat mata
uangnya, dan revaluasi piutang/utang valuta asing tidak mungkin dilakukan.

**Dipakai oleh:** `ap_payment` (kolom `kode_mata_uang`/`kurs_terpakai`,
§4.11), `jurnal_umum` (§4.12), dan `kurs`.

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_mata_uang` | CHAR(3) | Kunci utama | ISO 4217: `IDR`, `USD`, `SGD`, `EUR`, `CNY` |
| `nama_mata_uang` | VARCHAR(30) | Wajib diisi | |
| `simbol` | VARCHAR(5) | `Rp`, `$`, `S$` | |
| `jumlah_desimal` | TINYINT UNSIGNED | Bawaan 2 | 0–4 (IDR=0, USD=2) |
| `is_base` | BOOLEAN | Bawaan FALSE | Hanya satu baris bernilai TRUE |
| `status` | ENUM('aktif','nonaktif') | Bawaan 'aktif' | Mata uang dinonaktifkan, tidak dihapus |

**Batasan:**
- **Persis satu** baris `is_base=TRUE` (keterbatasan/pemicu basis data — dua
  mata uang dasar = buku besar kacau, tidak ada patokan revaluasi).
- `jumlah_desimal` 0–4.
- Kode mengikuti ISO 4217 (3 huruf) — tidak memakai kode lokal
  sembarangan.
- Mata uang yang masih dipakai transaksi terbuka tidak boleh
  dinonaktifkan (periksa kunci asing/aplikasi).

**Kondisi berhasil:**
- PO valuta asing 10.000 USD tercatat dengan `kode_mata_uang='USD'`; saat
  dibayar, sistem menghitung selisih revaluasi terhadap IDR memakai `kurs`.
- Semua laporan laba rugi otomatis dalam IDR.

**Kondisi gagal:**
- Mencoba mengatur `is_base=TRUE` di `SGD` padahal `IDR` sudah dasar →
  **ditolak** keterbatasan.
- `jumlah_desimal=6` untuk USD → **gagal validasi** (rentang 0–4).

**Kasus & contoh:**

| kode | nama | simbol | desimal | dasar |
|---|---|---|---|---|
| `IDR` | Rupiah | Rp | 0 | TRUE |
| `USD` | US Dollar | $ | 2 | FALSE |
| `SGD` | Singapore Dollar | S$ | 2 | FALSE |

---

### 3.15 `kurs`

**Alasan ada:** Kurs berubah tiap hari. Untuk revaluasi utang/piutang valuta
asing dan laporan selisih kurs, sistem butuh **nilai resmi per tanggal**,
bukan "kurs tadi" yang tidak terlacak. Tabel ini adalah arsip kurs harian
per mata uang.

**Dipakai oleh:** revaluasi utang/piutang valuta asing (§4.11 —
`kurs_terpakai`), `jurnal_umum` (§4.12 — selisih kurs), dan `kurs`.

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_mata_uang` | CHAR(3) | Bagian kunci gabungan, kunci asing ke `mata_uang` | |
| `tgl_berlaku` | DATE | Bagian kunci gabungan | |
| `kurs_beli` | DECIMAL(15,6) | Wajib diisi, > 0 | Bank membeli valuta asing |
| `kurs_jual` | DECIMAL(15,6) | Wajib diisi, > 0 | Bank menjual valuta asing |
| `kurs_tengah` | DECIMAL(15,6) | Kolom hasil hitung: (kurs_beli + kurs_jual) / 2 (tersimpan) | Untuk revaluasi |
| `sumber` | VARCHAR(30) | Bawaan 'BI' | Mis. `BI`, `Mandiri` |

**Batasan:**
- Satu baris per (mata uang, tanggal) — kunci gabungan.
- `kurs_beli` ≤ `kurs_jual` (divalidasi aplikasi; terbalik = anomali,
  diperiksa dulu).
- Hari libur/akhir pekan: sistem memakai kurs hari kerja sebelumnya
  (aturan aplikasi) — bukan berarti barisnya harus ada untuk setiap tanggal.
- `sumber` wajib tercatat (transparansi: angka ini dari BI pada hari itu).

**Kondisi berhasil:**
- Utang USD 10.000 tanggal 1/12 vs revaluasi 31/12: sistem mengambil
  `kurs_tengah` kedua tanggal → selisih kurs tercatat di jurnal penyesuaian.
- Pembayaran utang valuta asing memakai `kurs_jual` tanggal pembayaran
  (kebijakan: membeli valuta asing di bank = harga jual bank).

**Kondisi gagal:**
- Menyimpan dua baris USD untuk tanggal sama → **ditolak** kunci utama.
- `kurs_beli=0` → **ditolak** keterbatasan.
- Ada utang terbuka tanggal 3/12 tapi baris kurs 3/12 belum ada → sistem
  memakai kurs 2/12 + **penanda** "kurs belum diinput" (tidak memblokir
  pembayaran).

**Kasus & contoh:**

| tanggal | USD beli | USD jual | tengah | sumber |
|---|---|---|---|---|
| 2026-12-09 | 16.100 | 16.200 | 16.150 | BI |
| 2026-12-10 | 16.250 | 16.350 | 16.300 | BI |

> *Kasus revaluasi:* utang USD 10.000 sejak 9/12. Saat revaluasi 10/12:
> 10.000 × (16.300 − 16.150) = **rugi selisih 1.500.000** — otomatis masuk
> jurnal penyesuaian, dasar datanya di tabel ini.

---

### 3.16 `kontak`

**Alasan ada:** Satu pelanggan/pemasok punya **beberapa orang** yang
dihubungi untuk hal berbeda: pemilik (keputusan), kepala gudang
(penerimaan barang), bagian keuangan (pembayaran/tagihan). Tanpa tabel ini,
dokumen dan pengingat hanya terkirim ke satu alamat di master entitas —
surat pengiriman sampai ke orang yang tidak berhak menandatangani, tagihan
masuk ke orang yang tidak memegang uang.

**Dipakai oleh:** dokumen pengiriman/penagihan (§4.4, §4.5), pengingat piutang,
tindak lanjut penjualan.

**Skema:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_kontak` | CHAR(8) | Kunci utama | `CNT00001` |
| `tipe_entitas` | ENUM('pelanggan','pemasok') | Wajib diisi | |
| `kode_entitas` | CHAR(6) | Wajib diisi | `kode_pelanggan` atau `kode_pemasok` (lebar 6 menampung keduanya) |
| `nama_kontak` | VARCHAR(50) | Wajib diisi | |
| `jabatan` | VARCHAR(50) | | |
| `no_telepon` | VARCHAR(20) | | |
| `email` | VARCHAR(100) | | |
| `is_pic_utama` | BOOLEAN | Bawaan FALSE | Penanggung jawab keputusan |
| `is_pic_kirim` | BOOLEAN | Bawaan FALSE | Penanggung jawab kirim/terima barang |
| `is_pic_tagih` | BOOLEAN | Bawaan FALSE | Penanggung jawab keuangan |
| `catatan` | VARCHAR(200) | | Mis. "hanya bisa dihubungi 09.00–12.00" |
| `status` | ENUM('aktif','nonaktif') | Bawaan 'aktif' | |

> **Kunci unik:** (`tipe_entitas`, `kode_entitas`, `kode_kontak`).

**Batasan:**
- `kode_entitas` harus sesuai `tipe_entitas`-nya (divalidasi aplikasi: kode
  pelanggan tidak boleh dipakai di tipe pemasok) — tanpa validasi ini,
  kesalahan jenis kode tidak akan tertangkap (kunci asing fisiknya memang
  tidak ada; lihat catatan bagian 5).
- Maksimal **satu** `is_pic_utama`, satu `is_pic_kirim`, satu `is_pic_tagih`
  per entitas (dicek aplikasi) — dua penanggung jawab tagihan = tagihan
  ganda.
- Kontak entitas `nonaktif` otomatis tidak dipakai sistem.

**Kondisi berhasil:**
- Pengingat tagihan `C00002` terkirim ke penanggung jawab tagih (bagian
  keuangannya), bukan ke penjual lapangan.
- Surat pengiriman dicetak dengan "Kp. (penerima): Pak Slamet — Gudang
  Indomart CBD" dari `is_pic_kirim`.

**Kondisi gagal:**
- Mengatur `is_pic_tagih=TRUE` pada kontak kedua di entitas yang sudah
  punya penanggung jawab tagih → **ditolak** ("ganti yang lama dulu" atau
  ubah yang lama menjadi FALSE).
- Menyimpan kontak dengan `tipe='pelanggan'` tetapi `kode_entitas='P0001'`
  → **gagal validasi** (kode P0001 milik domain pemasok).

**Kasus & contoh:**
> *Kasus:* `C00002` PT Retail Nusantara punya tiga kontak:
>
> | kode_kontak | nama | jabatan | pic_utama | pic_kirim | pic_tagih |
> |---|---|---|---|---|---|
> | `CNT00001` | Pak Hendra | Pemilik | TRUE | FALSE | FALSE |
> | `CNT00002` | Ibu Maya | Keuangan | FALSE | FALSE | TRUE |
> | `CNT00003` | Pak Slamet | Kepala Gudang | FALSE | TRUE | FALSE |
>
> Pak Slamet resign dari sana → `status='nonaktif'` (bukan dihapus —
> dokumen lama masih menyebutnya), tambahkan `CNT00004` dengan
> `is_pic_kirim=TRUE`.
---

## 4. Spesifikasi Tabel Transaksi (12 Dokumen, 23 Tabel)

> Dokumen transaksi adalah **peristiwa** (riwayat), master adalah **referensi**
> (kondisi terkini) — keduanya dipisahkan lewat prinsip salinan (§6, asumsi 1).
> Format tiap dokumen: **Alasan ada → Dipakai oleh → Skema → Batasan →
> Kondisi berhasil → Kondisi gagal → Kasus & contoh**.

### 4.0 Prinsip Umum Dokumen Transaksi

**Daftar dokumen (12 dokumen, 23 tabel):**

| No | Dokumen | Tabel | Domain | Alur status |
|----|---------|-------|--------|-------------|
| 1 | `purchase_order` | header + detail | Pembelianan | `draft → menunggu_approval → disetujui → sebagian/selesai` (`batal`) |
| 2 | `grn` | header + detail | Penerimaan | `draft → diverifikasi → ditutup` |
| 3 | `sales_order` | header + detail | Penjualan | `draft → menunggu_approval → disetujui → sebagian/selesai` (`batal`) |
| 4 | `delivery_order` | header + detail | Pengiriman | `draft → diambil → dikirim → selesai` (`batal`) |
| 5 | `sales_invoice` | header + detail | Penagihan | `draft → diterbitkan → sebagian_dibayar → lunas` (`hapus_budi`) |
| 6 | `stock_transfer` | header + detail | Logistik | `draft → berjalan → diterima` (`batal`) |
| 7 | `stock_opname` | header + detail | Pengendalian | `direncanakan → sedang_dihitung → dicatat → ditutup` |
| 8 | `retur_penjualan` | header + detail | Retur | `draft → menunggu_approval → disetujui → diproses` (`batal`) |
| 9 | `retur_pembelian` | header + detail | Retur | `draft → menunggu_approval → disetujui → diproses` (`batal`) |
| 10 | `ar_payment` | header + detail | Keuangan | `draft → diverifikasi` (`ditolak`) |
| 11 | `ap_payment` | header + detail | Keuangan | `draft → diverifikasi` (`ditolak`) |
| 12 | `jurnal_umum` | tabel tunggal | Akuntansi | tanpa status; keseimbangan dicek saat simpan |

**Nomor dokumen.** Tiap dokumen punya `kode_*` VARCHAR(20), unik global,
format `AWALAN-YYYY-NNNNN` (urutan per tipe per tahun; contoh
`PO-2026-00042`, `INV-2027-00101`). Dokumen batal **memertahankan**
nomornya (hapus lunak lewat `status`) — nomor tidak pernah dipakai ulang.

**Header + detail.** Tiap dokumen punya tabel header (sifat dokumen: tanggal,
pihak, status, total) dan tabel detail (baris). `jurnal_umum` satu tabel
saja — "detail"nya adalah barisnya sendiri via `urut_baris`.

**Pembuat & penyetuju (peran wajib, aturan aplikasi):**

| Dokumen | Pembuat (role) | Penyetuju |
|---------|----------------|-----------|
| `purchase_order` | `admin`/`finance` (pembelian/supply chain) | `finance` → `manajer` (di atas batas nilai yang diset) |
| `grn` | `gudang` | `gudang` (verifikator ≠ pembuat) |
| `sales_order` | `sales` | `spv`/`manajer` sesuai matriks diskon & batas kredit |
| `delivery_order` | `gudang` (picking) | `spv` bila gudang sumber ditumpang-tawarkan |
| `sales_invoice` | `finance` | `finance`; `hapus_budi` hanya `direktur` |
| `stock_transfer` | `gudang` | `spv` |
| `stock_opname` | `gudang` | `spv` (penghitung ≠ penyetuju) |
| `retur_penjualan` | `sales` | `spv` |
| `retur_pembelian` | `gudang` | `spv` + `finance` (nilai klaim) |
| `ar_payment` / `ap_payment` | `finance` | `finance` (verifikator ≠ pencatat) |
| `jurnal_umum` | `finance`/`admin` | `finance` |

**Matriks efek terhadap `stok`** (satu-satunya peristiwa yang boleh
mengubah kolom `stok` — prinsip "tidak ada edit stok manual", §3.8):

| Peristiwa | `qty_on_hand` | `qty_allocated` |
|-----------|:---:|:---:|
| `sales_order` disetujui | — | **+** (stok diikat) |
| `sales_order` dibatalkan | — | **−** (pelepasan sisa) |
| `delivery_order` dikirim | **−** (gudang sumber) | **−** |
| `grn` diverifikasi | **+** (gudang tujuan) | — |
| `stock_transfer` berangkat | **−** (asal) | — |
| `stock_transfer` diterima | **+** (tujuan) | — |
| `stock_opname` ditutup | disetel ke fisik | — |
| `retur_penjualan` diproses | **+** (G001 atau RJ1) | — |
| `retur_pembelian` diproses (kondisi baik) | **−** | — |

**Aturan melintas dokumen:**
- **Salinan (snapshot).** Detail dokumen menyimpan salinan harga, satuan,
  dan kode pihak pada saat disimpan; perubahan master tidak mengubah
  dokumen yang sudah ditutup. Harga penjualan di detail `sales_order`
  di-resolve dari rantai prioritas harga (§3.12, asumsi 6) per `tgl_so`.
- **Satuan.** Detail menyimpan `qty` dalam satuan dagang **dan**
  `qty_basis` (satuan dasar, hasil hitung yang tersimpan via
  `konversi_satuan`) — semua cek stok memakai `qty_basis`.
- **Konkurensi.** Semua mutasi stok berjalan dalam transaksi basis data
  dengan kunci baris: `UPDATE stok SET qty_on_hand = qty_on_hand ± ? ,
  qty_allocated = qty_allocated ± ? WHERE kode_barang = ? AND
  kode_gudang = ? AND qty_available >= ?` — dua dokumen tidak akan
  pernah mengunci stok yang sama (asumsi 14).
- **Total dokumen** (`total_po`, `total_so`, …) tersimpan, dihitung saat
  simpan, dan diperiksa sama dengan Σ detail (pemicu/pemeriksaan DDL).
- **Pembatalan** adalah perubahan status, bukan penghapusan; efek balik
  (pelepasan alokasi, pembalikan alokasi pembayaran) hanya pada status
  yang memang belum berdampak fisik.

---

### 4.1 `purchase_order` + `purchase_order_detail`

**Alasan ada:** Surat order pembelian adalah janji resmi ke pemasok.
Tanpanya, penerimaan di gudang tidak punya dokumen pembanding
("barangnya baru sampai, tapi kita ngorder nggak?" — M1), dan bagian
keuangan tidak tahu berapa dan kapan utang (AP) jatuh tempo (M4 sisi
utang). PO juga menjadi sumber `stok` yang diharapkan: titik pesan ulang
(§3.8) memicu PO, PO memicu `grn`.

**Dipakai oleh:** `grn` (§4.2), `retur_pembelian` (lewat `grn`, §4.9),
`ap_payment` (alokasi AP, §4.11).

**Skema — `purchase_order` (header):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_po` | VARCHAR(20) | Kunci utama | `PO-2026-00042` |
| `tgl_po` | DATE | Wajib diisi | Tanggal order |
| `kode_pemasok` | CHAR(5) | Kunci asing ke `pemasok`, wajib diisi | |
| `kode_gudang` | CHAR(4) | Kunci asing ke `gudang`, wajib diisi | Gudang tujuan penerimaan (tipe `pusat`/`cabang`) |
| `kode_pembeli` | CHAR(5) | Kunci asing ke `karyawan`, wajib diisi | Pembuat (role `admin`/`finance`) |
| `tgl_terima_janj` | DATE | | Tanggal terima yang dijanjikan pemasok |
| `total_po` | DECIMAL(15,2) | Tersimpan | Σ detail saat disetujui |
| `status` | ENUM('draft','menunggu_approval','disetujui','sebagian','selesai','batal') | Bawaan 'draft' | |
| `approved_by` | CHAR(5) | Kunci asing ke `karyawan`, boleh kosong | `finance`/`manajer`/`direktur` |
| `tgl_disetujui` | DATETIME | | |
| `catatan` | VARCHAR(200) | | |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

**Skema — `purchase_order_detail`:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_po` | VARCHAR(20) | Bagian kunci gabungan, kunci asing | |
| `urut_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `kode_barang` | CHAR(6) | Kunci asing ke `barang`, wajib diisi | |
| `kode_satuan` | CHAR(3) | Kunci asing ke `satuan` | Satuan pembelian |
| `qty_dipesan` | DECIMAL(12,3) | Wajib diisi, > 0 | Dalam satuan pembelian |
| `qty_basis` | DECIMAL(12,3) | Hasil hitung tersimpan | Dalam satuan dasar stok |
| `harga_satuan` | DECIMAL(15,2) | Wajib diisi, ≥ 0 | Salinan harga beli |
| `qty_terima` | DECIMAL(12,3) | Bawaan 0 | Tersimpan, bertambah dari `grn` |
| `qty_retur` | DECIMAL(12,3) | Bawaan 0 | Tersimpan, dari `retur_pembelian` |
| `total_detail` | DECIMAL(15,2) | Tersimpan | `qty_dipesan × harga_satuan` |

> **Kunci unik:** (`kode_po`, `urut_detail`).

**Batasan:**
- Pemasok harus `aktif` — PO baru menolak `nonaktif`/`blacklist` (aturan §3.3).
- Barang tidak boleh `discontinued` untuk PO baru (§3.5).
- Satuan pembelian harus punya konversi ke satuan dasar barang
  (`konversi_satuan`) — tanpa itu `qty_basis` tidak bisa dihitung.
- Persetujuan: role `finance`/`manajer`/`direktur`; PO di atas batas
  nilai yang diset (aturan aplikasi) wajib naik ke role yang lebih tinggi.
- Pembatalan hanya sah selama belum ada `grn` sama sekali; setelah ada
  penerimaan, koreksi lewat `retur_pembelian`, bukan pembatalan.
- `qty_terima` + `qty_retur` ≤ `qty_dipesan` (over-receipt ditolak, §4.2).

**Kondisi berhasil:**
- `PO-2026-00042` (100 karton `B00001` ke `G002`) disetujui `finance`
  → `grn` boleh merujuknya; tiap penerimaan menambah `qty_terima`;
  semua baris lengkap → status `selesai`.
- Penerimaan bertahap: 1 dari 2 `grn` masuk → status `sebagian`; sisa
  terbuka terlihat di laporan AP.

**Kondisi gagal:**
- PO ke `P0004` (`blacklist`) → **ditolak sistem**.
- Detail berisi `B00500` (`discontinued`) → **ditolak** (barang sudah
  dihentikan pabriknya; sisa stok dijual, tidak dibeli lagi).
- Persetujuan oleh `K0012` (role `sales`) → **gagal validasi** peran.
- Pembatalan `PO-2026-00018` setelah `GRN-2026-00018` sudah diverifikasi
  → **ditolak** (penerimaan sudah tercatat; koreksi lewat
  `retur_pembelian`).

**Kasus & contoh:**
> *Kasus penerimaan kurang:* `PO-2026-00018` order 100 karton `B00001`;
> `GRN-2026-00022` hanya 96 karton (4 short). GRN diverifikasi dengan
> selisih tercatat → PO status `sebagian`; 4 karton tetap terbuka sampai
> pemasok mengirim susulan atau PO ditutup. Bagian keuangan melihat
> selisih itu sebagai dasar klaim ke pemasok (skonding saat pembayaran).

---

### 4.2 `grn` + `grn_detail`

**Alasan ada:** Surat penerimaan barang = momen fisik stok **masuk**
gudang. GRN adalah satu-satunya peristiwa yang menambah
`stok.qty_on_hand` sekaligus memperbarui `barang.harga_beli_avg`
(rata-rata bergerak, §3.5). Tanpa GRN yang terstruktur, angka stok
sekadar perkiraan (M2), dan harga pokok tidak bisa dipercaya.

**Dipakai oleh:** `retur_pembelian` (mengembalikan sebagian penerimaan),
`ap_payment` (dasar perhitungan utang jatuh tempo).

**Skema — `grn` (header):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_grn` | VARCHAR(20) | Kunci utama | `GRN-2026-00022` |
| `tgl_grn` | DATE | Wajib diisi | Tanggal fisik penerimaan |
| `kode_po` | VARCHAR(20) | Kunci asing ke `purchase_order`, wajib diisi | Penerimaan per PO (satu PO bisa punya beberapa GRN — penerimaan parsial) |
| `kode_gudang` | CHAR(4) | Kunci asing ke `gudang`, wajib diisi | Gudang tujuan |
| `kode_penerima` | CHAR(5) | Kunci asing ke `karyawan`, wajib diisi | Pembuat (role `gudang`) |
| `status` | ENUM('draft','diverifikasi','ditutup') | Bawaan 'draft' | |
| `verified_by` | CHAR(5) | Kunci asing ke `karyawan` | Verifikator (role `gudang`, ≠ pembuat) |
| `tgl_verifikasi` | DATETIME | | |
| `catatan` | VARCHAR(200) | | |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

**Skema — `grn_detail`:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_grn` | VARCHAR(20) | Bagian kunci gabungan, kunci asing | |
| `urut_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `kode_po` | VARCHAR(20) | Bagian kunci gabungan FK | Rujukan ke baris PO |
| `urut_po_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan FK | Bersama `kode_po` menunjuk `purchase_order_detail` |
| `qty_diterima` | DECIMAL(12,3) | Wajib diisi, > 0 | Dalam satuan dasar |
| `qty_rusak` | DECIMAL(12,3) | Bawaan 0 | Rusak/kedaluwarsa — **tidak** masuk stok |
| `harga_satuan` | DECIMAL(15,2) | Salinan | Harga satuan saat terima |
| `keterangan` | VARCHAR(100) | | Mis. "3 karton bantat" |

**Efek terhadap master (saat `status → diverifikasi`, satu transaksi
basis data + kunci baris):**
- `stok.qty_on_hand` (gudang tujuan) += `qty_diterima − qty_rusak`
- `barang.harga_beli_avg` =
  `(avg_lama × stok_lama + harga_satuan × qty_diterima) /
  (stok_lama + qty_diterima)`
- `purchase_order_detail.qty_terima` += `qty_diterima`;
  `purchase_order.status` → `sebagian`/`selesai`

**Batasan:**
- `qty_diterima + qty_rusak` ≤ `qty_dipesan` baris PO (over-receipt
  **ditolak** — pemasok mengirim lebih dari order = kejadian lain yang
  harus didokumentasikan, bukan diselipkan).
- Penerimaan di gudang berstatus `maintenance`/`tutup` → ditolak (§3.7).
- Verifikator ≠ pembuat (pemisahan tugas, aturan aplikasi).
- Deviasi harga dari PO > 5% → **peringatan** aplikasi (perlu
  konfirmasi keuangan).
- Tanggal kedaluarsa per lot di luar lingkup (asumsi 17) — gudang
  mendeteksi manual dan menuliskannya di `keterangan`/`qty_rusak`.

**Kondisi berhasil:**
- `GRN-2026-00031`: terima 500 `PCS` `B00001` @ 27.000 (avg lama 28.500,
  stok lama 1.200) → avg baru = (28.500×1.200 + 27.000×500)/1.700 ≈
  **28.118**; stok `G001` 1.200 → 1.700.
- Penerimaan kurang (96/100 karton) → GRN tetap sah, selisih tercatat di
  PO (`sebagian`) — dasar klaim.

**Kondisi gagal:**
- GRN 510 `PCS` padahal baris PO `qty_dipesan` 500 → **ditolak**
  (over-receipt).
- GRN di `G002` yang sedang `maintenance` → **ditolak sistem**.
- Verifikasi oleh `K0021` sendiri (pembuat GRN) → **gagal validasi**
  (verifikator ≠ pembuat).

**Kasus & contoh:**
> *Kasus barang kedaluwarsa (`P0004`):* 10 karton mi instan datang sudah
> ED 2 minggu lagi. Gudang mencatat `qty_rusak = 10` (tidak masuk
> `on_hand`), `keterangan="ED pendek, tidak diterima masuk stok"`.
> Barang fisik dikirim kembali lewat `retur_pembelian` (§4.9) dan bagian
> keuangan mengklaim penggantian lewat skonding di `ap_payment` —
> tidak ada selisih stok misterius di opname (M9).

---

### 4.3 `sales_order` + `sales_order_detail`

**Alasan ada:** Pesanan penjualan = **janji jual**. SO adalah satu-satunya
momen di mana (a) batas kredit dicek, (b) stok diikat
(`qty_allocated`), dan (c) harga dikunci (salinan dari rantai prioritas
harga §3.12). Ia adalah akar rantai penjualan:
`sales_order → delivery_order → sales_invoice → ar_payment`.

**Dipakai oleh:** `delivery_order` (pengiriman, boleh dipecah),
`retur_penjualan` (lewat `delivery_order`), laporan omzet/komisi penjual.

**Skema — `sales_order` (header):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_so` | VARCHAR(20) | Kunci utama | `SO-2026-01204` |
| `tgl_so` | DATE | Wajib diisi | Dasar pilih harga & janji kirim |
| `kode_pelanggan` | CHAR(6) | Kunci asing ke `pelanggan`, wajib diisi | |
| `kode_sales` | CHAR(5) | Kunci asing ke `karyawan`, wajib diisi | Pembuat (role `sales`) |
| `tgl_kirim_janj` | DATE | | Janji kirim ke pelanggan |
| `total_so` | DECIMAL(15,2) | Tersimpan | Σ detail saat disetujui |
| `status` | ENUM('draft','menunggu_approval','disetujui','sebagian','selesai','batal') | Bawaan 'draft' | |
| `approved_by` | CHAR(5) | Kunci asing ke `karyawan`, boleh kosong | `spv`/`manajer` |
| `tgl_disetujui` | DATETIME | | |
| `catatan` | VARCHAR(200) | | |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

**Skema — `sales_order_detail`:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_so` | VARCHAR(20) | Bagian kunci gabungan, kunci asing | |
| `urut_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `kode_barang` | CHAR(6) | Kunci asing ke `barang`, wajib diisi | |
| `kode_satuan` | CHAR(3) | Kunci asing ke `satuan` | Satuan dagang (dus/karton/keping) |
| `qty_dipesan` | DECIMAL(12,3) | Wajib diisi, > 0 | Dalam satuan dagang |
| `qty_basis` | DECIMAL(12,3) | Hasil hitung tersimpan | Dalam satuan dasar |
| `harga_satuan` | DECIMAL(15,2) | Tersimpan | **Salinan** — di-resolve dari rantai prioritas harga per `tgl_so` (asumsi 6) |
| `diskon_pct` | DECIMAL(5,2) | Bawaan 0 | 0–100 |
| `harga_akhir` | DECIMAL(15,2) | Tersimpan | `harga_satuan × (1 − diskon/100)` |
| `qty_terkirim` | DECIMAL(12,3) | Bawaan 0 | Tersimpan, bertambah dari `delivery_order` |
| `qty_retur` | DECIMAL(12,3) | Bawaan 0 | Tersimpan, dari `retur_penjualan` |
| `total_detail` | DECIMAL(15,2) | Tersimpan | `qty_dipesan × harga_akhir` |

> **Kunci unik:** (`kode_so`, `urut_detail`).

**Batasan (persetujuan SO, aturan aplikasi dalam satu transaksi basis data):**
- Pelanggan harus `aktif` (`blocked`/`blacklist` ditolak, §3.6).
- **Cek kredit:** piutang terbuka + `total_so` ≤ `limit_kredit`,
  selain itu status `menunggu_approval` — hanya role `manajer`/
  `direktur` yang bisa mengesahkan (lewat batas).
- **Cek stok:** Σ `qty_basis` per barang ≤ ketersediaan perusahaan
  (`qty_available` pusat + cabang; konsinyasi dikecualikan, asumsi 15).
  Gudang sumber dipilih saat pembuatan `delivery_order` (§4.4).
- **Matriks diskon** (aturan aplikasi, wewenang per role §3.4):
  `sales` ≤ 3%, `spv` ≤ 10%, `manajer`/`direktur` bebas; diskon di atas
  wewenang pembuat → otomatis naik ke `kode_atasan`, tercatat di
  `approved_by`.
- Barang `discontinued` tidak boleh masuk SO baru (sisa stok yang
  sudah di-SO tetap bisa dikirim).
- Pelanggan `limit_kredit = 0` → pesanan harus bertanda "bayar di
  tempat"; pilihan tempo ditolak (§3.6).
- Pembatalan hanya selama `qty_terkirim = 0` dan `qty_retur = 0`;
  setelah itu sisa ditutup `selesai` dengan `catatan` (alokasi dilepas).

**Efek terhadap `stok`:** disetujui → `qty_allocated += qty_basis`;
dikirim (DO) → `qty_on_hand −` & `qty_allocated −`; dibatalkan →
`qty_allocated −= (qty_dipesan − qty_terkirim − qty_retur)`.

**Kondisi berhasil:**
- `SO-2026-0142` (`C00001`, 300 `PCS` `B00001`) disetujui → alokasi 300
  di gudang sumber; tersedia 1.000 → 700 (§3.8).
- `SO-2026-01204` (`C00002`): piutang 45 jt + order 8 jt = 53 jt > batas
  50 jt → status `menunggu_approval`; disetujui `K0003` (`manajer`) →
  `disetujui` dengan jejak `approved_by='K0003'` (kasus §3.6).

**Kondisi gagal:**
- 800 `PCS` padahal tersedia 700 → **ditolak sistem** ("stok tidak
  mencukupi, tersedia 700 PCS").
- SO ke `C00007` (`blocked`) → **ditolak sistem**.
- `K0012` (role `sales`) memberi diskon 8% → **di luar wewenang 3%** →
  naik ke `K0005` (`spv`, wewenang 10%) → disetujui, tercatat.
- Pembatalan SO yang sudah terpotong kirim 50 dus → **ditolak**;
  sisanya ditutup, bukan dibatalkan.

**Kasus & contoh:**
> *Kasus prioritas harga:* SO tanggal 12/12/2026 untuk `C00002`,
> 15 dus `B00001`. Harga di-resolve: pricelist pelanggan (41.000,
> berlaku ✓) > promo 1/12–15/12 (42.000) > grosir (43.500) →
> `harga_satuan = 41.000` tersimpan di detail. Dua minggu kemudian
> pricelist berakhir — SO (dan INV-nya) tetap 41.000: **salinan**,
> harga tidak berlaku surut (asumsi 1).

---

### 4.4 `delivery_order` + `delivery_order_detail`

**Alasan ada:** Surat order pengiriman = momen fisik barang **keluar**
gudang menuju pelanggan. DO adalah satu-satunya peristiwa yang
mengurangi `qty_on_hand` di sisi penjualan. Ia juga menjawab "barang
dikalungi dari gudang mana" (M10): satu SO boleh dipecah ke beberapa
DO dari gudang berbeda.

**Dipakai oleh:** `sales_invoice` (tagihan dari DO yang dikirim),
`retur_penjualan` (barang kembali merujuk DO).

**Skema — `delivery_order` (header):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_do` | VARCHAR(20) | Kunci utama | `DO-2026-00088` |
| `tgl_do` | DATE | Wajib diisi | |
| `kode_so` | VARCHAR(20) | Kunci asing ke `sales_order`, wajib diisi | |
| `kode_pelanggan` | CHAR(6) | Kunci asing ke `pelanggan` | Salinan SO (dicek sama, aplikasi) |
| `kode_gudang` | CHAR(4) | Kunci asing ke `gudang`, wajib diisi | Gudang sumber (bawaan: terdekat per `kode_kota` pelanggan; boleh ditumpangi `spv`/`gudang`) |
| `kode_kurir` | CHAR(5) | Kunci asing ke `karyawan`, boleh kosong | Pengemudi/pengantar |
| `status` | ENUM('draft','diambil','dikirim','selesai','batal') | Bawaan 'draft' | `diambil`=barang sudah di-picking; `dikirim`=keluar gerbang |
| `tgl_dikirim` | DATETIME | | Stempel fisik |
| `catatan` | VARCHAR(200) | | |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

**Skema — `delivery_order_detail`:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_do` | VARCHAR(20) | Bagian kunci gabungan, kunci asing | |
| `urut_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `kode_so` | VARCHAR(20) | Bagian kunci gabungan FK | Rujukan baris SO |
| `urut_so_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan FK | Bersama `kode_so` menunjuk `sales_order_detail` |
| `qty_kirim` | DECIMAL(12,3) | Wajib diisi, > 0 | Dalam satuan dagang, ≤ sisa baris SO |
| `qty_basis` | DECIMAL(12,3) | Hasil hitung tersimpan | Dalam satuan dasar |

**Efek terhadap `stok` (saat `status → dikirim`, satu transaksi basis
data + kunci baris):**
- `stok.qty_on_hand` (gudang sumber) −= `qty_basis`
- `stok.qty_allocated` (gudang sumber) −= `qty_basis`
- `sales_order_detail.qty_terkirim` += `qty_kirim`;
  `sales_order.status` → `sebagian`/`selesai`

**Batasan:**
- Gudang sumber harus `aktif` dan tipe `pusat`/`cabang` (§3.7 —
  `konsinyasi` punya alur perhitungan sendiri, asumsi 15; `transit`/
  `reject` tidak mengirim keluar).
- Σ `qty_kirim` per baris SO ≤ `qty_dipesan − qty_terkirim − qty_retur`
  (satu baris tidak boleh dikirim dua kali).
- Pembatalan hanya pada status `draft`/`diambil` (barang belum keluar
  gerbang); setelah `dikirim`, koreksi lewat `retur_penjualan`.
- Barang `discontinued` **boleh** dikirim (jeda stok, §3.5).

**Kondisi berhasil:**
- `SO-2026-0142` (15 dus) → `DO-2026-00088` kirim 10 dus dari `G001` +
  `DO-2026-00089` kirim 5 dus dari `G002` (stok `G001` tinggal 10 dus) —
  satu SO, dua DO, tercatat per gudang (M10).
- `DO-2026-00088` dikirim 300 `PCS` `B00001` dari `G001`: `on_hand`
  1.000 → 700, `allocated` 300 → 0 (§3.8).

**Kondisi gagal:**
- DO dari `G002` berstatus `maintenance` → **ditolak sistem**.
- DO 400 `PCS` pada baris SO yang sisa 350 → **ditolak**
  (melebihi sisa).
- Pembatalan `DO-2026-00088` setelah `status='dikirim'` → **ditolak**
  (barang sudah di jalan; pakai `retur_penjualan`).

---

### 4.5 `sales_invoice` + `sales_invoice_detail`

**Alasan ada:** Faktur penjualan = dasar hukum **piutang** (AR).
Faktur menerjemahkan barang yang sudah terkirim (DO) menjadi angka
yang harus dibayar, lengkap dengan temponya. Tanpa INV yang rapi: piutang
terpecah, aging tak terbaca, dan penagihan jadi tustup (M4, M7).

**Dipakai oleh:** `ar_payment` (penerimaan kas dialokasikan ke INV),
`retur_penjualan` (offset piutang), `jurnal_umum` (hapus budi/selisih).

**Skema — `sales_invoice` (header):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_inv` | VARCHAR(20) | Kunci utama | `INV-2026-00055` |
| `tgl_inv` | DATE | Wajib diisi | Tanggal tagih; jatuh tempo = `tgl_inv + top` pelanggan |
| `kode_pelanggan` | CHAR(6) | Kunci asing ke `pelanggan`, wajib diisi | Semua baris DO detail harus milik pelanggan ini |
| `kode_faktur_pajak` | VARCHAR(30) | Boleh kosong | Nomor faktur pajak bila terbit |
| `total_inv` | DECIMAL(15,2) | Tersimpan | Σ detail |
| `total_dibayar` | DECIMAL(15,2) | Bawaan 0 | Tersimpan, bertambah dari `ar_payment` |
| `total_retur` | DECIMAL(15,2) | Bawaan 0 | Tersimpan, dari `retur_penjualan` |
| `status` | ENUM('draft','diterbitkan','sebagian_dibayar','lunas','hapus_budi') | Bawaan 'draft' | |
| `issued_by` | CHAR(5) | Kunci asing ke `karyawan` | Pembuat (role `finance`) |
| `tgl_terbit` | DATETIME | | |
| `catatan` | VARCHAR(200) | | Wajib diisi bila `hapus_budi` (alasan) |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

> **Piutang sisa** = `total_inv − total_dibayar − total_retur`
> (dihitung aplikasi dari tiga nilai tersimpan; tidak ada kolom
> "piutang" yang diketik manual).

**Skema — `sales_invoice_detail`:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_inv` | VARCHAR(20) | Bagian kunci gabungan, kunci asing | |
| `urut_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `kode_do` | VARCHAR(20) | Bagian kunci gabungan FK | Rujukan baris DO |
| `urut_do_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan FK | Bersama `kode_do` menunjuk `delivery_order_detail` |
| `qty` | DECIMAL(12,3) | Salinan | = `qty_kirim` baris DO |
| `harga_akhir` | DECIMAL(15,2) | Salinan | Diambil dari `sales_order_detail` (melalui DO detail) |
| `total_detail` | DECIMAL(15,2) | Tersimpan | `qty × harga_akhir` |

**Batasan:**
- Satu baris DO **paling lama satu kali** difaktur (kunci unik
  (`kode_do`, `urut_do_detail`) di detail INV — tagihan ganda mustahil, M4).
- DO harus sudah `status ≥ 'dikirim'` (barang keluar gerbang dulu).
- Faktur boleh memuat beberapa DO dari pelanggan yang sama (tagihan
  bulanan pelanggan utama).
- `hapus_budi` hanya role `direktur`; wajib `catatan` + `kode_faktur_pajak`
  tidak relevan — jejaknya utuh (status, bukan hapus).
- Tidak ada efek stok (stok sudah pindah saat DO dikirim).

**Kondisi berhasil:**
- `DO-2026-00088` (15 dus @ 43.500 = 652.500) dikirim 12/12 →
  `INV-2026-00055` terbit 15/12, jatuh tempo 15/1 (top 30) → pembayaran
  10/1/2027 via `ar_payment` → status `lunas`, piutang 0.
- Aging: INV jatuh tempo + piutang sisa > 0 → otomatis masuk tugas
  penagihan penjual penanggung jawab (§3.6).

**Kondisi gagal:**
- Faktur untuk `DO-2026-00090` yang masih `diambil` → **ditolak**
  (belum dikirim).
- INV kedua merujuk baris DO `DO-00088/urut 1` (tagihan ganda) →
  **ditolak** kunci unik.
- `K0005` (`spv`) mengubah `INV-2026-00055` jadi `hapus_budi` →
  **gagal validasi** peran (hanya `direktur`).

**Kasus & contoh:**
> *Kasus bayar bertahap:* `C00002` terbit INV 50 juta (top 60). Bayar
> 20 juta minggu pertama → `sebagian_dibayar` (30 jt terbuka); lewat 60
> hari → tugas penagihan ke `K0012` (penjual penanggung jawab) +
> pengingat ke `kontak` `is_pic_tagih=TRUE` (§3.16); 3 siklus lewat
> tanpa bayar → pelanggan `blocked` (§3.6).

---

### 4.6 `stock_transfer` + `stock_transfer_detail`

**Alasan ada:** Pergerakan antar gudang adalah jantung bisnis multi-cabang
(M10): cabang kehabisan barang laris padahal pusat menumpuk. Transfer
adalah peristiwa **dua tahap** — berangkat (asal berkurang) dan tiba
(tujuan bertambah) — sehingga selama di jalan, barangnya terlihat
"terbang" di laporan, bukan hilang.

**Dipakai oleh:** laporan ketersediaan per cabang (stok `stok` +
transfer `berjalan`), perencanaan kapasitas.

**Skema — `stock_transfer` (header):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_transfer` | VARCHAR(20) | Kunci utama | `TRF-2026-00003` |
| `tgl_transfer` | DATE | Wajib diisi | Rencana |
| `kode_gudang_asal` | CHAR(4) | Kunci asing ke `gudang`, wajib diisi | Tipe `pusat`/`cabang` |
| `kode_gudang_tujuan` | CHAR(4) | Kunci asing ke `gudang`, wajib diisi | `pusat`/`cabang`/`reject` |
| `kode_penanggung` | CHAR(5) | Kunci asing ke `karyawan` | Pembuat (role `gudang`) |
| `status` | ENUM('draft','berjalan','diterima','batal') | Bawaan 'draft' | |
| `approved_by` | CHAR(5) | Kunci asing ke `karyawan` | Penyetuju (role `spv`) |
| `tgl_dikirim` | DATETIME | Stempel berangkat | |
| `tgl_diterima` | DATETIME | Stempel tiba | |
| `catatan` | VARCHAR(200) | | |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

**Skema — `stock_transfer_detail`:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_transfer` | VARCHAR(20) | Bagian kunci gabungan, kunci asing | |
| `urut_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `kode_barang` | CHAR(6) | Kunci asing ke `barang`, wajib diisi | |
| `kode_satuan` | CHAR(3) | Kunci asing ke `satuan` | |
| `qty` | DECIMAL(12,3) | Wajib diisi, > 0 | Dalam satuan dagang |
| `qty_basis` | DECIMAL(12,3) | Hasil hitung tersimpan | Dalam satuan dasar |

**Efek terhadap `stok` (setiap tahap satu transaksi basis data):**
- `draft → berjalan`: `stok(asal).qty_on_hand` −= `qty_basis`
- `berjalan → diterima`: `stok(tujuan).qty_on_hand` += `qty_basis`
- Selama `berjalan`: barang **tidak termasuk stok mana pun** —
  terlihat di laporan "dalam perjalanan" (Σ detail status `berjalan`).

**Batasan:**
- `asal ≠ tujuan` (aturan aplikasi — transfer ke diri sendiri tak bermakna).
- `qty` ≤ `qty_available` di asal saat berangkat (dicek kunci baris;
  stok `allocated` tidak ikut pindah — yang pindah stok bebas).
- Gudang `maintenance`/`tutup` tidak boleh jadi asal/tujuan (§3.7).
- Barang `discontinued` boleh ditransfer (jeda/relokasi sisa stok).
- Pembatalan hanya status `draft`.

**Kondisi berhasil:**
- `G002` habis `B00001` → `TRF-2026-00003`: 500 `PCS` `G001 → G002`.
  Saat berangkat: `G001` 1.200 → 700. Saat tiba: `G002` 0 → 500.
  Total perusahaan tetap 1.700 — laporan multi-gudang jujur (M10).

**Kondisi gagal:**
- Transfer ke `KSG1` (tipe `konsinyasi`) → **ditolak** (konsinyasi
  bukan lokasi stok perusahaan, asumsi 15).
- Transfer 600 `PCS` padahal tersedia di asal 550 → **ditolak** kunci
  baris.
- `kode_gudang_asal = kode_gudang_tujuan = G001` → **gagal validasi**.

---

### 4.7 `stock_opname` + `stock_opname_detail`

**Alasan ada:** Stock opname = pengendalian agar angka tercatat tetap
jujur. Opname adalah satu-satunya peristiwa yang **menyetel**
`qty_on_hand` ke fisik tanpa pergerakan barang (kehilangan, rusak tak
tercatat, kesalahan input). Tanpa opname formal, stok bergeser pelan
pelan dan selisihnya tak pernah bisa dijelaskan (M9).

**Dipakai oleh:** laporan selisih opname, `jurnal_umum` (selisih yang
diotorisasi → pos pemboncakan).

**Skema — `stock_opname` (header):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_opname` | VARCHAR(20) | Kunci utama | `OPN-2026-00007` |
| `tgl_opname` | DATE | Wajib diisi | |
| `kode_gudang` | CHAR(4) | Kunci asing ke `gudang`, wajib diisi | `pusat`/`cabang` (opname rak konsinyasi = alur perhitungan terpisah) |
| `kode_penghitung` | CHAR(5) | Kunci asing ke `karyawan` | Pembuat (role `gudang`) |
| `status` | ENUM('direncanakan','sedang_dihitung','dicatat','ditutup') | Bawaan 'direncanakan' | |
| `approved_by` | CHAR(5) | Kunci asing ke `karyawan` | Penyetuju (role `spv`, ≠ penghitung) |
| `tgl_ditutup` | DATETIME | | |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

**Skema — `stock_opname_detail`:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_opname` | VARCHAR(20) | Bagian kunci gabungan, kunci asing | |
| `urut_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `kode_barang` | CHAR(6) | Kunci asing ke `barang`, wajib diisi | |
| `qty_tercatat` | DECIMAL(12,3) | Salinan | `stok.qty_on_hand` saat dihitung |
| `qty_fisik` | DECIMAL(12,3) | Wajib diisi | Hitungan fisik |
| `selisih` | DECIMAL(12,3) | Hasil hitung tersimpan | `qty_fisik − qty_tercatat` |
| `alasan` | VARCHAR(100) | Wajib bila `selisih ≠ 0` | Mis. "rusak, sudah dibuang" |

**Efek terhadap `stok` (saat `status → ditutup`, satu transaksi
basis data):**
- `stok.qty_on_hand` = `qty_fisik`; `stok.tgl_last_opname` = `tgl_opname`
- `selisih ≠ 0` → baris `jurnal_umum` tipe `sistem` otomatis dibuat
  (sumber = `OPN-…`, §4.12)

**Batasan:**
- Satu opname per (gudang, barang) tidak boleh ganda selama status
  belum `ditutup` (aturan aplikasi).
- **Fisik tidak boleh di bawah alokasi:** bila ada baris dengan
  `qty_fisik < qty_allocated` → penutupan **ditolak** — pesanan
  terikat harus diselesaikan/dibatalkan dulu.
- Penghitung ≠ penyetuju (pemisahan tugas).
- Opname tidak mengubah `qty_allocated` (barang yang terikat pesanan
  tetap diikat).

**Kondisi berhasil:**
- Opname `G001`: `B00001` tercatat 700, fisik 694 → selisih −6,
  `alasan="rusak air, dibuang"` → `on_hand` 694, jurnal otomatis,
  `tgl_last_opname` 7/12/2026.
- Dasbor: gudang dengan |selisih| > 1% nilai stok bulan ini →
  tanda merah untuk kepala gudang.

**Kondisi gagal:**
- Opname `B00001` di `G001`: fisik 200, padahal `qty_allocated` 300 →
  penutupan **ditolak** ("fisik di bawah alokasi — selesaikan
  SO-2026-0151 dulu").
- Penutupan oleh `K0021` yang juga penghitung → **gagal validasi**.

---

### 4.8 `retur_penjualan` + `retur_penjualan_detail`

**Alasan ada:** Retur pelanggan = peristiwa dua arah: fisik (barang
masuk kembali) dan finansial (piutang berkurang lewat offset INV atau
refund). Tanpa dokumen retur resmi, gudang "kehilangan" stok tanpa
jurnal, dan keuangan tetap menagih barang yang sudah kembali (M4).

**Dipakai oleh:** `sales_invoice` (offset `total_retur`), `stok`
(masuk kembali), `jurnal_umum` (refund tunai = pembalikan piutang).

**Skema — `retur_penjualan` (header):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_retur` | VARCHAR(20) | Kunci utama | `RP-2026-00011` |
| `tgl_retur` | DATE | Wajib diisi | |
| `kode_do` | VARCHAR(20) | Kunci asing ke `delivery_order`, wajib diisi | Sumber barang kembali |
| `kode_pelanggan` | CHAR(6) | Kunci asing ke `pelanggan` | Salinan DO (dicek, aplikasi) |
| `kode_sales` | CHAR(5) | Kunci asing ke `karyawan` | Pengaju |
| `alasan` | VARCHAR(200) | Wajib diisi | Mis. "rusak saat pengiriman" |
| `status` | ENUM('draft','menunggu_approval','disetujui','diproses','batal') | Bawaan 'draft' | |
| `approved_by` | CHAR(5) | Kunci asing ke `karyawan` | Penyetuju (role `spv`) |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

**Skema — `retur_penjualan_detail`:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_retur` | VARCHAR(20) | Bagian kunci gabungan, kunci asing | |
| `urut_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `kode_do` | VARCHAR(20) | Bagian kunci gabungan FK | Rujukan baris DO |
| `urut_do_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan FK | Bersama `kode_do` menunjuk `delivery_order_detail` |
| `kode_barang` | CHAR(6) | Kunci asing ke `barang` | Salinan (dari baris DO) |
| `qty_retur` | DECIMAL(12,3) | Wajib diisi, > 0 | Dalam satuan dagang, ≤ sisa dikirim |
| `qty_basis` | DECIMAL(12,3) | Hasil hitung tersimpan | |
| `kondisi` | ENUM('baik','rusak') | | `baik` → kembali ke `G001`; `rusak` → `RJ1` (reject, §3.7) |
| `kode_gudang_target` | CHAR(4) | Kunci asing ke `gudang` | Bawaan `G001`; wajib `RJ1` bila `rusak` |
| `nilai_offset` | DECIMAL(15,2) | Tersimpan | `qty_retur × harga_akhir` (dari baris SO) — nilai piutang yang di-offset |

**Efek (saat `status → diproses`, satu transaksi basis data):**
- `stok(kode_gudang_target).qty_on_hand` += `qty_basis`
- `sales_order_detail.qty_retur` += `qty_retur` (informasional)
- Bila baris DO sudah difaktur: `sales_invoice.total_retur` +=
  `nilai_offset` → piutang INV berkurang; bila belum difaktur: tidak
  ada efek finansial.
- Refund tunai (bukan offset) → baris `jurnal_umum` manual (piutang →
  kas), offset tidak dilakukan.

**Batasan:**
- `qty_retur` ≤ sisa baris DO (`qty_kirim − qty_retur_sudah`) — retur
  tidak bisa melebihi yang memang dikirim.
- Retur wajib merujuk DO asli (tidak ada retur "tanpa asal").
- `kondisi='rusak'` → `kode_gudang_target` wajib tipe `reject`
  (aturan aplikasi).
- Persetujuan: role `spv` ke atas (barang keluar dari pelanggan —
  ada risiko barang tidak kembali).

**Kondisi berhasil:**
- `C00001` kembalikan 2 dus `B00001` (dari `DO-2026-00088`, sudah
  difaktur `INV-2026-00055` @ 43.500/dus): 48 `PCS` masuk `G001`
  (`kondisi=baik`); `INV-2026-00055.total_retur` += 87.000 → piutang
  turun, tetap ditagih sisanya.

**Kondisi gagal:**
- Retur 500 `PCS` pada baris yang hanya 300 terkirim → **ditolak**
  (melebihi sisa).
- `kondisi='rusak'` dengan `kode_gudang_target='G001'` → **gagal
  validasi** (barang rusak harus ke `RJ1`).
- Retur merujuk `DO` berstatus `batal` → **ditolak** (barang tidak
  pernah dikirim).

---

### 4.9 `retur_pembelian` + `retur_pembelian_detail`

**Alasan ada:** Retur ke pemasok (barang rusak/kedaluarsa/tidak sesuai)
= keluarnya barang fisik + berkurangnya AP (offset) atau refund.
Ini kanal resmi kasus `P0004` (§3.3): barang kedaluwarsa yang masuk
`qty_rusak` GRN harus keluar secara tercatat — bukan "dibuang di
belakang gudang".

**Dipakai oleh:** `ap_payment` (metode `skonding`), `jurnal_umum`
(pembuangan barang rusak = kerugian).

**Skema — `retur_pembelian` (header):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_retur` | VARCHAR(20) | Kunci utama | `RTB-2026-00006` |
| `tgl_retur` | DATE | Wajib diisi | |
| `kode_grn` | VARCHAR(20) | Kunci asing ke `grn`, wajib diisi | Sumber barang (penerimaan yang dikembalikan) |
| `kode_pemasok` | CHAR(5) | Kunci asing ke `pemasok` | Salinan GRN (dicek, aplikasi) |
| `alasan` | VARCHAR(200) | Wajib diisi | Mis. "ED pendek" |
| `status` | ENUM('draft','menunggu_approval','disetujui','diproses','batal') | Bawaan 'draft' | |
| `approved_by` | CHAR(5) | Kunci asing ke `karyawan` | Penyetuju (`spv` + `finance` untuk nilai klaim) |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

**Skema — `retur_pembelian_detail`:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_retur` | VARCHAR(20) | Bagian kunci gabungan, kunci asing | |
| `urut_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `kode_grn` | VARCHAR(20) | Bagian kunci gabungan FK | Rujukan baris GRN |
| `urut_grn_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan FK | Bersama `kode_grn` menunjuk `grn_detail` |
| `kode_barang` | CHAR(6) | Kunci asing ke `barang` | Salinan |
| `qty_retur` | DECIMAL(12,3) | Wajib diisi, > 0 | Dalam satuan dasar |
| `kondisi` | ENUM('baik','rusak') | | `baik` = dikembalikan ke pemasok; `rusak` = dibuang/diretur fisik tak mungkin |
| `nilai_offset` | DECIMAL(15,2) | Tersimpan | `qty_retur × harga_satuan` GRN |

**Efek (saat `status → diproses`):**
- `kondisi='baik'`: `stok.qty_on_hand` −= `qty_retur` (barang keluar
  lagi ke pemasok).
- `kondisi='rusak'`: tidak ada efek stok (barang rusak tidak pernah
  masuk `on_hand` karena tercatat `qty_rusak` di GRN) — tercatat
  `jurnal_umum` (kerugian persediaan) + klaim ke pemasok.
- AP: offset ke PO terkait (mengurangi basis pembayaran); bila PO
  sudah lunas → refund tunai via `ap_payment` (metode `skonding`)
  atau jurnal.

**Batasan:**
- `qty_retur` ≤ sisa baris GRN (`qty_diterima − qty_retur_sudah`).
- Pemasok `blacklist` tetap **boleh** diproses returnya — blacklist
  hanya melarang PO baru (§3.3).
- Retur wajib merujuk baris GRN asli.

**Kondisi berhasil:**
- 10 karton mi ED-pendek dari `GRN-2026-00022` (`P0004`) →
  `RTB-2026-00006` (`kondisi=rusak`, dibuang): `nilai_offset` =
  10 × 27.000 = 270.000 → jurnal kerugian + klaim tercatat; `P0004`
  makin dekat status `blacklist` (sudah §3.3).

**Kondisi gagal:**
- Retur 15 karton padahal baris GRN `qty_diterima` 10 → **ditolak**
  (melebihi sisa).
- `nilai_offset` ditulis manual 2× lipat jumlah detail → **gagal
  pemeriksaan** (kolom tersimpan).

---

### 4.10 `ar_payment` + `ar_payment_detail`

**Alasan ada:** Penerimaan pembayaran piutang = peristiwa utang
**musnah**. Detail alokasi memungkinkan satu setoran menutup beberapa
INV (bayar lump-sum) dan satu INV dibayar bertahap — tanpa alokasi,
keuangan tak tahu uang ini untuk tagihan mana (M4, M7).

**Dipakai oleh:** `sales_invoice` (`total_dibayar`, status
`sebagian_dibayar`/`lunas`), laporan DSO & piutang per umur (aging).

**Skema — `ar_payment` (header):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_pmb` | VARCHAR(20) | Kunci utama | `PMB-2026-00042` |
| `tgl_bayar` | DATE | Wajib diisi | |
| `kode_pelanggan` | CHAR(6) | Kunci asing ke `pelanggan`, wajib diisi | |
| `total_diterima` | DECIMAL(15,2) | Wajib diisi, > 0 | |
| `metode` | ENUM('tunai','transfer','cek','rekonsiliasi') | Wajib diisi | |
| `no_referensi` | VARCHAR(50) | | Nomor transfer/cek (rekonsiliasi bank) |
| `status` | ENUM('draft','diverifikasi','ditolak') | Bawaan 'draft' | `ditolak` = setoran batal/kembali — alokasi dibalik |
| `recorded_by` | CHAR(5) | Kunci asing ke `karyawan` | Pencatat (role `finance`) |
| `verified_by` | CHAR(5) | Kunci asing ke `karyawan` | Verifikator (role `finance`, ≠ pencatat) |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

**Skema — `ar_payment_detail`:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_pmb` | VARCHAR(20) | Bagian kunci gabungan, kunci asing | |
| `urut_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `kode_inv` | VARCHAR(20) | Kunci asing ke `sales_invoice`, wajib diisi | |
| `qty_alokasi` | DECIMAL(15,2) | Wajib diisi, > 0 | |

**Efek (saat `status → diverifikasi`, satu transaksi basis data):**
- `sales_invoice.total_dibayar` += Σ alokasi ke INV tersebut;
  status INV → `sebagian_dibayar`/`lunas`.

**Batasan:**
- Σ `qty_alokasi` = `total_diterima` (dicek saat simpan).
- `qty_alokasi` ≤ piutang sisa INV (tidak boleh alokasi melebihi tagihan
  terbuka).
- INV berstatus `hapus_budi` tidak boleh jadi target alokasi.
- Pelanggan `blacklist` **tetap boleh** melakukan pembayaran
  (pelunasan kewajiban lama) — blacklist hanya melarang transaksi baru.
- Penerimaan tanpa detail alokasi (uang tanpa alamat) → **ditolak**.
- `ditolak` membalik efek alokasi (INV kembali ke status sebelumnya).

**Kondisi berhasil:**
- `C00002` setoran 30 jt menutup `INV-2026-00055` (20 jt) +
  `INV-2026-00056` (10 jt) → dua INV diperbarui dalam satu dokumen;
  DSO pelanggan turun di laporan.

**Kondisi gagal:**
- PMB mengalokasikan 40 jt ke `INV-2026-00055` padahal piutang sisa
  25 jt → **ditolak** (alokasi melebihi sisa).
- PMB `total_diterima` 10 jt tanpa detail alokasi → **ditolak**.

---

### 4.11 `ap_payment` + `ap_payment_detail`

**Alasan ada:** Pembayaran utang ke pemasok = peristiwa utang kita
**musnah**, dan di sini mata uang & kurs (master `mata_uang`/`kurs`,
§3.14–3.15) bertemu transaksi: pemasok impor dibayar dalam USD/SGD,
buku dalam IDR. Alokasi ke PO membuat utang terbuka per PO selalu
terbaca.

**Dipakai oleh:** `purchase_order` (sisa utang per PO), `jurnal_umum`
(selisih kurs), laporan kinerja pemasok (ketepatan bayar).

**Skema — `ap_payment` (header):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_pmt` | VARCHAR(20) | Kunci utama | `PMT-2026-00031` |
| `tgl_bayar` | DATE | Wajib diisi | |
| `kode_pemasok` | CHAR(5) | Kunci asing ke `pemasok`, wajib diisi | |
| `total_dibayar` | DECIMAL(15,2) | Wajib diisi, > 0 | Dalam mata uang dasar (IDR) |
| `metode` | ENUM('tunai','transfer','skonding','kredit_top') | Wajib diisi | `skonding` = offset klaim/retur; `kredit_top` = dicicil sesuai tempo |
| `kode_mata_uang` | CHAR(3) | Kunci asing ke `mata_uang`, boleh kosong | Pemasok valuta asing |
| `kurs_terpakai` | DECIMAL(15,6) | Boleh kosong | Dari `kurs` pada tanggal bayar |
| `qty_asli` | DECIMAL(15,2) | Boleh kosong | Nominal mata uang asli (mis. USD 10.000) |
| `status` | ENUM('draft','diverifikasi','ditolak') | Bawaan 'draft' | |
| `paid_by` | CHAR(5) | Kunci asing ke `karyawan` | Pelunasan (role `finance`) |
| `verified_by` | CHAR(5) | Kunci asing ke `karyawan` | Verifikator (≠ pelunasan) |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

**Skema — `ap_payment_detail`:**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_pmt` | VARCHAR(20) | Bagian kunci gabungan, kunci asing | |
| `urut_detail` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `kode_po` | VARCHAR(20) | Kunci asing ke `purchase_order`, wajib diisi | |
| `qty_alokasi` | DECIMAL(15,2) | Wajib diisi, > 0 | Dalam IDR |

**Perhitungan utang terbuka per PO** (aplikasi): `total_po − Σ nilai
GRN (harga saat terima) − Σ alokasi PMT` — GRN, bukan PO, yang jadi
dasar nilai (harga bisa deviasi, §4.2).

**Batasan:**
- Σ `qty_alokasi` = `total_dibayar`; alokasi ≤ utang terbuka PO.
- PO lunas penuh (utang terbuka 0) → status PO `selesai`.
- Pembayaran PO valuta asing: `total_dibayar` = `qty_asli × kurs_jual`
  tanggal bayar (kebijakan beli valuta di bank, §3.15); selisih
  terhadap harga catat → baris `jurnal_umum` sistem otomatis.
- Pemasok `nonaktif`/`blacklist`: pelunasan PO terbuka **boleh**
  (kewajiban tetap ada); komitmen baru yang ditolak.
- Verifikator ≠ pelunasan.

**Kondisi berhasil:**
- `PMT-2026-00031` lunasi `PO-2026-00018` dalam tempo 30 hari → PO
  `selesai`; laporan pemasok: `P0001` tepat waktu 100%.
- `P0009` (USD): PO 10.000 USD catat @ 16.150 → bayar 10/12 @
  `kurs_jual` 16.300: `total_dibayar` = 163.000.000 IDR; selisih
  1.500.000 → jurnal sistem otomatis (§3.15).

**Kondisi gagal:**
- Alokasi 5 jt ke PO yang sudah lunas → **ditolak** (utang terbuka 0).
- PMT tanpa detail alokasi → **ditolak**.
- `qty_asli` terisi padahal `kode_mata_uang` kosong → **gagal validasi**
  (konsistensi kolom valuta).

---

### 4.12 `jurnal_umum`

**Alasan ada:** Satu tempat untuk seluruh pos pembukuan: pos manual
dan pos **sistem** (selisih opname, selisih kurs, hapus budi INV,
kerugian retur pembuangan). Selama pos-pos itu tersebar di Excel
keuangan, laba-rugi dan neraca tetap buatan manual (M7/M8).

**Dipakai oleh:** laporan laba-rugi & neraca (lanjutan), audit trail
akuntansi, rekonsiliasi dokumen transaksi.

**Skema (satu tabel, kunci gabungan `kode_jurnal` + `urut_baris`):**

| Kolom | Tipe | Kunci | Keterangan |
|-------|------|-------|------------|
| `kode_jurnal` | VARCHAR(20) | Bagian kunci gabungan | `JR-2026-00112` — satu jurnal = satu kelompok baris |
| `urut_baris` | SMALLINT UNSIGNED | Bagian kunci gabungan | 1..N |
| `tgl_jurnal` | DATE | Wajib diisi | |
| `deskripsi` | VARCHAR(200) | | |
| `tipe` | ENUM('manual','sistem') | | `sistem` = digenerate dari dokumen (opname/kurs/hapus budi/retur) |
| `akun_debit` | VARCHAR(20) | Boleh kosong | Kode akun (daftar akun = rujukan di luar spek ini) |
| `akun_kredit` | VARCHAR(20) | Boleh kosong | Salah satu (debit ATAU kredit) harus terisi per baris |
| `jumlah` | DECIMAL(15,2) | Wajib diisi, > 0 | Nilai baris |
| `sumber_dokumen` | VARCHAR(40) | Boleh kosong | Mis. `OPN-2026-00007`, `PMT-2026-00031` — rujukan polimorfik, divalidasi aplikasi |
| `recorded_by` | CHAR(5) | Kunci asing ke `karyawan` | Role `finance`/`admin`; untuk `tipe=sistem` = pembuat dokumen sumber |
| `tgl_dibuat` / `tgl_diubah` | DATETIME | Otomatis | Jejak audit |

**Batasan:**
- **Jurnal harus seimbang:** Σ `jumlah` baris debit = Σ baris kredit
  per `kode_jurnal` (dicek aplikasi saat jurnal disimpan/ditutup).
- Baris `tipe=sistem` **tidak boleh** diubah atau dihapus manual —
  koreksinya lewat jurnal pembalik baru (prinsip salinan, asumsi 1).
- Daftar akun (chart of accounts) **di luar spek ini** — rujukan
  keuangan terpisah; kode akun divalidasi aplikasi, bukan basis data.
- Jurnal dalam mata uang dasar (IDR) saja; jurnal multi-valuta luar
  lingkup (asumsi 12 — yang ada hanya konversi `ap_payment`).

**Kondisi berhasil:**
- `OPN-2026-00007` selisih −6 `PCS` `B00001` (nilai 6 × 28.118 ≈
  168.700) → baris `tipe=sistem`: D `penyusutan_persediaan` 168.700 /
  K `persediaan` 168.700, `sumber_dokumen='OPN-2026-00007'`, seimbang,
  tercatat otomatis.
- Audit "mengapa stok G001 turun 6 PCS?" → `sumber_dokumen` menunjuk
  opname → alasan opname → penghitung & penyetuju (M8).

**Kondisi gagal:**
- Jurnal manual debit 1.000.000, kredit 900.000 → **ditolak**
  (tidak seimbang).
- Mengedit baris `tipe=sistem` dari `OPN-…` → **ditolak**; buat jurnal
  pembalik (D persediaan 168.700 / K penyusutan 168.700, sumber =
  kode jurnal baru + referensi jurnal lama di `deskripsi`).

---

## 5. Hubungan Antar Tabel (Daftar Lengkap Kunci Asing)

Semua kunci asing memakai aturan **larang hapus bila masih dirujuk**
(`ON DELETE RESTRICT` — tabel yang dirujuk tidak boleh dihapus selama
masih ada yang menunjuknya, termasuk master yang sudah dirujuk dokumen
transaksi) dan **ikuti otomatis bila diperbarui** (`ON UPDATE CASCADE` —
kode tidak seharusnya berubah, tetapi kalau berubah, mengikuti otomatis).
Aturan yang sama berlaku untuk kunci asing antardokumen (dokumen →
detail, dokumen → dokumen induk).

| # | Tabel asal | Tabel tujuan (kolom kunci asing) | Kardinalitas | Catatan |
|---|-----------|-----------------------------------|--------------|---------|
| 1 | `departemen` | `karyawan` (`kode_departemen`) | 1 : N, wajib | |
| 2 | `karyawan` | `karyawan` (`kode_atasan`) | 1 : N, merujuk diri | Hierarki, boleh kosong |
| 3 | `kota` | `pemasok` (`kode_kota`) | 1 : N, wajib | |
| 4 | `kota` | `pelanggan` (`kode_kota`) | 1 : N, wajib | |
| 5 | `kota` | `gudang` (`kode_kota`) | 1 : N | |
| 6 | `kota` | `karyawan` (`kode_kota`) | 1 : N | Wilayah penjual |
| 7 | `pemasok` | `barang` (`kode_pemasok`) | 1 : N, wajib | Pemasok utama |
| 8 | `pelanggan` | `barang` (`kode_tujuan`) | 1 : N | Tujuan bawaan |
| 9 | `karyawan` | `pelanggan` (`kode_sales`) | 1 : N | |
| 10 | `karyawan` | `pelanggan` (`kode_spv`) | 1 : N | |
| 11 | `karyawan` | `gudang` (`penanggung_jawab`) | 1 : N | |
| 12 | `kategori_barang` | `kategori_barang` (`parent_kode`) | 1 : N, merujuk diri | Pohon kategori |
| 13 | `kategori_barang` | `barang` (`kode_kategori`) | 1 : N | |
| 14 | `satuan` | `barang` (`kode_satuan_base`) | 1 : N, wajib | |
| 15 | `satuan` | `konversi_satuan` (`dari_satuan`) | 1 : N | |
| 16 | `satuan` | `konversi_satuan` (`ke_satuan`) | 1 : N | |
| 17 | `barang` | `konversi_satuan` (`kode_barang`) | 1 : N | |
| 18 | `satuan` | `harga_jual` (`kode_satuan`) | 1 : N | |
| 19 | `barang` | `harga_jual` (`kode_barang`) | 1 : N | |
| 20 | `pelanggan` | `pricelist_pelanggan` (`kode_pelanggan`) | 1 : N | |
| 21 | `barang` | `pricelist_pelanggan` (`kode_barang`) | 1 : N | |
| 22 | `satuan` | `pricelist_pelanggan` (`kode_satuan`) | 1 : N | |
| 23 | `karyawan` | `pricelist_pelanggan` (`kode_sales`) | 1 : N, wajib | Pengesah |
| 24 | `barang` | `stok` (`kode_barang`) | 1 : N | |
| 25 | `gudang` | `stok` (`kode_gudang`) | 1 : N | |
| 26 | `pelanggan` | `kontak` (`tipe_entitas` + `kode_entitas`) | 1 : N | Rujukan logika (polimorfik), divalidasi aplikasi |
| 27 | `pemasok` | `kontak` (`tipe_entitas` + `kode_entitas`) | 1 : N | Rujukan logika (polimorfik), divalidasi aplikasi |
| 28 | `mata_uang` | `kurs` (`kode_mata_uang`) | 1 : N | |
| 29 | `pemasok` | `purchase_order` (`kode_pemasok`) | 1 : N, wajib | Dokumen transaksi |
| 30 | `gudang` | `purchase_order` (`kode_gudang`) | 1 : N, wajib | Gudang tujuan penerimaan |
| 31 | `karyawan` | `purchase_order` (`kode_pembeli`, `approved_by`) | 1 : N | Pembuat & penyetuju |
| 32 | `purchase_order` | `purchase_order_detail` (`kode_po` + `urut_detail`) | 1 : N, wajib | Detail dokumen |
| 33 | `purchase_order_detail` | `grn_detail` (`kode_po` + `urut_po_detail`) | 1 : N | Penerimaan merujuk baris PO |
| 34 | `purchase_order` | `grn` (`kode_po`) | 1 : N | Penerimaan parsial |
| 35 | `gudang` | `grn` (`kode_gudang`) | 1 : N, wajib | |
| 36 | `karyawan` | `grn` (`kode_penerima`, `verified_by`) | 1 : N | Verifikator ≠ pembuat (aplikasi) |
| 37 | `pelanggan` | `sales_order` (`kode_pelanggan`) | 1 : N, wajib | |
| 38 | `karyawan` | `sales_order` (`kode_sales`, `approved_by`) | 1 : N | |
| 39 | `sales_order` | `sales_order_detail` (`kode_so` + `urut_detail`) | 1 : N, wajib | Detail dokumen |
| 40 | `barang` | `sales_order_detail` (`kode_barang`) | 1 : N | |
| 41 | `satuan` | `sales_order_detail` (`kode_satuan`) | 1 : N | Satuan dagang |
| 42 | `sales_order` | `delivery_order` (`kode_so`) | 1 : N, wajib | 1 SO → banyak DO |
| 43 | `pelanggan` | `delivery_order` (`kode_pelanggan`) | 1 : N | Salinan SO, dicek aplikasi |
| 44 | `gudang` | `delivery_order` (`kode_gudang`) | 1 : N, wajib | Gudang sumber |
| 45 | `karyawan` | `delivery_order` (`kode_kurir`) | 1 : N, opsional | |
| 46 | `delivery_order` | `delivery_order_detail` (`kode_do` + `urut_detail`) | 1 : N, wajib | Detail dokumen |
| 47 | `sales_order_detail` | `delivery_order_detail` (`kode_so` + `urut_so_detail`) | 1 : N | Baris yang dikirim |
| 48 | `pelanggan` | `sales_invoice` (`kode_pelanggan`) | 1 : N, wajib | |
| 49 | `karyawan` | `sales_invoice` (`issued_by`) | 1 : N | Role `finance` |
| 50 | `sales_invoice` | `sales_invoice_detail` (`kode_inv` + `urut_detail`) | 1 : N, wajib | Detail dokumen |
| 51 | `delivery_order_detail` | `sales_invoice_detail` (`kode_do` + `urut_do_detail`) | 1 : N | Satu baris DO difaktur maks. 1× |
| 52 | `gudang` | `stock_transfer` (`kode_gudang_asal`, `kode_gudang_tujuan`) | 1 : N | Asal ≠ tujuan (aplikasi) |
| 53 | `karyawan` | `stock_transfer` (`kode_penanggung`, `approved_by`) | 1 : N | |
| 54 | `stock_transfer` | `stock_transfer_detail` (`kode_transfer` + `urut_detail`) | 1 : N, wajib | Detail dokumen |
| 55 | `barang` | `stock_transfer_detail` (`kode_barang`) | 1 : N | |
| 56 | `satuan` | `stock_transfer_detail` (`kode_satuan`) | 1 : N | |
| 57 | `gudang` | `stock_opname` (`kode_gudang`) | 1 : N, wajib | |
| 58 | `karyawan` | `stock_opname` (`kode_penghitung`, `approved_by`) | 1 : N | Penghitung ≠ penyetuju (aplikasi) |
| 59 | `stock_opname` | `stock_opname_detail` (`kode_opname` + `urut_detail`) | 1 : N, wajib | Detail dokumen |
| 60 | `barang` | `stock_opname_detail` (`kode_barang`) | 1 : N | |
| 61 | `delivery_order` | `retur_penjualan` (`kode_do`) | 1 : N, wajib | Sumber barang kembali |
| 62 | `pelanggan` | `retur_penjualan` (`kode_pelanggan`) | 1 : N | Salinan DO, dicek aplikasi |
| 63 | `karyawan` | `retur_penjualan` (`kode_sales`, `approved_by`) | 1 : N | |
| 64 | `delivery_order_detail` | `retur_penjualan_detail` (`kode_do` + `urut_do_detail`) | 1 : N | |
| 65 | `grn` | `retur_pembelian` (`kode_grn`) | 1 : N, wajib | Sumber barang |
| 66 | `pemasok` | `retur_pembelian` (`kode_pemasok`) | 1 : N | Salinan GRN, dicek aplikasi |
| 67 | `karyawan` | `retur_pembelian` (`approved_by`) | 1 : N | |
| 68 | `grn_detail` | `retur_pembelian_detail` (`kode_grn` + `urut_grn_detail`) | 1 : N | |
| 69 | `pelanggan` | `ar_payment` (`kode_pelanggan`) | 1 : N, wajib | |
| 70 | `karyawan` | `ar_payment` (`recorded_by`, `verified_by`) | 1 : N | Pencatat ≠ verifikator (aplikasi) |
| 71 | `sales_invoice` | `ar_payment_detail` (`kode_inv`) | 1 : N | Alokasi piutang |
| 72 | `pemasok` | `ap_payment` (`kode_pemasok`) | 1 : N, wajib | |
| 73 | `mata_uang` | `ap_payment` (`kode_mata_uang`) | 1 : N, opsional | Pemasok valuta asing |
| 74 | `karyawan` | `ap_payment` (`paid_by`, `verified_by`) | 1 : N | Pelunasan ≠ verifikator (aplikasi) |
| 75 | `purchase_order` | `ap_payment_detail` (`kode_po`) | 1 : N | Alokasi utang |
| 76 | `karyawan` | `jurnal_umum` (`recorded_by`) | 1 : N | Role `finance`/`admin` |
| 77 | `retur_penjualan` | `retur_penjualan_detail` (`kode_retur` + `urut_detail`) | 1 : N, wajib | Detail dokumen |
| 78 | `retur_pembelian` | `retur_pembelian_detail` (`kode_retur` + `urut_detail`) | 1 : N, wajib | Detail dokumen |
| 79 | `ar_payment` | `ar_payment_detail` (`kode_pmb` + `urut_detail`) | 1 : N, wajib | Detail dokumen |
| 80 | `ap_payment` | `ap_payment_detail` (`kode_pmt` + `urut_detail`) | 1 : N, wajib | Detail dokumen |

> **Catatan baris 26–27:** `kontak` merujuk dua entitas berbeda lewat satu
> pasangan kolom (`tipe_entitas` + `kode_entitas`), sehingga kunci asing
> fisiknya tidak bisa dibuat di MySQL — validasinya dilakukan di aplikasi
> (sudah didokumentasikan di 3.16).
>
> **Catatan baris 76+ (jurnal):** `jurnal_umum.sumber_dokumen` menunjuk
> kode dokumen yang bervariasi (`OPN-…`, `INV-…`, `PMT-…`) — rujukan
> **polimorfik** seperti baris 26–27, divalidasi aplikasi.

---

## 6. Asumsi Global & Prinsip Desain

Prinsip yang berlaku lintas tabel — bila sebuah aturan hanya berlaku untuk
satu tabel, ia sudah didokumentasikan di bagian **Batasan** tabel tersebut.

1. **Salinan (snapshot).** Data master = *kondisi terkini*; dokumen yang
   sudah ditutup menyimpan salinannya saat dibuat (nama pelanggan, kota,
   harga, batas, kategori). Perubahan master **tidak** mengubah dokumen
   lama secara surut.
2. **Master lebih dulu.** Master yang dirujuk harus sudah ada lebih dulu:
   kota sebelum pelanggan, kategori dan satuan sebelum barang, konversi
   sebelum pesanan dalam satuan dagang.
3. **Hapus lunak.** Master tidak pernah dihapus keras; gunakan `status`.
   Semua kunci asing memakai aturan larang hapus sebagai pengaman terakhir.
4. **Kode stabil.** Kode kunci utama tidak pernah dipakai ulang, termasuk
   entitas nonaktif/terhapus secara logika.
5. **Integritas dua lapis.** Level basis data (kunci utama/kunci asing/unik/
   nilai tetap/wajib diisi/kolom hasil hitung/periksa) = batas minimum yang
   tidak boleh dilanggar. Level aplikasi (batas kredit, persetujuan,
   lingkaran atasan, tumpang-tindih periode, daftar hitam, dst.)
   didokumentasikan per tabel di bagian Batasan — basis data tidak
   menegakkannya.
6. **Rantai prioritas harga.** Daftar harga khusus pelanggan > promosi >
   grosir > ecer (dalam periode berlaku yang sama).
7. **Model stok.** `qty_available = qty_on_hand − qty_allocated`;
   perubahannya hanya lewat transaksi resmi.
8. **Satu barang = satu pemasok utama** (multi-pemasok di luar lingkup).
   **Satu karyawan = satu departemen dan satu peran** (multi-peran di luar
   lingkup).
9. **Daftar kota tidak lengkap** — hanya kota aktif di area distribusi;
   data awal BPS penuh boleh dimuat bila perlu.
10. **Jejak audit minimal.** `tgl_dibuat`/`tgl_diubah` di tabel-tabel
    kunci; log lengkap "siapa mengubah apa" nanti lewat tabel audit
    terpisah.
11. **Penamaan.** Kolom huruf kecil dengan garis bawah berbahasa
    Indonesia; kode punya awalan per domain: `C` pelanggan, `P` pemasok,
    `K` karyawan, `B` barang, `G`/`KSG` gudang, `CNT` kontak.
12. **Mata uang transaksi.** `limit_kredit`, `top`, dan `harga` memakai mata
    uang dasar (IDR); pembayaran utang ke pemasok valuta asing mencatat
    `kode_mata_uang` + `kurs_terpakai` di `ap_payment` (§4.11) dan selisih
    kursnya ke `jurnal_umum` (§4.12). Jurnal multi-valuta sendiri tetap di
    luar lingkup.
13. **Waktu & zona.** Semua `DATE`/`DATETIME` memakai zona waktu server
    (Asia/Jakarta); kolom audit diisi jam server, tidak boleh diisi manual.
14. **Konkurensi.** Pemesanan stok (`qty_allocated`) berjalan per baris
    `stok` di dalam transaksi basis data (kunci baris), agar dua pesanan
    tidak mengunci stok yang sama dua kali.
15. **Stok konsinyasi.** `stok` juga mencatat posisi rak konsinyasi (barang
    milik mitra di rak kami) pada gudang tipe `konsinyasi`; nilainya bukan
    inventori perusahaan untuk harga pokok.
16. **Indeks sekunder.** Ditentukan di DDL; kunci gabungan yang ada
    (`stok`, `harga_jual`, `pricelist_pelanggan`, `kurs`) sudah mencakup
    query utama.
17. **Kadaluarsa & lot di luar lingkup.** Tanggal kedaluarsa (ED) per lot
    dan tracking batch tidak termasuk tabel transaksi; `grn_detail` mencatat
    dampak fisiknya lewat `qty_rusak` + `keterangan` (§4.2) sampai fitur
    lot resmi ada.

**Catatan terbuka (untuk dokumen berikutnya):**
- Tabel transaksi (12 dokumen, 23 tabel) sudah dispesifikasikan di §4;
  DDL-nya menyusul di `ddl_transaksi.sql`.
- Fitur yang sengaja tidak didukung pada lingkup ini: multi-pemasok per
  barang, banyak peran per karyawan, tabel komisi penjualan (data
  pemasuknya sudah tersedia di §4.3/§4.4), log audit penuh, tracking
  lot/kadaluarsa (asumsi 17), daftar akun (chart of accounts) untuk
  `jurnal_umum` (§4.12).

---

## 7. Ringkasan & Langkah Berikutnya

| Aspek | Isi |
|-------|-----|
| Tabel master | **16** (5 inti + 11 lanjutan), §2–§3 |
| Dokumen transaksi | **12 dokumen, 23 tabel** (§4.0–§4.12), header + detail per dokumen |
| Hubungan kunci asing | **80 baris daftar**: 28 master + 52 transaksi (§5); termasuk rujukan polimorfik (`kontak`, `jurnal_umum.sumber_dokumen`) yang divalidasi aplikasi |
| Spesifikasi per tabel | Alasan ada, dipakai oleh, skema, batasan, kondisi berhasil, kondisi gagal, kasus & contoh |
| Prinsip global | 17 asumsi desain (§6) |

**Langkah berikutnya (di luar file ini):**
1. `ddl_master.sql` — pernyataan `CREATE TABLE` master + keterbatasan +
   pemicu (kolom hasil hitung, pemeriksaan `on_hand` ≥ 0, satu mata uang
   dasar).
2. `dml_seed.sql` — data awal: kota (BPS), satuan, kategori, mata uang,
   departemen, karyawan inti, gudang.
3. `dcl_contoh.sql` — peran basis data: `sales`, `spv`, `gudang`,
   `finance`, `admin`, `manajer`, `direktur` dengan hak akses per peran.
4. `ddl_transaksi.sql` — pernyataan `CREATE TABLE` untuk 23 tabel §4
   (kunci gabungan, kunci asing antardokumen, kolom tersimpan) — menyusul
   spesifikasi ini.
