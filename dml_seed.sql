-- =====================================================================
-- DML SEED — Data awal tabel master
-- Rujukan : spect.md §3 (contoh tiap tabel) · jalankan SETELAH ddl_master.sql
-- Prinsip : "master lebih dulu" (asumsi 2) — urut INSERT mengikuti
--           rantai ketergantungan (spect.md §2)
-- Kota    : 4 baris contoh. Data BPS penuh (±900) diimpor terpisah
--           memakai INSERT ... ON DUPLICATE KEY UPDATE (spect.md §3.2).
-- =====================================================================

USE distributor_master_db;

-- 1. kota -------------------------------------------------------------
INSERT INTO kota (kode_kota, nama_kota, kode_provinsi, nama_provinsi, status) VALUES
  ('317500', 'Jakarta Pusat',  '31', 'DKI Jakarta', 'aktif'),
  ('327301', 'Kota Bandung',   '32', 'Jawa Barat',  'aktif'),
  ('327401', 'Kab. Bekasi',    '32', 'Jawa Barat',  'aktif'),
  ('357102', 'Kota Surabaya',  '35', 'Jawa Timur',  'aktif');

-- 2. departemen -------------------------------------------------------
INSERT INTO departemen (kode_departemen, nama_departemen, keterangan) VALUES
  ('FIN', 'Keuangan',     'Tagihan, harga, piutang/utang, kurs'),
  ('SLS', 'Penjualan',    'Sales & supervisi lapangan'),
  ('GUD', 'Gudang',       'Penyimpanan, penerimaan, pengiriman'),
  ('LOG', 'Logistik',     'Transportasi & rute'),
  ('HRD', 'Kepegawaian',  'SDM & penggajian'),
  ('DIR', 'Direksi',      'Pimpinan');

-- 3. mata_uang (persis satu is_base=TRUE — dijaga trigger) -----------
INSERT INTO mata_uang (kode_mata_uang, nama_mata_uang, simbol, jumlah_desimal, is_base, status) VALUES
  ('IDR', 'Rupiah',             'Rp', 0, TRUE,  'aktif'),
  ('USD', 'US Dollar',          '$',  2, FALSE, 'aktif'),
  ('SGD', 'Singapore Dollar',   'S$', 2, FALSE, 'aktif');

-- 4. satuan -----------------------------------------------------------
INSERT INTO satuan (kode_satuan, nama_satuan, tipe) VALUES
  ('PCS', 'Pieces',    'jumlah'),
  ('DUS', 'Dus',       'jumlah'),
  ('KRT', 'Karton',    'jumlah'),
  ('KG',  'Kilogram',  'berat'),
  ('KPK', 'Keping',    'berat'),
  ('LTR', 'Liter',     'volume');

-- 5. kategori_barang (pohon maks 3 jenjang) ---------------------------
INSERT INTO kategori_barang (kode_kategori, nama_kategori, parent_kode, level, urutan, status) VALUES
  ('MINMN', 'Minuman',   NULL,  0, 1, 'aktif'),
  ('MNSFT', 'Soft Drink', 'MINMN', 1, 1, 'aktif'),
  ('MNISO', 'Isotonik',   'MNSFT', 2, 1, 'aktif'),
  ('PBR',   'Pangan',    NULL,  0, 2, 'aktif'),
  ('PBRMI', 'Mi Instan',  'PBR',   1, 1, 'aktif');

-- 6. karyawan (kode_atasan diisi bertahap: puncak dulu) -------------
INSERT INTO karyawan
  (kode_karyawan, nama_karyawan, jabatan, role, kode_departemen,
   kode_atasan, kode_kota, tgl_masuk, no_telepon, email, status) VALUES
  ('K0001', 'Budi Santoso',  'Direktur',       'direktur', 'DIR', NULL,    '317500', '2010-03-01', '081100000001', 'budi@ptmds.co.id',  'aktif'),
  ('K0003', 'Siti Rahayu',   'Manajer Penjualan', 'manajer', 'SLS', 'K0001', '317500', '2012-07-01', '081100000003', 'siti@ptmds.co.id',   'aktif'),
  ('K0010', 'Rahmat Fauzi',  'Staff Keuangan', 'finance',  'FIN', 'K0001', '317500', '2015-01-15', '081100000010', 'rahmat@ptmds.co.id', 'aktif'),
  ('K0005', 'Andi Wijaya',   'SPV Penjualan',  'spv',      'SLS', 'K0003', '317500', '2014-05-01', '081100000005', 'andi@ptmds.co.id',   'aktif'),
  ('K0012', 'Dewi Lestari',  'Sales Surabaya', 'sales',    'SLS', 'K0005', '357102', '2019-02-01', '081100000012', 'dewi@ptmds.co.id',   'aktif'),
  ('K0021', 'Joko Susilo',   'Kepala Gudang Pusat', 'gudang', 'GUD', 'K0003', '327401', '2013-09-01', '081100000021', 'joko@ptmds.co.id',  'aktif'),
  ('K0022', 'Eko Prasetyo',  'Kepala Gudang Cabang', 'gudang', 'GUD', 'K0003', '327301', '2016-04-10', '081100000022', 'eko@ptmds.co.id',   'aktif');

