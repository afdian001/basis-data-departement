# Basis Data Departemen — Distributor FMCG

Studi kasus desain basis data master & transaksi untuk **PT Maju Distribusi Sejahtera**
(distributor makanan & minuman: ±2.000 kode barang, ±500 pelanggan, ±30 pemasok, 3 gudang).
Engine: **MySQL 8.0.16+** (InnoDB, `utf8mb4`).

## Isi

| File | Isi |
|------|-----|
| `spect.md` | Spesifikasi: 16 tabel master + 12 dokumen transaksi (23 tabel), skema, relasi (80), batasan, kasus uji |
| `laporan.md` | Laporan justifikasi pembangunan basis data (analisis kebutuhan, RACI) |
| `erd.md` | ERD notasi Chen (Mermaid `flowchart`) — master + transaksi |
| `ddl_master.sql` | DDL tabel master: `CREATE DATABASE distributor_master_db` + 16 tabel + trigger & constraint |
| `dml_seed.sql` | Data awal (seed) tabel master, jalankan setelah DDL |
| `dcl_contoh.sql` | Contoh peran & hak akses (sales, spv, gudang, finance, admin, manajer, direktur) |
| `erd/` | Versi diagram ERD dalam Draw.io (entitas inti, master penuh, alur pembelian/utang, penjualan/piutang, stok & jurnal) + skrip pembangun XML |

## Cara pakai

```bash
# 1. DDL (membuat basis data + tabel)
mysql -u <admin> -p < ddl_master.sql

# 2. Seed data awal
mysql -u <admin> -p < dml_seed.sql

# 3. Peran & hak akses (password di DCL adalah placeholder — setel sesuai kebijakan)
mysql -u <admin> -p < dcl_contoh.sql
```

## Catatan

- Basis data menegakkan **batas minimum** (constraint, check, trigger). Aturan bisnis
  level aplikasi (batas kredit, tumpang-tindih periode, lingkaran atasan, daftar hitam)
  sengaja tidak diletakkan di sini.
- `ddl_transaksi.sql` menyusul; spek transaksinya sudah ada di `spect.md` §4.
- DCL memakai placeholder password — jangan pakai langsung di lingkungan produksi.
