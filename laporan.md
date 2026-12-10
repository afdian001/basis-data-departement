# Laporan Justifikasi Pembangunan Basis Data Master & Transaksi
## PT Maju Distribusi Sejahtera — Studi Kasus Bisnis Distribusi FMCG

> **Dokumen ini menjawab:** *mengapa* perusahaan ini membutuhkan proyek basis data,
> dan *mengapa* skema di `spect.md` dirancang sedemikian rupa.
> **Pendamping:** `spect.md` (menjawab *apa* — daftar tabel, skema, batasan, kasus;
> sekarang mencakup 16 tabel master **dan** 12 dokumen transaksi).
> **ERD:** `erd.md` (diagram relasi, master + transaksi).
>
> Disusun: 10 Desember 2026 · Diperbarui: spek transaksi (§4 `spect.md`) masuk lingkup
> · Justifikasi & analisis kebutuhan, bukan DDL/DML

---

## 1. Ringkasan Eksekutif

PT Maju Distribusi Sejahtera adalah perusahaan distribusi makanan & minuman (FMCG)
yang melayani sekitar **500 pelanggan** (warung, minimarket, pelanggan utama) dari
**3 gudang** (1 pusat + 2 cabang), dengan sekitar **2.000 kode barang** yang dibeli
dari **±30 pemasok** dan dikerjakan oleh **±40 karyawan**.

Selama ini seluruh kegiatan pencatatan dilakukan **secara manual** — buku tulis di
gudang, spreadsheet terpisah di tiap bagian, dan daftar harga cetakan. Kondisi itu
menimbulkan masalah yang terukur: data yang sama tercatat ganda dan tidak sinkron,
barang terjual melebihi stok, piutang terpecah, diskon diberikan tanpa persetujuan,
komisi penjual diperebutkan, dan laporan bulanan memakan waktu berhari-hari.

Proyek yang diajukan: **basis data relasional dengan 16 tabel master dan
12 dokumen transaksi (23 tabel)** (dokumentasikan di `spect.md`) sebagai
satu sumber kebenaran. Tiap masalah di dokumen ini
dipetakan ke tabel yang menyelesaikannya (lihat Bab 6), sehingga keputusan desain
skema dapat ditelusuri langsung dari kebutuhan bisnis — bukan dari kebiasaan.

**Hasil yang diharapkan:** stok nyata per gudang, harga konsisten dan bersejarah,
pengendalian kredit yang otomatis, laporan dalam hitungan menit (bukan hari),
dan seluruh dokumen dapat dilacak siapa, kapan, dan oleh siapa.

---

## 2. Latar Belakang Perusahaan

### 2.1 Profil

| Aspek | Kondisi |
|-------|---------|
| Usaha | Distributor FMCG (makanan & minuman), area Jabodetabek + Bandung + Surabaya |
| Alur bisnis | Beli dari pemasok → simpan di gudang → jual ke pelanggan → kirim → tagih |
| Gudang | 3 lokasi: 1 pusat (Cikarang), 2 cabang (Bandung, Surabaya); 1 area rak mitra (konsinyasi) |
| Pelanggan | ±500: mayoritas ecer (warung/kelontong), sebagian grosir, sedikit pelanggan utama |
| Barang | ±2.000 kode, disimpan dalam satuan dasar (PCS/KG) namun dijual dalam dus/karton |
| Tim | ±40 orang: 18 penjual lapangan, 6 SPV, 8 gudang, 4 logistik, 4 bagian keuangan/admin |
| Pemasok | ±30 (termasuk 2 mitra impor kemasan yang transaksi dalam USD/SGD) |
| Sistem saat ini | Buku tulis + Microsoft Excel terpisah per orang + daftar harga cetak |

### 2.2 Cara Kerja Saat Ini (dan mengapa rapuh)

1. **Penjual** menerima pesanan di lapangan, mencatat di buku saku dan Excel
   pribadi, lalu melaporkan ke bagian gudang lewat WhatsApp.
2. **Gudang** mencatat stok di buku besar fisik; stok di Excel gudang
   diperbarui seminggu sekali.