-- 7. pemasok ----------------------------------------------------------
INSERT INTO pemasok
  (kode_pemasok, nama_pemasok, alamat, kode_kota, npwp, top_default, status) VALUES
  ('P0001', 'PT Aqua Nusantara',
   'Jl. Raya Bandung No. 12, Kota Bandung', '327301', '02.384.123-456X1', 30, 'aktif'),
  ('P0002', 'PT Gula Sejahtera',
   'Jl. Industri Timur No. 5, Kota Surabaya', '357102', '05.111.222-333X7', 30, 'aktif'),
  ('P0004', 'PT Snack Cendekia',
   'Jl. Pasar Kebon No. 8, Kota Surabaya', '357102', NULL, 14, 'blacklist'),
  ('P0009', 'PT Aqua Nusantara – Divisi Ekspor',
   'Jl. Pelabuhan Indah No. 1, Jakarta Pusat', '317500', '02.998.776-554X2', 45, 'aktif');

-- 8. pelanggan --------------------------------------------------------
INSERT INTO pelanggan
  (kode_pelanggan, nama_pelanggan, nama_pemilik, alamat_kirim, kode_kota,
   kode_sales, kode_spv, limit_kredit, top, tipe_pelanggan, status, tgl_bergabung) VALUES
  ('C00001', 'Toko Berkah', 'Pak Slamet',
   'Jl. Melati No. 3, Jakarta Pusat', '317500',
   'K0012', 'K0005', 0, 0, 'ecer', 'aktif', '2021-01-10'),
  ('C00002', 'PT Retail Nusantara', 'Ibu Maya',
   'Jl. Raya Sukarno No. 100, Kota Surabaya', '357102',
   'K0012', 'K0005', 50000000.00, 60, 'key_account', 'aktif', '2019-06-01'),
  ('C00007', 'Minimarket Sinar Jaya', 'Bp. Hendra',
   'Jl. Pemuda No. 21, Kota Surabaya', '357102',
   'K0012', 'K0005', 25000000.00, 45, 'modern_trade', 'blocked', '2020-02-14'),
  ('C00010', 'Warung Pak Jaya', 'Pak Jaya',
   'Jl. Kenanga No. 7, Jakarta Pusat', '317500',
   'K0012', 'K0005', 0, 0, 'ecer', 'aktif', '2022-08-05');

-- 9. gudang -----------------------------------------------------------
INSERT INTO gudang
  (kode_gudang, nama_gudang, tipe_gudang, kode_kota, alamat, penanggung_jawab, status) VALUES
  ('G001', 'Gudang Pusat Cikarang', 'pusat',      '327401',
   'Jl. Industri Cikarang Blok D2', 'K0021', 'aktif'),
  ('G002', 'Cabang Bandung',        'cabang',     '327301',
   'Jl. Cikapundung No. 44, Bandung', 'K0022', 'aktif'),
  ('KSG1', 'Rak Indomart area CBD', 'konsinyasi', '317500',
   'Rak mitra, area CBD Jakarta', NULL, 'aktif');

-- 10. barang -----------------------------------------------------------
INSERT INTO barang
  (kode_barang, nama_barang, kode_barkode, kode_kategori, kode_satuan_base,
   kode_pemasok, berat_per_unit, volume_per_unit, harga_beli_avg, status) VALUES
  ('B00001', 'AquaFresh 600ml', '8998860012345', 'MNSFT', 'PCS', 'P0001',
   0.300, 0.0004, 32000.00, 'aktif'),
  ('B00002', 'Gula Kristal 500g', NULL, 'PBR', 'KG', 'P0002',
   1.000, 0.0006, 18000.00, 'aktif'),
  ('B00500', 'NesWise 250ml', '8998860055667', 'MNSFT', 'PCS', 'P0001',
   0.250, 0.0003, 15000.00, 'discontinued');

