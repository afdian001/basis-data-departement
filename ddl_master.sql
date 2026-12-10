-- =====================================================================
-- DDL TABEL MASTER — Basis Data Distributor
-- PT Maju Distribusi Sejahtera (studi kasus)
--
-- Mesin        : MySQL 8.0.16+ (constraint CHECK aktif)
-- Penyimpanan  : InnoDB · utf8mb4
-- Rujukan      : spect.md (skema §3, relasi §4, asumsi global §5)
-- Urutan CREATE: sesuai rantai ketergantungan (spect.md §2)
--
-- Jalankan:  mysql -u <admin> -p < distributor_master_db < ddl_master.sql
-- Catatan   : aturan level aplikasi (batas kredit, tumpang-tindih periode,
--             lingkaran atasan, daftar hitam, dll.) TIDAK ada di sini —
--             basis data hanya menegakkan batas minimum (asumsi 5).
-- =====================================================================

CREATE DATABASE IF NOT EXISTS distributor_master_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE distributor_master_db;

SET NAMES utf8mb4;

-- ---------------------------------------------------------------------
-- Bersihkan dulu (urutan terbalik dari ketergantungan)
-- ---------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_mata_uang_base_ins;
DROP TRIGGER IF EXISTS trg_mata_uang_base_upd;
DROP TABLE IF EXISTS kontak;
DROP TABLE IF EXISTS kurs;
DROP TABLE IF EXISTS pricelist_pelanggan;
DROP TABLE IF EXISTS harga_jual;
DROP TABLE IF EXISTS konversi_satuan;
DROP TABLE IF EXISTS stok;
DROP TABLE IF EXISTS barang;
DROP TABLE IF EXISTS gudang;
DROP TABLE IF EXISTS pelanggan;
DROP TABLE IF EXISTS pemasok;
DROP TABLE IF EXISTS karyawan;
DROP TABLE IF EXISTS kategori_barang;
DROP TABLE IF EXISTS satuan;
DROP TABLE IF EXISTS mata_uang;
DROP TABLE IF EXISTS departemen;
DROP TABLE IF EXISTS kota;