3. **Bagian keuangan** membuat faktur dari salinan buku penjual; piutang
   dikelola di Excel terpisah.
4. **Harga** dicetak di daftar harga 1–2 bulan sekali; promosi dicatat di
   kertas tempel.

Tidak ada satu pun data yang memiliki "alamat tetap" — data yang sama
dicatat di 3–4 tempat berbeda oleh orang berbeda, dengan format berbeda.
Inilah akar dari seluruh masalah di Bab 3.

---

## 3. Masalah Sistem Manual (Temuan)

Temuan disusun berdasarkan wawancara bagian gudang, penjual, dan keuangan,
serta pemeriksaan sampel buku/Excel selama dua minggu.

| No | Masalah | Detail | Contoh Terjadi | Dampak |
|----|---------|--------|----------------|--------|
| M1 | **Data tidak sinkron** | Stok sama dicatat di buku gudang, Excel gudang, dan Excel penjual | Pesanan 5 dus air mineral diterima 3 toko berbeda hari yang sama; stok nyata hanya 2 dus → 2 toko tidak kebagian | Keluhan pelanggan, hilangnya kepercayaan, penjualan terbuang |
| M2 | **Stok tidak nyata** | Tidak ada angka ketersediaan per barang per gudang; hitung fisik baru dilakukan per bulan | Pengiriman dijanjikan untuk barang yang stoknya sudah diikat toko lain | Rata-rata 8 kejadian penjualan melebihi stok/bulan |
| M3 | **Data pelanggan terpecah** | "Toko Barokah" (Excel penjual A) dan "Toko Barokah Cg. Slamet" (Excel penjual B) adalah toko yang sama | Piutang terbagi dua baris, tagihan dikirim dua kali, pelanggan protes | Piutang tak terbaca, total piutang perusahaan tidak bisa dijumlahkan |
| M4 | **Kredit tanpa kendali** | Batas kredit & tempo di kepala orang, bukan di sistem | Toko yang sudah menunggak 3 bulan tetap diberi tempo baru | Piutang macet, arus kas tertahan |
| M5 | **Harga tidak konsisten** | Harga per satuan dan per jenjang dihitung manual di tiap pesanan; diskon "nanti" | Dua toko membeli dus yang sama dengan harga berbeda pada hari yang sama; harga lama dipakai setelah promo selesai | Laba tergerus, pelanggan merasa tidak adil, tidak ada riwayat harga |
| M6 | **Komisi perebutan** | Omzet per penjual dihitung manual dari buku, sering salah | Dua penjual mengklaim toko yang sama, komisi bulan lalu diperebutkan di rapat | Konflik internal, penjual resign |
| M7 | **Laporan lambat & tidak ada** | Laporan bulanan dikumpulkan dari 7 Excel berbeda, dicocokkan manual | Laporan laba-rugi keluar 3 hari setelah tutup bulan; tidak ada laporan per kota, per kategori, per penjual | Keputusan bisnis pakai firasat, tidak bisa melihat tren |
| M8 | **Tidak ada jejak** | Tidak tercatat siapa mengubah apa, kapan | Ditemukan harga yang "bergeser" di Excel; tidak bisa dilacak siapa dan kenapa | Kecurigaan antar bagian, tidak bisa diaudit |
| M9 | **Satuan tidak terkendali** | Stok dalam PCS, jual dalam dus, harga dalam karton — konversi dihitung di kepala | Kesalahan konversi 1 karton = 5 dus (bukan 4) membuat selisih stok yang tak jelas | Stock opname selalu "kurang", selisih tidak bisa dijelaskan |
| M10 | **Buta multi-gudang** | Tidak tahu gudang mana yang memegang barang apa; transfer lewat telepon | Cabang Bandung kehabisan barang paling laris padahal pusat masih menumpuk | Peluang terbuang, transfer tergeser (rusak) |

---

## 4. Dampak Masalah (Estimasi)

Perhitungan kasar berdasarkan data dua bulan terakhir (sebagai dasar, bukan
audit):