-- 11. stok (qty_available terhitung otomatis: on_hand - allocated) -----
INSERT INTO stok
  (kode_barang, kode_gudang, qty_on_hand, qty_allocated,
   qty_min, qty_max, lokasi_rak, tgl_last_opname) VALUES
  ('B00001', 'G001', 1000.000, 300.000, 500.000, 2000.000, 'A3-07', '2026-11-30'),
  ('B00001', 'G002',  400.000,   0.000, 300.000,  800.000, 'B1-02', '2026-11-30'),
  ('B00002', 'G001',  250.000,  50.000, 100.000,  400.000, 'C2-01', '2026-11-30');

-- 12. konversi_satuan ---------------------------------------------------
INSERT INTO konversi_satuan
  (kode_barang, dari_satuan, ke_satuan, faktor, arahan, is_default) VALUES
  ('B00001', 'DUS', 'PCS', 24.000000, 'ke_kecil', TRUE),
  ('B00001', 'KRT', 'DUS',  5.000000, 'ke_kecil', FALSE),
  ('B00002', 'KPK', 'KG',  0.500000, 'ke_besar', TRUE),
  ('B00002', 'DUS', 'KG', 10.000000, 'ke_besar', FALSE);

-- 13. harga_jual ---------------------------------------------------------
INSERT INTO harga_jual
  (kode_barang, kode_satuan, berlaku_mulai, berlaku_sampai,
   tipe_harga, harga, min_qty, status) VALUES
  ('B00001', 'DUS', '2026-01-01', NULL,        'ecer',  45000.00, 1.000,  'aktif'),
  ('B00001', 'DUS', '2026-01-01', NULL,        'grosir', 43500.00, 10.000, 'aktif'),
  ('B00001', 'DUS', '2026-12-01', '2026-12-15','promo', 42000.00, 1.000,  'aktif');

-- 14. pricelist_pelanggan -------------------------------------------------
INSERT INTO pricelist_pelanggan
  (kode_pelanggan, kode_barang, kode_satuan, berlaku_mulai, berlaku_sampai,
   harga_khusus, kode_sales, status) VALUES
  ('C00002', 'B00001', 'DUS', '2027-01-01', NULL, 41000.00, 'K0003', 'aktif'),
  ('C00002', 'B00002', 'DUS', '2027-01-01', NULL, 58000.00, 'K0003', 'aktif');

-- 15. kurs -----------------------------------------------------------------
INSERT INTO kurs (kode_mata_uang, tgl_berlaku, kurs_beli, kurs_jual, sumber) VALUES
  ('USD', '2026-12-09', 16100.000000, 16200.000000, 'BI'),
  ('USD', '2026-12-10', 16250.000000, 16350.000000, 'BI');

-- 16. kontak (polimorfik: tipe_entitas + kode_entitas) ---------------------
INSERT INTO kontak
  (kode_kontak, tipe_entitas, kode_entitas, nama_kontak, jabatan,
   no_telepon, email, is_pic_utama, is_pic_kirim, is_pic_tagih) VALUES
  ('CNT00001', 'pelanggan', 'C00002', 'Pak Hendra', 'Pemilik',
   '081234500001', 'hendra@retailnusantara.co.id', TRUE,  FALSE, FALSE),
  ('CNT00002', 'pelanggan', 'C00002', 'Ibu Maya',  'Keuangan',
   '081234500002', 'maya@retailnusantara.co.id',   FALSE, FALSE, TRUE),
  ('CNT00003', 'pelanggan', 'C00002', 'Pak Slamet','Kepala Gudang',
   '081234500003', 'slamet@retailnusantara.co.id', FALSE, TRUE,  FALSE);

-- =====================================================================
-- VERIFIKASI CEPAT
-- =====================================================================
-- SELECT COUNT(*) AS kota      FROM kota;            -- 4
-- SELECT COUNT(*) AS barang    FROM barang;          -- 3
-- SELECT COUNT(*) AS stok      FROM stok;            -- 3
-- SELECT kode_barang, kode_gudang, qty_on_hand, qty_allocated,
--        qty_available AS dihitung
--   FROM stok;   -- B00001/G001 -> 700.000
-- SELECT COUNT(*) AS dasar     FROM mata_uang WHERE is_base;  -- 1