-- ---------------------------------------------------------------------
-- 1. kota — rujukan lokasi (BPS). Asumsi 9: tidak harus lengkap.
--    Keunikan nama PER PROVINSI (bukan global) — lihat spect.md §3.2.
-- ---------------------------------------------------------------------
CREATE TABLE kota (
  kode_kota       CHAR(6)     NOT NULL,
  nama_kota       VARCHAR(50) NOT NULL,
  kode_provinsi   CHAR(2)     NOT NULL,  -- wajib untuk kunci unik per provinsi
  nama_provinsi   VARCHAR(50) NULL,
  status          ENUM('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
  PRIMARY KEY (kode_kota),
  UNIQUE KEY uq_kota_provinsi_nama (kode_provinsi, nama_kota)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 2. departemen — struktur organisasi (5–20 baris)
-- ---------------------------------------------------------------------
CREATE TABLE departemen (
  kode_departemen CHAR(3)     NOT NULL,
  nama_departemen VARCHAR(50) NOT NULL,
  keterangan      VARCHAR(100) NULL,
  PRIMARY KEY (kode_departemen),
  UNIQUE KEY uq_departemen_nama (nama_departemen)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 3. mata_uang — persis SATU baris is_base=TRUE (dijaga trigger di bawah)
-- ---------------------------------------------------------------------
CREATE TABLE mata_uang (
  kode_mata_uang CHAR(3)     NOT NULL,
  nama_mata_uang VARCHAR(30) NOT NULL,
  simbol         VARCHAR(5)  NULL,
  jumlah_desimal TINYINT UNSIGNED NOT NULL DEFAULT 2,
  is_base        BOOLEAN    NOT NULL DEFAULT FALSE,
  status         ENUM('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
  PRIMARY KEY (kode_mata_uang),
  CONSTRAINT ck_mata_uang_desimal CHECK (jumlah_desimal <= 4)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 4. satuan — kamus satuan ukur
-- ---------------------------------------------------------------------
CREATE TABLE satuan (
  kode_satuan CHAR(3) NOT NULL,
  nama_satuan VARCHAR(30) NOT NULL,
  tipe        ENUM('jumlah','berat','volume','panjang') NOT NULL,
  PRIMARY KEY (kode_satuan)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 5. kategori_barang — pohon kedalaman maks 3 jenjang (asumsi: tidak berdaur
--    dicek aplikasi — MySQL tidak bisa cek siklus dalam satu constraint)
-- ---------------------------------------------------------------------
CREATE TABLE kategori_barang (
  kode_kategori CHAR(5)     NOT NULL,
  nama_kategori VARCHAR(50) NOT NULL,
  parent_kode   CHAR(5)     NULL,
  level         TINYINT UNSIGNED NOT NULL DEFAULT 0,
  urutan        SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  status        ENUM('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
  PRIMARY KEY (kode_kategori),
  CONSTRAINT ck_kategori_level CHECK (level <= 3),
  CONSTRAINT fk_kategori_parent
    FOREIGN KEY (parent_kode) REFERENCES kategori_barang (kode_kategori)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 6. karyawan — "karawan" = karyawan wajib punya departemen
-- ---------------------------------------------------------------------
CREATE TABLE karyawan (
  kode_karyawan CHAR(5)     NOT NULL,
  nama_karyawan VARCHAR(50) NOT NULL,
  jabatan       VARCHAR(50) NULL,
  role          ENUM('sales','spv','gudang','finance','admin','manajer','direktur')
                NOT NULL,
  kode_departemen CHAR(3)   NOT NULL,
  kode_atasan   CHAR(5)     NULL,   -- NULL = puncak hierarki
  kode_kota     CHAR(6)     NULL,   -- kota domisili (satu kota per karyawan)
  tgl_masuk     DATE        NOT NULL,
  no_telepon    VARCHAR(20) NULL,
  email         VARCHAR(100) NULL,
  status        ENUM('aktif','cuti','resign','phk') NOT NULL DEFAULT 'aktif',
  PRIMARY KEY (kode_karyawan),
  UNIQUE KEY uq_karyawan_email (email),
  CONSTRAINT ck_karyawan_atasan
    CHECK (kode_atasan IS NULL OR kode_atasan <> kode_karyawan),
  CONSTRAINT fk_karyawan_dep
    FOREIGN KEY (kode_departemen) REFERENCES departemen (kode_departemen)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_karyawan_atasan
    FOREIGN KEY (kode_atasan) REFERENCES karyawan (kode_karyawan)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_karyawan_kota
    FOREIGN KEY (kode_kota) REFERENCES kota (kode_kota)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;
-- Catatan: lingkaran atasan (A atas B, B atas A) tidak bisa dicek per-baris;
-- ditegakkan aplikasi (spect.md §3.4 Batasan).

-- ---------------------------------------------------------------------
-- 7. pemasok — satu baris = satu entitas hukum
-- ---------------------------------------------------------------------
CREATE TABLE pemasok (
  kode_pemasok CHAR(5)      NOT NULL,
  nama_pemasok VARCHAR(100) NOT NULL,
  alamat       VARCHAR(150) NULL,
  no_telepon   VARCHAR(20)  NULL,
  email        VARCHAR(100) NULL,
  kode_kota    CHAR(6)      NOT NULL,
  npwp         VARCHAR(20)  NULL,
  top_default  TINYINT UNSIGNED NOT NULL DEFAULT 30,
  status       ENUM('aktif','nonaktif','blacklist') NOT NULL DEFAULT 'aktif',
  PRIMARY KEY (kode_pemasok),
  UNIQUE KEY uq_pemasok_nama (nama_pemasok),
  CONSTRAINT ck_pemasok_top CHECK (top_default <= 120),
  CONSTRAINT fk_pemasok_kota
    FOREIGN KEY (kode_kota) REFERENCES kota (kode_kota)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 8. pelanggan — tujuan barang (sisi penjualan)
-- ---------------------------------------------------------------------
CREATE TABLE pelanggan (
  kode_pelanggan CHAR(6)     NOT NULL,
  nama_pelanggan VARCHAR(100) NOT NULL,
  nama_pemilik   VARCHAR(50) NULL,
  alamat_kirim   VARCHAR(200) NOT NULL,   -- wajib: dasar pengiriman
  alamat_tagih   VARCHAR(200) NULL,
  kode_kota      CHAR(6)     NOT NULL,
  kode_sales     CHAR(5)     NULL,        -- penjual penanggung jawab
  kode_spv       CHAR(5)     NULL,        -- SPV pembina
  npwp           VARCHAR(20) NULL,
  email          VARCHAR(100) NULL,
  no_telepon     VARCHAR(20) NULL,
  limit_kredit   DECIMAL(15,2) NOT NULL DEFAULT 0,  -- 0 = hanya COD
  top            TINYINT UNSIGNED NOT NULL DEFAULT 30,
  tipe_pelanggan ENUM('ecer','grosir','key_account','modern_trade','ecommerce')
                 NOT NULL DEFAULT 'ecer',
  status         ENUM('aktif','nonaktif','blocked','blacklist')
                 NOT NULL DEFAULT 'aktif',
  tgl_bergabung  DATE        NULL,
  tgl_dibuat     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  tgl_diubah     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                 ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (kode_pelanggan),
  CONSTRAINT ck_pelanggan_limit CHECK (limit_kredit >= 0),
  CONSTRAINT ck_pelanggan_top CHECK (top <= 180),
  CONSTRAINT fk_pelanggan_kota
    FOREIGN KEY (kode_kota) REFERENCES kota (kode_kota)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_pelanggan_sales
    FOREIGN KEY (kode_sales) REFERENCES karyawan (kode_karyawan)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_pelanggan_spv
    FOREIGN KEY (kode_spv) REFERENCES karyawan (kode_karyawan)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 9. gudang — lokasi fisik stok (bertipe)
-- ---------------------------------------------------------------------
CREATE TABLE gudang (
  kode_gudang      CHAR(4)     NOT NULL,
  nama_gudang      VARCHAR(50) NOT NULL,
  tipe_gudang      ENUM('pusat','cabang','konsinyasi','transit','reject')
                   NOT NULL,
  kode_kota        CHAR(6)     NULL,
  alamat           VARCHAR(200) NULL,
  penanggung_jawab CHAR(5)     NULL,      -- peran: gudang
  kapasitas_maks   DECIMAL(12,2) NOT NULL DEFAULT 0,  -- patokan perencanaan
  status           ENUM('aktif','tutup','maintenance') NOT NULL DEFAULT 'aktif',
  PRIMARY KEY (kode_gudang),
  CONSTRAINT fk_gudang_kota
    FOREIGN KEY (kode_kota) REFERENCES kota (kode_kota)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_gudang_pj
    FOREIGN KEY (penanggung_jawab) REFERENCES karyawan (kode_karyawan)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 10. barang — objek bisnis utama (asal = pemasok, tujuan = pelanggan)
-- ---------------------------------------------------------------------
CREATE TABLE barang (
  kode_barang      CHAR(6)      NOT NULL,
  nama_barang      VARCHAR(100) NOT NULL,
  kode_barkode    CHAR(13)     NULL,      -- EAN/GTIN-13; unik bila diisi
  kode_kategori    CHAR(5)      NOT NULL,
  kode_satuan_base CHAR(3)      NOT NULL,
  kode_pemasok     CHAR(5)      NOT NULL,  -- asal (pemasok utama)
  kode_tujuan      CHAR(6)      NULL,      -- tujuan bawaan (pelanggan utama)
  berat_per_unit   DECIMAL(10,3) NOT NULL DEFAULT 0,  -- kg / satuan dasar
  volume_per_unit  DECIMAL(10,3) NOT NULL DEFAULT 0,  -- m3 / satuan dasar
  harga_beli_avg   DECIMAL(15,2) NOT NULL DEFAULT 0,  -- rata-rata bergerak
  status           ENUM('aktif','nonaktif','discontinued')
                   NOT NULL DEFAULT 'aktif',
  tgl_dibuat       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  tgl_diubah       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                   ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (kode_barang),
  UNIQUE KEY uq_barang_barkode (kode_barkode),
  CONSTRAINT ck_barang_berat CHECK (berat_per_unit >= 0),
  CONSTRAINT ck_barang_volume CHECK (volume_per_unit >= 0),
  CONSTRAINT ck_barang_harga_beli CHECK (harga_beli_avg >= 0),
  CONSTRAINT fk_barang_kategori
    FOREIGN KEY (kode_kategori) REFERENCES kategori_barang (kode_kategori)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_barang_satuan
    FOREIGN KEY (kode_satuan_base) REFERENCES satuan (kode_satuan)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_barang_pemasok
    FOREIGN KEY (kode_pemasok) REFERENCES pemasok (kode_pemasok)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_barang_tujuan
    FOREIGN KEY (kode_tujuan) REFERENCES pelanggan (kode_pelanggan)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;
-- Catatan: kode tidak pernah dipakai ulang; harga_beli_avg hanya berubah
-- lewat transaksi penerimaan (asumsi 5, level aplikasi).

-- ---------------------------------------------------------------------
-- 11. stok — satu baris per (barang, gudang). qty_available DIHITUNG,
--     bukan diketik (asumsi 7)
-- ---------------------------------------------------------------------
CREATE TABLE stok (
  kode_barang  CHAR(6) NOT NULL,
  kode_gudang  CHAR(4) NOT NULL,
  qty_on_hand  DECIMAL(12,3) NOT NULL DEFAULT 0,
  qty_allocated DECIMAL(12,3) NOT NULL DEFAULT 0,
  qty_available DECIMAL(12,3)
    GENERATED ALWAYS AS (qty_on_hand - qty_allocated) STORED,
  qty_min      DECIMAL(12,3) NOT NULL DEFAULT 0,
  qty_max      DECIMAL(12,3) NOT NULL DEFAULT 0,
  lokasi_rak   VARCHAR(20)  NULL,
  tgl_last_opname DATE     NULL,
  tgl_dibuat   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  tgl_diubah   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
               ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (kode_barang, kode_gudang),
  KEY idx_stok_gudang (kode_gudang, kode_barang),  -- laporan per lokasi
  CONSTRAINT ck_stok_on_hand CHECK (qty_on_hand >= 0),
  CONSTRAINT ck_stok_alloc CHECK (qty_allocated >= 0),
  CONSTRAINT ck_stok_alloc_max CHECK (qty_allocated <= qty_on_hand),
  CONSTRAINT ck_stok_min_max CHECK (qty_min <= qty_max),
  CONSTRAINT fk_stok_barang
    FOREIGN KEY (kode_barang) REFERENCES barang (kode_barang)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_stok_gudang
    FOREIGN KEY (kode_gudang) REFERENCES gudang (kode_gudang)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;
-- Catatan: perubahan qty hanya lewat transaksi resmi (asumsi 7) — level
-- aplikasi; di sini hanya batasan aritmetikanya.

-- ---------------------------------------------------------------------
-- 12. konversi_satuan — rasio PER BARANG (asumsi 8)
-- ---------------------------------------------------------------------
CREATE TABLE konversi_satuan (
  kode_barang CHAR(6) NOT NULL,
  dari_satuan CHAR(3) NOT NULL,
  ke_satuan   CHAR(3) NOT NULL,
  faktor      DECIMAL(15,6) NOT NULL,   -- 1 dari_satuan = faktor x ke_satuan
  arahan      ENUM('ke_kecil','ke_besar') NOT NULL,
  is_default  BOOLEAN NOT NULL DEFAULT FALSE,
  PRIMARY KEY (kode_barang, dari_satuan, ke_satuan),
  CONSTRAINT ck_konversi_faktor CHECK (faktor > 0),
  CONSTRAINT ck_konversi_arah CHECK (dari_satuan <> ke_satuan),
  CONSTRAINT fk_konversi_barang
    FOREIGN KEY (kode_barang) REFERENCES barang (kode_barang)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_konversi_dari
    FOREIGN KEY (dari_satuan) REFERENCES satuan (kode_satuan)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_konversi_ke
    FOREIGN KEY (ke_satuan) REFERENCES satuan (kode_satuan)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;
-- Catatan: maks satu is_default per (barang, satuan tujuan) + kompatibilitas
-- tipe satuan — level aplikasi (spect.md §3.10).

-- ---------------------------------------------------------------------
-- 13. harga_jual — daftar harga dasar per barang-satuan-periode-tipe
-- ---------------------------------------------------------------------
CREATE TABLE harga_jual (
  kode_barang  CHAR(6) NOT NULL,
  kode_satuan  CHAR(3) NOT NULL,
  berlaku_mulai DATE   NOT NULL,
  tipe_harga   ENUM('ecer','grosir','promo','khusus') NOT NULL DEFAULT 'ecer',
  harga        DECIMAL(15,2) NOT NULL,
  berlaku_sampai DATE   NULL,            -- NULL = masih berlaku
  min_qty      DECIMAL(12,3) NOT NULL DEFAULT 1,
  status       ENUM('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
  PRIMARY KEY (kode_barang, kode_satuan, berlaku_mulai, tipe_harga),
  CONSTRAINT ck_harga_nilai CHECK (harga >= 0),
  CONSTRAINT ck_harga_periode
    CHECK (berlaku_sampai IS NULL OR berlaku_sampai >= berlaku_mulai),
  CONSTRAINT fk_harga_barang
    FOREIGN KEY (kode_barang) REFERENCES barang (kode_barang)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_harga_satuan
    FOREIGN KEY (kode_satuan) REFERENCES satuan (kode_satuan)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;
-- Catatan: tumpang-tindih periode antar baris (bukan dalam satu baris)
-- dicek aplikasi; prioritas: pricelist > promo > grosir > ecer (asumsi 6).

-- ---------------------------------------------------------------------
-- 14. pricelist_pelanggan — harga negosiasi per pelanggan
-- ---------------------------------------------------------------------
CREATE TABLE pricelist_pelanggan (
  kode_pelanggan CHAR(6) NOT NULL,
  kode_barang    CHAR(6) NOT NULL,
  kode_satuan    CHAR(3) NOT NULL,
  berlaku_mulai  DATE    NOT NULL,
  harga_khusus   DECIMAL(15,2) NOT NULL,
  berlaku_sampai DATE    NULL,
  kode_sales     CHAR(5) NOT NULL,        -- pengaju/pengesah (wajib)
  status         ENUM('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
  PRIMARY KEY (kode_pelanggan, kode_barang, kode_satuan, berlaku_mulai),
  CONSTRAINT ck_pricelist_nilai CHECK (harga_khusus >= 0),
  CONSTRAINT ck_pricelist_periode
    CHECK (berlaku_sampai IS NULL OR berlaku_sampai >= berlaku_mulai),
  CONSTRAINT fk_pricelist_pelanggan
    FOREIGN KEY (kode_pelanggan) REFERENCES pelanggan (kode_pelanggan)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_pricelist_barang
    FOREIGN KEY (kode_barang) REFERENCES barang (kode_barang)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_pricelist_satuan
    FOREIGN KEY (kode_satuan) REFERENCES satuan (kode_satuan)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_pricelist_sales
    FOREIGN KEY (kode_sales) REFERENCES karyawan (kode_karyawan)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 15. kurs — arsip nilai tukar harian
-- ---------------------------------------------------------------------
CREATE TABLE kurs (
  kode_mata_uang CHAR(3) NOT NULL,
  tgl_berlaku    DATE   NOT NULL,
  kurs_beli      DECIMAL(15,6) NOT NULL,
  kurs_jual       DECIMAL(15,6) NOT NULL,
  kurs_tengah     DECIMAL(15,6)
    GENERATED ALWAYS AS ((kurs_beli + kurs_jual) / 2) STORED,
  sumber         VARCHAR(30) NOT NULL DEFAULT 'BI',
  PRIMARY KEY (kode_mata_uang, tgl_berlaku),
  CONSTRAINT ck_kurs_beli CHECK (kurs_beli > 0),
  CONSTRAINT ck_kurs_jual CHECK (kurs_jual > 0),
  CONSTRAINT ck_kurs_urut CHECK (kurs_beli <= kurs_jual),
  CONSTRAINT fk_kurs_matauang
    FOREIGN KEY (kode_mata_uang) REFERENCES mata_uang (kode_mata_uang)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 16. kontak — orang kontak per pelanggan/pemasok (POLIMORFIK)
--     Tidak ada kunci asing fisik (MySQL tidak bisa FK ke dua tabel);
--     validasi tipe_entitas <> kode_entitas dilakukan aplikasi
--     (spect.md §3.16 & §4 baris 26–27)
-- ---------------------------------------------------------------------
CREATE TABLE kontak (
  kode_kontak    CHAR(8)     NOT NULL,
  tipe_entitas   ENUM('pelanggan','pemasok') NOT NULL,
  kode_entitas   CHAR(6)     NOT NULL,    -- muat C000xx dan P000xx
  nama_kontak    VARCHAR(50) NOT NULL,
  jabatan        VARCHAR(50) NULL,
  no_telepon     VARCHAR(20) NULL,
  email          VARCHAR(100) NULL,
  is_pic_utama   BOOLEAN NOT NULL DEFAULT FALSE,
  is_pic_kirim   BOOLEAN NOT NULL DEFAULT FALSE,
  is_pic_tagih   BOOLEAN NOT NULL DEFAULT FALSE,
  catatan        VARCHAR(200) NULL,
  status         ENUM('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
  PRIMARY KEY (kode_kontak),
  UNIQUE KEY uq_kontak_entitas (tipe_entitas, kode_entitas, kode_kontak),
  KEY idx_kontak_entitas (tipe_entitas, kode_entitas)
) ENGINE=InnoDB;

-- =====================================================================
-- TRIGGER — persis satu mata uang dasar
-- =====================================================================
DELIMITER $$

CREATE TRIGGER trg_mata_uang_base_ins
BEFORE INSERT ON mata_uang
FOR EACH ROW
BEGIN
  IF NEW.is_base = TRUE THEN
    IF (SELECT COUNT(*) FROM mata_uang WHERE is_base = TRUE) > 0 THEN
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Hanya boleh ada satu mata uang dasar (is_base=TRUE)';
    END IF;
  END IF;
END$$

CREATE TRIGGER trg_mata_uang_base_upd
BEFORE UPDATE ON mata_uang
FOR EACH ROW
BEGIN
  IF NEW.is_base = TRUE AND OLD.is_base = FALSE THEN
    IF (SELECT COUNT(*) FROM mata_uang
        WHERE is_base = TRUE AND kode_mata_uang <> NEW.kode_mata_uang) > 0 THEN
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Sudah ada mata uang dasar lain; matikan yang lama dulu';
    END IF;
  END IF;
END$$

DELIMITER ;

-- =====================================================================
-- RINGKASAN
-- 16 tabel · 28 relasi (26 FK fisika + 2 polimorfik via kontak)
-- FK : ON DELETE RESTRICT + ON UPDATE CASCADE (spect.md §4)
-- Batasan DB: PK/UK/CHECK/generated column; sisanya level aplikasi (asumsi 5)
-- =====================================================================