| Komponen | Estimasi |
|----------|----------|
| Penjualan yang hilang (penjualan melebihi stok + kehabisan di cabang) | ±2–3% omzet/bulan |
| Piutang macet tak tertagih (tanpa pengendalian M4) | ±1,5–2% omzet/bulan |
| Selisih stock opname tak dijelaskan (M9) | ±2% nilai stok |
| Biaya tenaga kerja pemrosesan manual (pencatatan, rekonsiliasi, laporan) | ±12 hari-orang/bulan |
| Kerugian administratif lain (tagihan ganda, sengketa komisi, retur berantakan) | Tidak terukur, terjadi tiap minggu |

Di luar angka, dampak strategis: perusahaan **tidak bisa tumbuh lebih jauh
dengan cara mencatat seperti ini** — setiap penambahan gudang, kota, atau
volume transaksi memperparah semua masalah di atas secara eksponensial.

---

## 5. Mengapa Basis Data (dan bukan Perbaikan Spreadsheet)

Pertanyaan jujur yang diajukan bagian keuangan: *"Terus Excel-nya dibereskan
aja, ya?"* Jawabannya, tidak cukup. Alasannya:

1. **Satu sumber kebenaran.** Basis data menaruh setiap rujukan (barang,
   pelanggan, harga, stok) di **tepat satu tempat**. Masalah M1/M3 lenyap
   karena tidak ada lagi salinan data yang hidup sendiri.
2. **Konsistensi antar-data ditegakkan mesin, bukan disiplin manusia.**
   Kunci asing memastikan pesanan tidak bisa merujuk toko yang tidak ada;
   keterbatasan memastikan stok tidak negatif. Di Excel, sel bisa
   diisi apa saja.
3. **Riwayat vs kondisi terkini.** Basis data memisahkan *master*
   (kondisi terkini) dari *transaksi* (riwayat peristiwa), dengan prinsip
   salinan (snapshot): dokumen lama tidak berubah-ubah mengikuti master
   (menjawab M8).
4. **Multi-pakai, satu data.** Stok yang sama dibaca form penjualan,
   gudang, dan laporan keuangan tanpa perlu "dicocokkan" (menjawab M2/M7).
5. **Relasional, bukan file.** Tabel-tabel terhubung lewat kunci;
   laporan "penjualan per kota per kategori per penjual" adalah
   penyambungan beberapa tabel, bukan pengisian ulang manual.
6. **Skalabilitas.** 500 pelanggan → 5.000 pelanggan tidak mengubah cara
   kerja sistem; buku tulis dan Excel berubah total.

Pilihan mesin MySQL (InnoDB) karena: transaksi terjamin (atomik),
keterbatasan kunci ditegakkan, dan biaya operasional rendah.

---

## 6. Mengapa Skema Diatur Seperti di `spect.md`

Prinsip: **tidak ada satu pun tabel yang hadir tanpa masalah bisnis yang
diwakilinya.** Peta masalah (Bab 3) → tabel yang menyelesaikannya:

