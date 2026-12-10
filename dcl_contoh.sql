-- =====================================================================
-- DCL CONTOH — Peran & hak akses basis data
-- Rujukan : spect.md §6 langkah 3 (peran: sales, spv, gudang, finance,
--           admin, manajer, direktur) · laporan.md Bab 9 (RACI)
--
-- Prinsip :
--  1. Hak per TABEL, bukan GRANT ALL PRIVILEGES (kecuali direktur/admin).
--  2. Hak DML di sini adalah LANGIT-LANGIT: aturan bisnis (batas kredit,
--     stok resmi transaksi, persetujuan harga) tetap ditegakkan aplikasi.
--  3. Password di bawah PLACEHOLDER — setel via kebijakan perusahaan.
--  4. Tabel transaksi (belum ada) diberi GRANT melalui skema sama saat
--     spek transaksinya selesai.
-- =====================================================================

USE distributor_master_db;

-- ---------------------------------------------------------------------
-- 1. Pembuat user (sekali saja)
-- ---------------------------------------------------------------------
CREATE USER IF NOT EXISTS 'dist_sales'  @'localhost' IDENTIFIED BY '<password-sales>';
CREATE USER IF NOT EXISTS 'dist_spv'    @'localhost' IDENTIFIED BY '<password-spv>';
CREATE USER IF NOT EXISTS 'dist_gudang' @'localhost' IDENTIFIED BY '<password-gudang>';
CREATE USER IF NOT EXISTS 'dist_finance'@'localhost' IDENTIFIED BY '<password-finance>';
CREATE USER IF NOT EXISTS 'dist_manajer'@'localhost' IDENTIFIED BY '<password-manajer>';
CREATE USER IF NOT EXISTS 'dist_admin'  @'localhost' IDENTIFIED BY '<password-admin>';
CREATE USER IF NOT EXISTS 'dist_direktur'@'localhost' IDENTIFIED BY '<password-direktur>';
CREATE USER IF NOT EXISTS 'dist_report' @'localhost' IDENTIFIED BY '<password-report>';

-- Daftar tabel master (pemakaian berulang di bawah)
--   M = kota, departemen, mata_uang, satuan, kategori_barang, karyawan,
--       pemasok, pelanggan, gudang, barang, stok, konversi_satuan,
--       harga_jual, pricelist_pelanggan, kurs, kontak

-- ---------------------------------------------------------------------
-- 2. SALES — isi data pelanggan & kontak; baca master lainnya
-- ---------------------------------------------------------------------
GRANT SELECT   ON distributor_master_db.kota              TO 'dist_sales'@'localhost';
GRANT SELECT   ON distributor_master_db.karyawan          TO 'dist_sales'@'localhost';
GRANT SELECT   ON distributor_master_db.barang            TO 'dist_sales'@'localhost';
GRANT SELECT   ON distributor_master_db.konversi_satuan   TO 'dist_sales'@'localhost';
GRANT SELECT   ON distributor_master_db.satuan            TO 'dist_sales'@'localhost';
GRANT SELECT   ON distributor_master_db.harga_jual        TO 'dist_sales'@'localhost';
GRANT SELECT   ON distributor_master_db.stok              TO 'dist_sales'@'localhost';
GRANT SELECT   ON distributor_master_db.pelanggan,
                distributor_master_db.kontak              TO 'dist_sales'@'localhost';
GRANT INSERT, UPDATE ON distributor_master_db.pelanggan,
                            distributor_master_db.kontak  TO 'dist_sales'@'localhost';
-- (UPDATE dibatasi aplikasi: sales tidak mengubah limit_kredit/status —
--  hak basis data di atas adalah langit-langit, bukan keputusannya)

-- ---------------------------------------------------------------------
-- 3. SPV — sales + pengesahan data pelanggan & pricelist
-- ---------------------------------------------------------------------
GRANT SELECT, INSERT, UPDATE ON distributor_master_db.pelanggan,
                              distributor_master_db.kontak,
                              distributor_master_db.pricelist_pelanggan
                              TO 'dist_spv'@'localhost';
GRANT SELECT   ON distributor_master_db.* TO 'dist_spv'@'localhost';

-- ---------------------------------------------------------------------
-- 4. GUDANG — baca master; ubah stok HANYA lewat transaksi resmi (aplikasi)
-- ---------------------------------------------------------------------
GRANT SELECT   ON distributor_master_db.* TO 'dist_gudang'@'localhost';
GRANT INSERT, UPDATE ON distributor_master_db.stok
                      TO 'dist_gudang'@'localhost';

-- ---------------------------------------------------------------------
-- 5. FINANCE — harga, pricelist, kurs, pemasok; read-only sisanya
-- ---------------------------------------------------------------------
GRANT SELECT   ON distributor_master_db.* TO 'dist_finance'@'localhost';
GRANT INSERT, UPDATE ON distributor_master_db.harga_jual,
                            distributor_master_db.pricelist_pelanggan,
                            distributor_master_db.kurs,
                            distributor_master_db.pemasok
                            TO 'dist_finance'@'localhost';
-- is_base pada mata_uang dijaga trigger (persis satu dasar) — tidak ada
-- GRANT khusus; UPDATE tetap boleh tapi akan ditolak trigger bila salah.

-- ---------------------------------------------------------------------
-- 6. MANAJER — approve pricelist, status pelanggan (blocked/blacklist),
--    pengesahan gudang
-- ---------------------------------------------------------------------
GRANT SELECT   ON distributor_master_db.* TO 'dist_manajer'@'localhost';
GRANT UPDATE   ON distributor_master_db.pelanggan,
                          distributor_master_db.pricelist_pelanggan,
                          distributor_master_db.gudang
                          TO 'dist_manajer'@'localhost';

-- ---------------------------------------------------------------------
-- 7. ADMIN — seluruh master (tanpa DDL/DCL)
-- ---------------------------------------------------------------------
GRANT SELECT, INSERT, UPDATE, DELETE ON distributor_master_db.*
                                      TO 'dist_admin'@'localhost';

-- ---------------------------------------------------------------------
-- 8. DIREKTUR — penuh pada skema ini
-- ---------------------------------------------------------------------
GRANT ALL PRIVILEGES ON distributor_master_db.*
                      TO 'dist_direktur'@'localhost';

-- ---------------------------------------------------------------------
-- 9. REPORTING — read-only untuk laporan (dashboard, BI tools)
-- ---------------------------------------------------------------------
GRANT SELECT ON distributor_master_db.*
              TO 'dist_report'@'localhost';

FLUSH PRIVILEGES;

-- =====================================================================
-- PEMETAKAN USER <-> PERAN (spect.md §6, laporan.md Bab 9)
--   dist_sales     -> role 'sales'
--   dist_spv       -> role 'spv'
--   dist_gudang    -> role 'gudang'
--   dist_finance   -> role 'finance'
--   dist_manajer   -> role 'manajer'
--   dist_admin     -> role 'admin'
--   dist_direktur  -> role 'direktur'
--   dist_report    -> tanpa role (read-only lintas peran)
-- =====================================================================