| Masalah | Diselesaikan oleh tabel | Mekanisme |
|---------|------------------------|-----------|
| M1 Data tidak sinkron | Seluruh 16 tabel master + dokumen transaksi (`spect.md` §4) + prinsip salinan | Setiap rujukan punya satu alamat tetap; dokumen menyimpan salinan saat dibuat |
| M2 Stok tidak nyata | `gudang` + `stok` | Ketersediaan dihitung otomatis (`tersedia = tercatat − terkunci`), per barang per gudang |
| M3 Pelanggan terpecah | `pelanggan` + `kontak` | Satu toko = satu baris (kode unik); banyak orang kontak lewat `kontak`, bukan banyak baris toko |
| M4 Kredit tak terkendali | `pelanggan` + `sales_order` + `sales_invoice` + `ar_payment` | `limit_kredit` + `top` + status `blocked`/`blacklist`; cek otomatis saat pesanan disetujui (`spect.md` §4.3); piutang selalu terbaca dari INV + alokasinya |
| M5 Harga tak konsisten | `harga_jual` + `pricelist_pelanggan` + `satuan` + `konversi_satuan` | Harga per satuan per periode per jenjang, tercatat siapa mengesahkannya; pesanan mengunci harga lewat salinan (§4.3) |
| M6 Komisi perebutan | `karyawan` + `pelanggan` + `sales_order` | Setiap toko punya penjual & SPV penanggung jawab; omzet dan komisi dihitung dari data (baris `sales_order_detail`), bukan buku |
| M7 Laporan lambat | `kategori_barang` + `kota` + `jurnal_umum` + seluruh master | Grup laporan memakai kategori & kota yang distandardkan; pembukuan satu pintu di `jurnal_umum` (§4.12) |
| M8 Tanpa jejak | `tgl_dibuat`/`tgl_diubah` + `approved_by`/`recorded_by` di semua tabel + hapus lunak | Perubahan master teramati; tiap dokumen tercatat pembuat & pengesah; dokumen lama tidak pernah hilang |
| M9 Satuan liar | `satuan` + `konversi_satuan` + `qty_basis` di detail dokumen | Konversi per barang; setiap detail dokumen menyimpan jumlah dalam satuan dasar, semua cek stok memakai satuan dasar |
| M10 Buta multi-gudang | `gudang` (bertipe) + `stok` (barang×gudang) + `stock_transfer` | Stok terlihat per lokasi; transfer tercatat dua tahap (§4.6); barang "di jalan" tidak hilang dari laporan |

### 6.1 Keputusan Desain dan Alasannya

Beberapa pertanyaan "mengapa dibuat seperti ini" yang muncul saat
perencanaan, beserta jawabannya:

**a. Mengapa tabel master, bukan langsung tabel transaksi?**
Transaksi (pesanan, pengiriman, faktur) adalah *peristiwa*; master adalah
*referensi*. Peristiwa tanpa referensi tidak bisa divalidasi — pesanan
tidak bisa dicek stok/harga/batas kreditnya bila barang, pelanggan, dan
harganya tidak punya alamat tetap. Maka master didahulukan; tabel
transaksi kemudian (kini dispesifikasikan di `spect.md` §4 dan ERD-nya di
`erd.md` §3).

**b. Mengapa harga di tabel terpisah dari `barang`?**
Harga distributor berubah per satuan, per jenjang (ecer/grosir), dan per
periode (promosi). Menyimpan harga di dalam baris barang berarti satu harga
per barang dan riwayatnya hilang. Pemisahan memberi **riwayat harga**
("kapan harga dus ini 40.000?") dan kemampuan mempromosikan tanpa
merusak data barang.

**c. Mengapa stok per (barang, gudang) dan tidak ada di `barang`?**
Perusahaan punya 3 gudang + area konsinyasi. Stok di satu angka global
akan buta di mana barangnya (M10). Ketersediaan pun harus memisahkan
*terkunci* (sudah dijanjikan lewat pesanan) dan *bebas* — dihitung,
bukan diketik, agar tidak salah ketik.

**d. Mengapa konversi satuan per barang, bukan global?**
Satu dus air mineral = 24 buah, tetapi satu dus mi instan = 40 buah.
Rasio global akan salah total. Konversi harus melekat pada barang.

**e. Mengapa "tujuan barang" merujuk ke pelanggan, bukan kota?**
Spesifikasi awal menyebut barang punya asal (pemasok) dan tujuan. Tujuan
yang bermakna bisnis adalah **pelanggan utamanya** — untuk penetapan harga
khusus, riwayat, dan default. Kota tinggal alamat; pelanggan adalah
siapa. Kota aktual pengiriman tetap tercatat di data pelanggan dan di
dokumen pengirimannya.

**f. Mengapa kode stabil dan hapus lunak (status), bukan hapus keras?**
Dokumen lama menunjuk master. Kalau toko lama dihapus, faktur tahun lalu
menjadi tidak terbaca. Status `nonaktif`/`blacklist` mematikan entitas
tanpa menghapus sejarah — audit tetap mungkin (M8).

**g. Mengapa integritas dua lapis (basis data + aplikasi)?**
Basis data menjamin **struktur** (tidak ada rujukan menggantung, stok
tidak negatif, harga tidak duplikat periode). Kebijakan bisnis
(batas kredit, wewenang diskon, daftar hitam, larangan lingkar atasan)
ada di lapisan aplikasi karena bisa berubah tanpa mengubah struktur —
dan tiap aturan terdokumentasi per tabel di `spect.md` bagian "Batasan",
lengkap dengan kondisi berhasil dan gagalnya.

**h. Mengapa `kontak` dipisah dari `pelanggan`/`pemasok`?**
Satu toko punya pemilik, kepala gudangnya, dan bendahernya — tiga orang
untuk hal berbeda (keputusan, terima barang, bayar). Menambah kontak
tidak boleh menambah baris toko (menghidupkan kembali M3).

---

## 7. Manfaat yang Diharapkan & Indikator Keberhasilan

| Aspek | Sebelum (manual) | Sesudah (target) |
|-------|------------------|------------------|
| Waktu laporan bulanan | 3 hari kerja | < 10 menit (otomatis) |
| Kejadian penjualan melebihi stok | ±8/bulan | 0 (sistem menolak stok tidak cukup) |
| Selisih stock opname | ±2% nilai stok | < 0,5% (stok nyata, opname jarang) |
| Piutang terpecah | Tak terhitung | 0 (satu toko = satu baris) |
| Pelanggaran batas kredit | Rutin, tak terlihat | Ditolak/ditahan sistem + persetujuan tercatat |
| Inkonsistensi harga | Rutin (M5) | 100% sesuai daftar harga + riwayat lengkap |
| Sengketa komisi | Tiap 1–2 bulan | Tidak ada (dihitung dari data) |
| Lacak perubahan | Mustahil | Ada (waktu & pengesah tercatat) |

Kriteria keberhasilan proyek (di luar angka di atas):
1. Seluruh 16 tabel master terisi data awal yang benar (kualitas data awal
   adalah tanggung jawab tiap bagian, bukan proyek IT).
2. Alur pesanan → pengiriman → tagih berjalan utuh tanpa mencatat
   ganda.
3. Tiap aturan bisnis di `spect.md` (Batasan) teruji dengan skenario
   berhasil dan gagal yang terdokumentasi.

---

## 8. Biaya & Manfaat (Perkiraan ROI)

Angka di bawah adalah **estimasi tingkat perencanaan** (order of magnitude),
bukan audit — divalidasi lagi saat desain rinci. Dasar: omzet perusahaan
diperkirakan ±Rp 600–800 juta/bulan (500 pelanggan dengan mix ecer/grosir/
pelanggan utama), nilai stok ±Rp 1 miliar.

### 8.1 Manfaat Tahunan (kalau sistem berjalan)

| Manfaat | Dasar | Perkiraan/tahun |
|---------|-------|-----------------|
| Penjualan kembali yang hilang | 2–3% omzet (Bab 4) | Rp 160–240 juta |
| Piutang lebih terkendali | 1,5–2% omzet (M4) | Rp 120–160 juta |
| Selisih opname mengecil | 2% nilai stok (M9) | Rp 20–30 juta |
| Penghematan tenaga kerja manual | ±12 hari-orang/bulan ≈ 4,5–5 FTE × Rp 2,5–4 juta/hari-orang | Rp 360–570 juta |
| **Total manfaat langsung** | | **±Rp 0,7–1,0 miliar/tahun** |

Manfaat tidak terukur (tetap signifikan): jejak audit (M8), wewenang yang
ditegakkan sistem (diskon/batas kredit), laporan per kota/kategori/penjual
yang tidak ada sebelumnya (M7) — ini yang membuat keputusan bisnis berhenti
mengandalkan firasat.

### 8.2 Biaya (Perkiraan)

| Komponen | Perkiraan | Keterangan |
|----------|-----------|------------|
| Pengembangan (spek → DDL/DML/DCL → form) | Rp 600 juta–1,2 miliar (sekali) | 1–2 developer + 1 DBA, 3–4 bulan |
| Migrasi & pembersihan data awal | Rp 100–200 juta (sekali) | 500 pelanggan, 2.000 barang, daftar harga; dedup M3 |
| Pelatihan & pendampingan 1 bulan | Rp 50–100 juta (sekali) | 40 karyawan, per bagian |
| Infrastruktur (1 server virtual + cadangan) | Rp 50–100 juta (sekali) + Rp 30–60 juta/tahun | Backup harian, monitoring |
| Pemeliharaan & pengembangan lanjutan | Rp 100–300 juta/tahun | 0,5–1 FTE |
| **Total** | **±Rp 0,8–1,6 miliar (tahun pertama) + Rp 0,15–0,4 miliar/tahun** | |

### 8.3 Bayaran Balik

| Tahun | Manfaat (Rp miliar) | Biaya (Rp miliar) | Kumulatif |
|-------|--------------------|-------------------|-----------|
| 1 | 0,7–1,0 | 0,95–1,6 | −0,95 s.d. +0,05 |
| 2 | 0,7–1,0 | 0,15–0,4 | +0,4 s.d. +1,6 |
| 3 | 0,7–1,0 | 0,15–0,4 | +0,6 s.d. +2,8 |

Meskipun memakai angka paling pesimis, proyek **balik modal sebelum akhir
tahun ke-2**. Membandingkan dengan kerugian berjalan (±Rp 400–600 juta/
tahun hilang akibat M2+M4 saja), menunda pembangunan berarti terus
membuang uang setiap bulan.

---

## 9. Tata Kelola Data (RACI)

Basis data tanpa pemilik data akan kembali menjadi "Excel-nya orang lain"
— hanya kali ini lebih cepat rusak. Setiap master data punya **pemilik
(Accountable)** yang bertanggung jawab atas isinya, sementara peran
penerapan hak akses mengikuti skema DCL di `spect.md` §7 (`dcl_contoh.sql`).

### 9.1 Pemilik Master Data

| Master data | Pemilik (A) | Pengisi (R) | Konsultasi (C) | Informasi (I) |
|-------------|-------------|-------------|----------------|----------------|
| `departemen`, `karyawan` | HRD | admin kepegawaian | bagian terkait | seluruh pegawai |
| `kota` | admin sistem | admin sistem (impor BPS) | — | seluruh bagian |
| `pemasok` | bagian keuangan | bagian keuangan | pembelian | gudang |
| `barang`, `satuan`, `konversi_satuan`, `kategori_barang` | bagian supply chain | pembelian | keuangan (harga) | penjualan, gudang |
| `pelanggan`, `kontak` | kepala penjualan | sales | keuangan (kredit) | gudang, pengiriman |
| `gudang`, `stok` | kepala gudang | gudang (lewat transaksi resmi) | keuangan | supply chain |
| `harga_jual`, `pricelist_pelanggan` | bagian keuangan | keuangan (dasar), sales (khusus) | manajer, direktur | seluruh bagian |
| `mata_uang`, `kurs` | bagian keuangan | keuangan (input harian) | — | seluruh bagian |

### 9.2 Aturan Tata Kelola

1. **Satu pemilik per master.** Perubahan data master hanya sah lewat
   pemiliknya atau pendelegasian tertulis; tidak ada "tanya sana, tanya
   sini" (menghilangkan M8).
2. **Hak akses per peran** sesuai DCL: sales mengisi `pelanggan`, keuangan
   memegang `harga_jual`/`pricelist`, gudang hanya lewat transaksi resmi —
   stok tidak bisa "diedit manual" (asumsi 7 di `spect.md`).
3. **Persetujuan tercatat.** Harga khusus dan perubahan harga di bawah
   harga pokok wajib `approved_by` (asumsi 6 di `spect.md`).
4. **SLA data rujukan:** input kurs 1×/hari kerja (5 menit, bagian
   keuangan); promo punya tanggal mulai/akhir yang jelas; dedup pelanggan
   dicek bulanan (peringatan duplik nama, 3.6 di `spect.md`).
5. **Kualitas data awal adalah tanggung jawab tiap bagian**, bukan proyek
   IT (kriteria keberhasilan 1 di Bab 7) — pemilik master di atas adalah
   yang memverifikasi sebelum dimuat.
6. **Penyelesaian beda pendapat** (mis. kota pelanggan, penanggung jawab
   toko): pemilik master memutus, keputusannya tercatat; data bersejarah
   tidak diubah (prinsip salinan).

---

## 10. Batasan Lingkup & Risiko

**Lingkup proyek ini:** 16 tabel master + 12 dokumen transaksi (23 tabel)
+ aturan/justifikasinya (`spect.md`), ERD-nya di `erd.md`. **Di luar
lingkup (dokumen/file terpisah berikutnya):** implementasi DDL
(`ddl_master.sql`, `ddl_transaksi.sql`), data awal (DML), dan hak akses
(DCL).

**Fitur yang sengaja tidak didukung pada lingkup ini** (dicatat di
`spect.md`): multi-pemasok per barang, multi-peran per karyawan, skema
komisi.

**Risiko yang diidentifikasi & mitigasinya:**

| Risiko | Penjelasan | Mitigasi |
|--------|-----------|----------|
| Kualitas data awal | Prinsip "master lebih dulu" berarti master yang salah akan dikalibrasi oleh semua transaksi (sampah masuk, sampah keluar) | Pemutakhiran data awal (500 pelanggan, 2.000 barang, daftar harga) dijadwalkan per bagian dengan penanggung jawab; verifikasi silang sebelum dimuat |
| Kebiasaan lama | Penjual terbiasa menulis di buku; takut "terikat" sistem | Buku tetap boleh sebagai cadangan lapangan; input digital oleh bagian administrasi di kantor; fase pendampingan 1 bulan |
| Perawatan data rujukan | Kurs & harga periode harus terisi rutin | Tugas harian 5 menit (kurs) + prosedur promo (mulai/akhir, pengesah) |
| Ruang lingkup membesar | Tekanan menambah tabel transaksi di proyek ini | Sudah dispekkan dalam lingkup yang sama (`spect.md` §4, ERD `erd.md` §3) setelah master stabil; tetap file DDL/DML/DCL-nya terpisah |

---

## 11. Kesimpulan

Kasus PT Maju Distribusi Sejahtera menunjukkan bahwa **sistem pencatatan
manual yang tersebar** — buku gudang, Excel penjual, Excel keuangan,
daftar harga cetak — tidak lagi sanggup menopang skala 500 pelanggan dan
2.000 kode barang: data terpecah, stok buta, kredit tak terkendali, harga
tidak konsisten, dan laporan lambat.

Basis data ini menjawab masalah itu satu per satu (Bab 6): 16 tabel master
untuk satu sumber kebenaran, plus 12 dokumen transaksi (23 tabel) yang
mewakili tiap peristiwa resmi (pesan, terima, pesan-jual, kirim, tagih,
bayar, opname, retur, transfer, jurnal). Prinsip yang menjaga keutuhannya:
master lebih dulu, kode stabil, hapus lunak, integritas dua lapis, salinan
dokumen, dan mutasi stok hanya lewat dokumen resmi. Keputusan-keputusan
desainnya dapat ditelusuri langsung dari kebutuhan bisnis, bukan dari
kebiasaan.

**Rekomendasi:** lanjutkan proyek dengan urutan:
1. `ddl_master.sql` — tabel + keterbatasan + pemicu;
2. `dml_seed.sql` — data awal (kota BPS, satuan, kategori, mata uang,
   departemen, karyawan inti, gudang, pelanggan, barang, daftar harga);
3. `dcl_contoh.sql` — hak akses per peran;
4. `ddl_transaksi.sql` — 23 tabel transaksi `spect.md` §4 (kunci gabungan,
   kunci asing antardokumen, kolom tersimpan, pemicu keseimbangan jurnal).
