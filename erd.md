# ERD — Tabel Basis Data Distributor (Notasi Chen)

> Rujukan: `spect.md` §3 (skema master) & §4 (skema transaksi) · daftar relasi lengkap di `spect.md` §5 (80 relasi) · DDL: `ddl_master.sql`
> Format: **Mermaid `flowchart`** dengan notasi **Chen** (persegi panjang = entitas, elips = atribut, belah ketupat = relasi).
> Pratinjau di VS Code (`Ctrl+Shift+V` pada blok mermaid), mermaid.live, atau render CLI:
> `npx @mermaid-js/mermaid-cli -i erd.mmd -o erd.svg` (salin blok ke `erd.mmd`).

**Legenda notasi Chen di sini:**
- **Persegi panjang (double border)** = entitas (tabel)
- **Elips** = atribut; atribut yang digarisbawahi = kunci utama (PK); atribut bersambung garis putus = kunci asing (FK)
- **Belah ketupat (diamond)** = relasi antar entitas
- Garis menghubungkan entitas ↔ relasi, dengan **kardinalitas `1` / `N`** di sisi masing-masing entitas
- Relasi garis putus-putus = relasi **polimorfik logis** (tidak ada FK fisik MySQL, divalidasi aplikasi)

---

## 1. Grafik ERD Chen — 5 Entitas Inti

```mermaid
flowchart TD
    %% --- Entitas (persegi panjang, double border) ---
    subgraph departemen["departemen"]
        direction TB
        d_pk[/kode_departemen/]
        d_nama[nama_departemen]
    end
    subgraph kota["kota"]
        direction TB
        k_pk[/kode_kota/]
        k_nama[nama_kota]
        k_prov[kode_provinsi]
        k_status[status]
    end
    subgraph pemasok["pemasok"]
        direction TB
        p_pk[/kode_pemasok/]
        p_nama[nama_pemasok]
        p_kota(-.-kode_kota-.-)
        p_top[top_default]
        p_status[status]
    end
    subgraph karyawan["karyawan"]
        direction TB
        kr_pk[/kode_karyawan/]
        kr_nama[nama_karyawan]
        kr_role[role]
        kr_dep(-.-kode_departemen-.-)
        kr_atas(-.-kode_atasan-.-)
        kr_kota(-.-kode_kota-.-)
    end
    subgraph barang["barang"]
        direction TB
        b_pk[/kode_barang/]
        b_nama[nama_barang]
        b_barcode[nama: kode_barkode]
        b_kat(-.-kode_kategori-.-)
        b_sat(-.-kode_satuan_base-.-)
        b_pem(-.-kode_pemasok-.-)
        b_tuj(-.-kode_tujuan-.-)
        b_status[status]
    end
    subgraph pelanggan["pelanggan"]
        direction TB
        pl_pk[/kode_pelanggan/]
        pl_nama[nama_pelanggan]
        pl_kota(-.-kode_kota-.-)
        pl_sales(-.-kode_sales-.-)
        pl_limit[limit_kredit]
        pl_tipe[tipe_pelanggan]
        pl_status[status]
    end

    %% --- Relasi (belah ketupat) ---
    R1{{1 kode_departemen}}
    R2{{2 kode_atasan}}
    R3{{3 kode_kota}}
    R4{{4 kode_kota}}
    R5{{5 kode_kota}}
    R6{{6 kode_kota}}
    R7{{7 kode_pemasok}}
    R8{{8 kode_tujuan}}
    R9{{9 kode_sales}}
    R10{{10 kode_atasan}}

    departemen --- R1 --- karyawan
    karyawan --- R2 --- karyawan
    kota --- R3 --- pemasok
    kota --- R4 --- pelanggan
    kota --- R5 --- gudang
    kota --- R6 --- karyawan
    pemasok --- R7 --- barang
    pelanggan --- R8 --- barang
    karyawan --- R9 --- pelanggan
    karyawan --- R10 --- pelanggan

    %% --- Kardinalitas ---
    linkStyle default stroke-width:2px
```

> Keterangan: `kategori_barang`, `satuan`, dan `kontak` disengaja tidak digambar di diagram inti — relasinya lengkap di diagram penuh (di bawah).

**Tabel atribut — 5 entitas inti**

| Tabel | Atribut | Tipe | Kunci | Keterangan |
|-------|---------|------|-------|------------|
| `departemen` | `kode_departemen` | CHAR(3) | PK | Mis. `FIN`, `SLS`, `GUD`, `LOG`, `HRD`, `DIR` |
| | `nama_departemen` | VARCHAR(50) | UK | |
| `kota` | `kode_kota` | CHAR(6) | PK | Kode BPS 6 digit (4 digit + `00`), mis. `317500` |
| | `nama_kota` | VARCHAR(60) | | |
| | `kode_provinsi` | CHAR(2) | | Kode BPS provinsi, mis. `31` |
| | `status` | ENUM | | |
| `pemasok` | `kode_pemasok` | CHAR(5) | PK | Mis. `P0001` |
| | `nama_pemasok` | VARCHAR(100) | UK | |
| | `kode_kota` | CHAR(6) | FK | Kota domisili |
| | `top_default` | TINYINT | | Jatuh tempo bawaan (hari) |
| | `status` | ENUM | | `aktif` / `nonaktif` / `blacklist` |
| `karyawan` | `kode_karyawan` | CHAR(5) | PK | Mis. `K0001` |
| | `nama_karyawan` | VARCHAR(100) | | |
| | `role` | ENUM | | `sales`/`spv`/`gudang`/`finance`/`admin`/`manajer`/`direktur` |
| | `kode_departemen` | CHAR(3) | FK | Wajib memiliki departemen |
| | `kode_atasan` | CHAR(5) | FK | Atasan langsung (direktur = kosong) |
| | `kode_kota` | CHAR(6) | FK | Kota domisili |
| `barang` | `kode_barang` | CHAR(6) | PK | Mis. `B00001` |
| | `nama_barang` | VARCHAR(100) | | |
| | `kode_barkode` | CHAR(13) | UK | EAN/GTIN-13 |
| | `kode_kategori` | CHAR(5) | FK | Klasifikasi |
| | `kode_satuan_base` | CHAR(3) | FK | Satuan dasar stok (mis. `PCS`) |
| | `kode_pemasok` | CHAR(5) | FK | Pemasok utama |
| | `kode_tujuan` | CHAR(6) | FK | Tujuan bawaan: pelanggan utama |
| | `harga_beli_avg` | DECIMAL(15,2) | | Rata-rata bergerak (hanya via GRN) |
| | `status` | ENUM | | `aktif` / `discontinued` |
| `pelanggan` | `kode_pelanggan` | CHAR(6) | PK | Mis. `C00001` |
| | `nama_pelanggan` | VARCHAR(100) | | |
| | `kode_kota` | CHAR(6) | FK | Dasar laporan per kota |
| | `kode_sales` | CHAR(5) | FK | Penjual penanggung jawab |
| | `kode_spv` | CHAR(5) | FK | SPV pembina |
| | `limit_kredit` | DECIMAL(15,2) | | |
| | `tipe_pelanggan` | ENUM | | `ecer`/`grosir`/`utama` |
| | `status` | ENUM | | `aktif` / `blocked` / `blacklist` |

---

## 2. Grafik ERD Chen — Penuh (16 Tabel Master, 28 Relasi)

```mermaid
flowchart TD
    subgraph mata_uang["mata_uang"]
        direction TB
        mu_pk[/kode_mata_uang/]
        mu_nama[nama_mata_uang]
        mu_base[is_base]
        mu_status[status]
    end
    subgraph satuan["satuan"]
        direction TB
        s_pk[/kode_satuan/]
        s_nama[nama_satuan]
        s_tipe[tipe]
    end
    subgraph kategori_barang["kategori_barang"]
        direction TB
        kb_pk[/kode_kategori/]
        kb_nama[nama_kategori]
        kb_parent(-.-parent_kode-.-)
        kb_level[level]
        kb_status[status]
    end
    subgraph gudang["gudang"]
        direction TB
        g_pk[/kode_gudang/]
        g_nama[nama_gudang]
        g_tipe[tipe_gudang]
        g_kota(-.-kode_kota-.-)
        g_pj(-.-penanggung_jawab-.-)
        g_status[status]
    end
    subgraph stok["stok"]
        direction TB
        sk_b(-.-kode_barang-.-)
        sk_g(-.-kode_gudang-.-)
        sk_on[qty_on_hand]
        sk_alloc[qty_allocated]
        sk_avail[qty_available ~generated~]
        sk_min[qty_min]
        sk_max[qty_max]
    end
    subgraph konversi_satuan["konversi_satuan"]
        direction TB
        ks_b(-.-kode_barang-.-)
        ks_d(-.-dari_satuan-.-)
        ks_k(-.-ke_satuan-.-)
        ks_f[faktor]
        ks_def[is_default]
    end
    subgraph harga_jual["harga_jual"]
        direction TB
        hj_b(-.-kode_barang-.-)
        hj_s(-.-kode_satuan-.-)
        hj_m[berlaku_mulai]
        hj_t[tipe_harga]
        hj_h[harga]
        hj_s2[berlaku_sampai]
    end
    subgraph pricelist_pelanggan["pricelist_pelanggan"]
        direction TB
        pp_p(-.-kode_pelanggan-.-)
        pp_b(-.-kode_barang-.-)
        pp_s(-.-kode_satuan-.-)
        pp_m[berlaku_mulai]
        pp_h[harga_khusus]
        pp_sl(-.-kode_sales-.-)
    end
    subgraph kurs["kurs"]
        direction TB
        ks2_mu(-.-kode_mata_uang-.-)
        ks2_t[tgl_berlaku]
        ks2_beli[kurs_beli]
        ks2_jual[kurs_jual]
        ks2_tengah[kurs_tengah ~generated~]
        ks2_s[sumber]
    end
    subgraph kontak["kontak"]
        direction TB
        c_pk[/kode_kontak/]
        c_tipe[tipe_entitas]
        c_ent[kode_entitas]
        c_nama[nama_kontak]
        c_utama[is_pic_utama]
        c_kirim[is_pic_kirim]
        c_tagih[is_pic_tagih]
        c_status[status]
    end

    R11{{11 penanggung_jawab}}
    R12{{12 parent_kode}}
    R13{{13 kode_kategori}}
    R14{{14 kode_satuan_base}}
    R15{{15 dari_satuan}}
    R16{{16 ke_satuan}}
    R17{{17 kode_barang}}
    R18{{18 kode_satuan}}
    R19{{19 kode_barang}}
    R20{{20 kode_pelanggan}}
    R21{{21 kode_barang}}
    R22{{22 kode_satuan}}
    R23{{23 kode_sales}}
    R24{{24 kode_barang}}
    R25{{25 kode_gudang}}
    R26{{26 polimorfik}}
    R27{{27 polimorfik}}
    R28{{28 kode_mata_uang}}

    karyawan --- R11 --- gudang
    kategori_barang --- R12 --- kategori_barang
    kategori_barang --- R13 --- barang
    satuan --- R14 --- barang
    satuan --- R15 --- konversi_satuan
    satuan --- R16 --- konversi_satuan
    barang --- R17 --- konversi_satuan
    satuan --- R18 --- harga_jual
    barang --- R19 --- harga_jual
    pelanggan --- R20 --- pricelist_pelanggan
    barang --- R21 --- pricelist_pelanggan
    satuan --- R22 --- pricelist_pelanggan
    karyawan --- R23 --- pricelist_pelanggan
    barang --- R24 --- stok
    gudang --- R25 --- stok
    pelanggan -.-> R26 -.-> kontak
    pemasok -.-> R27 -.-> kontak
    mata_uang --- R28 --- kurs

    classDef poly stroke-dasharray: 5 5
    class R26,R27 poly
```

**Tabel atribut — 16 tabel master**

| Tabel | Atribut | Tipe | Kunci | Keterangan |
|-------|---------|------|-------|------------|
| `mata_uang` | `kode_mata_uang` | CHAR(3) | PK | ISO 4217: `IDR`, `USD`, `SGD`, `EUR`, `CNY` |
| | `nama_mata_uang` | VARCHAR(30) | | |
| | `is_base` | BOOL | | Mata uang dasar = `IDR` |
| | `status` | ENUM | | |
| `satuan` | `kode_satuan` | CHAR(3) | PK | `PCS`, `DUS`, `KRT`, `KG`, `LTR`, `KPK` |
| | `nama_satuan` | VARCHAR(30) | | |
| | `tipe` | ENUM | | |
| `kategori_barang` | `kode_kategori` | CHAR(5) | PK | Mis. `MINMN`, `MNSFT`, `MNISO` |
| | `nama_kategori` | VARCHAR(50) | | |
| | `parent_kode` | CHAR(5) | FK | Pohon kategori |
| | `level` | TINYINT | | |
| | `status` | ENUM | | |
| `gudang` | `kode_gudang` | CHAR(4) | PK | `G001` pusat, `G002` cabang, `KSG1` konsinyasi, `T001` transit, `RJ1` reject |
| | `nama_gudang` | VARCHAR(60) | | |
| | `tipe_gudang` | ENUM | | `pusat`/`cabang`/`konsinyasi`/`transit`/`reject` |
| | `kode_kota` | CHAR(6) | FK | Lokasi fisik |
| | `penanggung_jawab` | CHAR(5) | FK | Karyawan |
| | `status` | ENUM | | |
| `stok` | `kode_barang` | CHAR(6) | PK,FK | |
| | `kode_gudang` | CHAR(4) | PK,FK | |
| | `qty_on_hand` | DECIMAL(12,3) | | |
| | `qty_allocated` | DECIMAL(12,3) | | Terkunci lewat SO |
| | `qty_available` | DECIMAL(12,3) | generated | `on_hand − allocated` |
| | `qty_min` | DECIMAL(12,3) | | Titik pesan ulang |
| | `qty_max` | DECIMAL(12,3) | | |
| `konversi_satuan` | `kode_barang` | CHAR(6) | PK,FK | |
| | `dari_satuan` | CHAR(3) | PK,FK | |
| | `ke_satuan` | CHAR(3) | PK,FK | |
| | `faktor` | DECIMAL(10,4) | | Rasio konversi |
| | `is_default` | BOOL | | |
| `harga_jual` | `kode_barang` | CHAR(6) | PK,FK | |
| | `kode_satuan` | CHAR(3) | PK,FK | |
| | `berlaku_mulai` | DATE | PK,FK | |
| | `tipe_harga` | ENUM | PK,FK | `ecer`/`grosir` |
| | `harga` | DECIMAL(15,2) | | |
| | `berlaku_sampai` | DATE | | |
| `pricelist_pelanggan` | `kode_pelanggan` | CHAR(6) | PK,FK | |
| | `kode_barang` | CHAR(6) | PK,FK | |
| | `kode_satuan` | CHAR(3) | PK,FK | |
| | `berlaku_mulai` | DATE | PK,FK | |
| | `harga_khusus` | DECIMAL(15,2) | | |
| | `kode_sales` | CHAR(5) | FK | Pengesah |
| `kurs` | `kode_mata_uang` | CHAR(3) | PK,FK | |
| | `tgl_berlaku` | DATE | PK,FK | |
| | `kurs_beli` | DECIMAL(15,6) | | |
| | `kurs_jual` | DECIMAL(15,6) | | |
| | `kurs_tengah` | DECIMAL(15,6) | generated | |
| | `sumber` | VARCHAR(50) | | |
| `kontak` | `kode_kontak` | CHAR(8) | PK | `CNT00001` |
| | `tipe_entitas` | ENUM | | `pelanggan`/`pemasok` |
| | `kode_entitas` | CHAR(6) | | Polimorfik, divalidasi aplikasi |
| | `nama_kontak` | VARCHAR(100) | | |
| | `is_pic_utama` | BOOL | | |
| | `is_pic_kirim` | BOOL | | |
| | `is_pic_tagih` | BOOL | | |
| | `status` | ENUM | | |

### Catatan pembacaan

- **Relasi 26–27 (polimorfik):** `kontak` menunjuk `pelanggan` **atau** `pemasok` lewat pasangan kolom (`tipe_entitas`, `kode_entitas`). MySQL tidak mendukung FK fisika ke dua tabel sekaligus, jadi relasinya digambar putus-putus dan validasinya berada di lapisan aplikasi (spect.md §3.16).
- **Kolom generated:** `stok.qty_available` = `qty_on_hand − qty_allocated` dan `kurs.kurs_tengah` = rata-rata beli/jual — stored generated column, hanya dibaca.
- **Kardinalitas opsional** (`o|` di Crow's Foot): relasi 5, 6, 8, 9, 10, 11 — kolom FK-nya boleh NULL sesuai skema.
- **Jumlah:** 28 relasi = 26 kunci asing fisika + 2 rujukan logis polimorfik (selengkap daftar di `spect.md` §5, relasi 1–28).

---

## 3. Grafik ERD Chen — Dokumen Transaksi (23 Tabel, 52 Relasi)

> Nomor relasi 29–80 sesuai `spect.md` §5.

### 3.1 Alur Pembelian & Utang (relasi 29–36, 65–68, 72–75, 78, 80)

```mermaid
flowchart TD
    subgraph PO["purchase_order"]
        direction TB
        po_pk[/kode_po/]
        po_tgl[tgl_po]
        po_pem(-.-kode_pemasok-.-)
        po_gud(-.-kode_gudang-.-)
        po_pbl(-.-kode_pembeli-.-)
        po_tjan[tgl_terima_janj]
        po_tot[total_po]
        po_stat[status]
        po_app(-.-approved_by-.-)
        po_tglapp[tgl_disetujui]
    end
    subgraph POD["purchase_order_detail"]
        direction TB
        pod_po(-.-kode_po-.-)
        pod_ur[urut_detail]
        pod_bar(-.-kode_barang-.-)
        pod_sat(-.-kode_satuan-.-)
        pod_qty[qty_dipesan]
        pod_qbas[qty_basis]
        pod_hrg[harga_satuan]
        pod_qtrm[qty_terima]
        pod_qret[qty_retur]
        pod_tot[total_detail]
    end
    subgraph GRN["grn"]
        direction TB
        grn_pk[/kode_grn/]
        grn_tgl[tgl_grn]
        grn_po(-.-kode_po-.-)
        grn_gud(-.-kode_gudang-.-)
        grn_pen(-.-kode_penerima-.-)
        grn_stat[status]
        grn_ver(-.-verified_by-.-)
        grn_tglver[tgl_verifikasi]
    end
    subgraph GRND["grn_detail"]
        direction TB
        grnd_grn(-.-kode_grn-.-)
        grnd_ur[urut_detail]
        grnd_po(-.-kode_po-.-)
        grnd_urpo(urut_po_detail)
        grnd_qty[qty_diterima]
        grnd_qrus[qty_rusak]
        grnd_hrg[harga_satuan]
    end
    subgraph RTB["retur_pembelian"]
        direction TB
        rtb_pk[/kode_retur/]
        rtb_tgl[tgl_retur]
        rtb_grn(-.-kode_grn-.-)
        rtb_pem(-.-kode_pemasok-.-)
        rtb_alasan[alasan]
        rtb_stat[status]
        rtb_app(-.-approved_by-.-)
    end
    subgraph RTBD["retur_pembelian_detail"]
        direction TB
        rtbd_rtb(-.-kode_retur-.-)
        rtbd_ur[urut_detail]
        rtbd_grn(-.-kode_grn-.-)
        rtbd_urgrn(urut_grn_detail)
        rtbd_bar(-.-kode_barang-.-)
        rtbd_qty[qty_retur]
        rtbd_kond[kondisi]
        rtbd_off[nilai_offset]
    end
    subgraph PMT["ap_payment"]
        direction TB
        pmt_pk[/kode_pmt/]
        pmt_tgl[tgl_bayar]
        pmt_pem(-.-kode_pemasok-.-)
        pmt_tot[total_dibayar]
        pmt_met[metode]
        pmt_mu(-.-kode_mata_uang-.-)
        pmt_krs[kurs_terpakai]
        pmt_qty[qty_asli]
        pmt_stat[status]
        pmt_paid(-.-paid_by-.-)
        pmt_ver(-.-verified_by-.-)
    end
    subgraph PMTD["ap_payment_detail"]
        direction TB
        pmtd_pmt(-.-kode_pmt-.-)
        pmtd_ur[urut_detail]
        pmtd_po(-.-kode_po-.-)
        pmtd_alloc[qty_alokasi]
    end

    R29{{29 kode_pemasok}}   R30{{30 kode_gudang}}   R31{{31 pembeli/approved_by}}
    R32{{32 kode_po}}        R33{{33 PO detail}}       R34{{34 penerimaan parsial}}
    R35{{35 gudang tujuan}}  R36{{36 penerima/verif}}
    R65{{65 sumber GRN}}     R66{{66 pemasok salinan}} R67{{67 approved_by}}
    R68{{68 GRN detail}}     R78{{78 kode_retur}}
    R72{{72 pemasok}}        R73{{73 mata_uang}}       R74{{74 paid/verif}}
    R75{{75 PO utang}}       R80{{80 kode_pmt}}

    pemasok --- R29 --- PO
    gudang --- R30 --- PO
    karyawan --- R31 --- PO
    PO --- R32 --- POD
    POD --- R33 --- GRND
    PO --- R34 --- GRN
    gudang --- R35 --- GRN
    karyawan --- R36 --- GRN
    GRN --- R65 --- RTB
    pemasok --- R66 --- RTB
    karyawan --- R67 --- RTB
    GRND --- R68 --- RTBD
    RTB --- R78 --- RTBD
    pemasok --- R72 --- PMT
    mata_uang --- R73 --- PMT
    karyawan --- R74 --- PMT
    PO --- R75 --- PMTD
    PMT --- R80 --- PMTD
```

**Tabel atribut — alur pembelian & utang**

| Tabel | Atribut | Tipe | Kunci | Keterangan |
|-------|---------|------|-------|------------|
| `purchase_order` | `kode_po` | VARCHAR(20) | PK | `PO-2026-00042` |
| | `tgl_po` | DATE | | Tanggal order |
| | `kode_pemasok` | CHAR(5) | FK | Wajib |
| | `kode_gudang` | CHAR(4) | FK | Gudang tujuan penerimaan |
| | `kode_pembeli` | CHAR(5) | FK | Pembuat (role `admin`/`finance`) |
| | `tgl_terima_janj` | DATE | | |
| | `total_po` | DECIMAL(15,2) | tersimpan | Σ detail saat disetujui |
| | `status` | ENUM | | `draft`/`menunggu_approval`/`disetujui`/`sebagian`/`selesai`/`batal` |
| | `approved_by` | CHAR(5) | FK | `finance`/`manajer`/`direktur` |
| | `tgl_disetujui` | DATETIME | | |
| | `catatan` | VARCHAR(200) | | |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |
| `purchase_order_detail` | `kode_po` | VARCHAR(20) | PK,FK | |
| | `urut_detail` | SMALLINT UNSIGNED | PK | 1..N |
| | `kode_barang` | CHAR(6) | FK | Wajib |
| | `kode_satuan` | CHAR(3) | FK | Satuan pembelian |
| | `qty_dipesan` | DECIMAL(12,3) | | Dalam satuan pembelian, > 0 |
| | `qty_basis` | DECIMAL(12,3) | tersimpan | Dalam satuan dasar stok |
| | `harga_satuan` | DECIMAL(15,2) | | Salinan harga beli |
| | `qty_terima` | DECIMAL(12,3) | tersimpan | Bertambah dari `grn` |
| | `qty_retur` | DECIMAL(12,3) | tersimpan | Dari `retur_pembelian` |
| | `total_detail` | DECIMAL(15,2) | tersimpan | `qty_dipesan × harga_satuan` |
| `grn` | `kode_grn` | VARCHAR(20) | PK | `GRN-2026-00022` |
| | `tgl_grn` | DATE | | Tanggal fisik penerimaan |
| | `kode_po` | VARCHAR(20) | FK | Wajib; satu PO → banyak GRN |
| | `kode_gudang` | CHAR(4) | FK | Wajib |
| | `kode_penerima` | CHAR(5) | FK | Pembuat (role `gudang`) |
| | `status` | ENUM | | `draft`/`diverifikasi`/`ditutup` |
| | `verified_by` | CHAR(5) | FK | Verifikator ≠ pembuat |
| | `tgl_verifikasi` | DATETIME | | |
| | `catatan` | VARCHAR(200) | | |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |
| `grn_detail` | `kode_grn` | VARCHAR(20) | PK,FK | |
| | `urut_detail` | SMALLINT UNSIGNED | PK | 1..N |
| | `kode_po` | VARCHAR(20) | FK | |
| | `urut_po_detail` | SMALLINT UNSIGNED | FK | Menunjuk `purchase_order_detail` |
| | `qty_diterima` | DECIMAL(12,3) | | > 0, satuan dasar |
| | `qty_rusak` | DECIMAL(12,3) | | Tidak masuk `on_hand` |
| | `harga_satuan` | DECIMAL(15,2) | | Salinan |
| | `keterangan` | VARCHAR(100) | | |
| `retur_pembelian` | `kode_retur` | VARCHAR(20) | PK | `RTB-2026-00006` |
| | `tgl_retur` | DATE | | |
| | `kode_grn` | VARCHAR(20) | FK | Wajib; sumber barang |
| | `kode_pemasok` | CHAR(5) | FK | Salinan GRN |
| | `alasan` | VARCHAR(200) | | Wajib diisi |
| | `status` | ENUM | | `draft`/`menunggu_approval`/`disetujui`/`diproses`/`batal` |
| | `approved_by` | CHAR(5) | FK | `spv` + `finance` (nilai klaim) |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |
| `retur_pembelian_detail` | `kode_retur` | VARCHAR(20) | PK,FK | |
| | `urut_detail` | SMALLINT UNSIGNED | PK | 1..N |
| | `kode_grn` | VARCHAR(20) | FK | |
| | `urut_grn_detail` | SMALLINT UNSIGNED | FK | Menunjuk `grn_detail` |
| | `kode_barang` | CHAR(6) | FK | Salinan |
| | `qty_retur` | DECIMAL(12,3) | | > 0, satuan dasar |
| | `kondisi` | ENUM | | `baik`/`rusak` |
| | `nilai_offset` | DECIMAL(15,2) | tersimpan | `qty_retur × harga_satuan` GRN |
| `ap_payment` | `kode_pmt` | VARCHAR(20) | PK | `PMT-2026-00031` |
| | `tgl_bayar` | DATE | | |
| | `kode_pemasok` | CHAR(5) | FK | Wajib |
| | `total_dibayar` | DECIMAL(15,2) | | Dalam IDR |
| | `metode` | ENUM | | `tunai`/`transfer`/`skonding`/`kredit_top` |
| | `kode_mata_uang` | CHAR(3) | FK | Opsional; pemasok valuta asing |
| | `kurs_terpakai` | DECIMAL(15,6) | | Dari `kurs` tanggal bayar |
| | `qty_asli` | DECIMAL(15,2) | | Nominal mata uang asli |
| | `status` | ENUM | | `draft`/`diverifikasi`/`ditolak` |
| | `paid_by` | CHAR(5) | FK | Role `finance` |
| | `verified_by` | CHAR(5) | FK | ≠ `paid_by` |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |
| `ap_payment_detail` | `kode_pmt` | VARCHAR(20) | PK,FK | |
| | `urut_detail` | SMALLINT UNSIGNED | PK | 1..N |
| | `kode_po` | VARCHAR(20) | FK | Wajib |
| | `qty_alokasi` | DECIMAL(15,2) | | Dalam IDR, > 0 |

---

### 3.2 Alur Penjualan & Piutang (relasi 37–51, 61–64, 69–71, 77, 79)

```mermaid
flowchart TD
    subgraph SO["sales_order"]
        direction TB
        so_pk[/kode_so/]
        so_tgl[tgl_so]
        so_pl(-.-kode_pelanggan-.-)
        so_sl(-.-kode_sales-.-)
        so_tk[tgl_kirim_janj]
        so_tot[total_so]
        so_stat[status]
        so_app(-.-approved_by-.-)
        so_tglapp[tgl_disetujui]
    end
    subgraph SOD["sales_order_detail"]
        direction TB
        sod_so(-.-kode_so-.-)
        sod_ur[urut_detail]
        sod_bar(-.-kode_barang-.-)
        sod_sat(-.-kode_satuan-.-)
        sod_qty[qty_dipesan]
        sod_qbas[qty_basis]
        sod_hrg[harga_satuan]
        sod_disk[diskon_pct]
        sod_akhir[harga_akhir]
        sod_qtk[qty_terkirim]
        sod_qret[qty_retur]
        sod_tot[total_detail]
    end
    subgraph DO["delivery_order"]
        direction TB
        do_pk[/kode_do/]
        do_tgl[tgl_do]
        do_so(-.-kode_so-.-)
        do_pl(-.-kode_pelanggan-.-)
        do_gud(-.-kode_gudang-.-)
        do_kur(-.-kode_kurir-.-)
        do_stat[status]
        do_tglkir[tgl_dikirim]
    end
    subgraph DOD["delivery_order_detail"]
        direction TB
        dod_do(-.-kode_do-.-)
        dod_ur[urut_detail]
        dod_so(-.-kode_so-.-)
        dod_urso(urut_so_detail)
        dod_qty[qty_kirim]
        dod_qbas[qty_basis]
    end
    subgraph INV["sales_invoice"]
        direction TB
        inv_pk[/kode_inv/]
        inv_tgl[tgl_inv]
        inv_pl(-.-kode_pelanggan-.-)
        inv_fp[kode_faktur_pajak]
        inv_tot[total_inv]
        inv_bayar[total_dibayar]
        inv_ret[total_retur]
        inv_stat[status]
        inv_iss(-.-issued_by-.-)
        inv_tglter[tgl_terbit]
    end
    subgraph INVD["sales_invoice_detail"]
        direction TB
        invd_inv(-.-kode_inv-.-)
        invd_ur[urut_detail]
        invd_do(-.-kode_do-.-)
        invd_urso(urut_do_detail)
        invd_qty[qty]
        invd_akhir[harga_akhir]
        invd_tot[total_detail]
    end
    subgraph PMB["ar_payment"]
        direction TB
        pmb_pk[/kode_pmb/]
        pmb_tgl[tgl_bayar]
        pmb_pl(-.-kode_pelanggan-.-)
        pmb_tot[total_diterima]
        pmb_met[metode]
        pmb_ref[no_referensi]
        pmb_stat[status]
        pmb_rec(-.-recorded_by-.-)
        pmb_ver(-.-verified_by-.-)
    end
    subgraph PMBD["ar_payment_detail"]
        direction TB
        pmbd_pmb(-.-kode_pmb-.-)
        pmbd_ur[urut_detail]
        pmbd_inv(-.-kode_inv-.-)
        pmbd_alloc[qty_alokasi]
    end
    subgraph RP["retur_penjualan"]
        direction TB
        rp_pk[/kode_retur/]
        rp_tgl[tgl_retur]
        rp_do(-.-kode_do-.-)
        rp_pl(-.-kode_pelanggan-.-)
        rp_sl(-.-kode_sales-.-)
        rp_alasan[alasan]
        rp_stat[status]
        rp_app(-.-approved_by-.-)
    end
    subgraph RPD["retur_penjualan_detail"]
        direction BP
        rpd_rp(-.-kode_retur-.-)
        rpd_ur[urut_detail]
        rpd_do(-.-kode_do-.-)
        rpd_urso(urut_do_detail)
        rpd_bar(-.-kode_barang-.-)
        rpd_qty[qty_retur]
        rpd_qbas[qty_basis]
        rpd_kond[kondisi]
        rpd_gud(-.-kode_gudang_target-.-)
        rpd_off[nilai_offset]
    end

    R37{{37 kode_pelanggan}}  R38{{38 sales/approved_by}}
    R39{{39 kode_so}}         R40{{40 kode_barang}}   R41{{41 kode_satuan}}
    R42{{42 1 SO → banyak DO}} R43{{43 pelanggan salinan}} R44{{44 gudang sumber}}
    R45{{45 kurir}}           R46{{46 kode_do}}       R47{{47 SO detail}}
    R48{{48 kode_pelanggan}}  R49{{49 issued_by}}
    R50{{50 kode_inv}}        R51{{51 kode_do (maks 1×)}}
    R61{{61 sumber DO}}       R62{{62 pelanggan}}      R63{{63 sales/approved_by}}
    R64{{64 DO detail}}       R77{{77 kode_retur}}
    R69{{69 kode_pelanggan}}  R70{{70 recorded/verif}}
    R71{{71 INV alokasi}}     R79{{79 kode_pmb}}

    pelanggan --- R37 --- SO
    karyawan --- R38 --- SO
    SO --- R39 --- SOD
    barang --- R40 --- SOD
    satuan --- R41 --- SOD
    SO --- R42 --- DO
    pelanggan --- R43 --- DO
    gudang --- R44 --- DO
    karyawan --- R45 --- DO
    DO --- R46 --- DOD
    SOD --- R47 --- DOD
    pelanggan --- R48 --- INV
    karyawan --- R49 --- INV
    INV --- R50 --- INVD
    DOD --- R51 --- INVD
    DO --- R61 --- RP
    pelanggan --- R62 --- RP
    karyawan --- R63 --- RP
    DOD --- R64 --- RPD
    RP --- R77 --- RPD
    pelanggan --- R69 --- PMB
    karyawan --- R70 --- PMB
    INV --- R71 --- PMBD
    PMB --- R79 --- PMBD
```

**Tabel atribut — alur penjualan & piutang**

| Tabel | Atribut | Tipe | Kunci | Keterangan |
|-------|---------|------|-------|------------|
| `sales_order` | `kode_so` | VARCHAR(20) | PK | `SO-2026-01204` |
| | `tgl_so` | DATE | | Dasar pilih harga & janji kirim |
| | `kode_pelanggan` | CHAR(6) | FK | Wajib |
| | `kode_sales` | CHAR(5) | FK | Pembuat (role `sales`) |
| | `tgl_kirim_janj` | DATE | | |
| | `total_so` | DECIMAL(15,2) | tersimpan | Σ detail saat disetujui |
| | `status` | ENUM | | `draft`/`menunggu_approval`/`disetujui`/`sebagian`/`selesai`/`batal` |
| | `approved_by` | CHAR(5) | FK | `spv`/`manajer` |
| | `tgl_disetujui` | DATETIME | | |
| | `catatan` | VARCHAR(200) | | |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |
| `sales_order_detail` | `kode_so` | VARCHAR(20) | PK,FK | |
| | `urut_detail` | SMALLINT UNSIGNED | PK | 1..N |
| | `kode_barang` | CHAR(6) | FK | Wajib |
| | `kode_satuan` | CHAR(3) | FK | Satuan dagang |
| | `qty_dipesan` | DECIMAL(12,3) | | Dalam satuan dagang, > 0 |
| | `qty_basis` | DECIMAL(12,3) | tersimpan | Dalam satuan dasar |
| | `harga_satuan` | DECIMAL(15,2) | tersimpan | Salinan; rantai prioritas harga per `tgl_so` |
| | `diskon_pct` | DECIMAL(5,2) | | 0–100 |
| | `harga_akhir` | DECIMAL(15,2) | tersimpan | `harga_satuan × (1 − diskon/100)` |
| | `qty_terkirim` | DECIMAL(12,3) | tersimpan | Bertambah dari `delivery_order` |
| | `qty_retur` | DECIMAL(12,3) | tersimpan | Dari `retur_penjualan` |
| | `total_detail` | DECIMAL(15,2) | tersimpan | `qty_dipesan × harga_akhir` |
| `delivery_order` | `kode_do` | VARCHAR(20) | PK | `DO-2026-00088` |
| | `tgl_do` | DATE | | |
| | `kode_so` | VARCHAR(20) | FK | Wajib |
| | `kode_pelanggan` | CHAR(6) | FK | Salinan SO |
| | `kode_gudang` | CHAR(4) | FK | Wajib; gudang sumber |
| | `kode_kurir` | CHAR(5) | FK | Opsional |
| | `status` | ENUM | | `draft`/`diambil`/`dikirim`/`selesai`/`batal` |
| | `tgl_dikirim` | DATETIME | | Stempel fisik |
| | `catatan` | VARCHAR(200) | | |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |
| `delivery_order_detail` | `kode_do` | VARCHAR(20) | PK,FK | |
| | `urut_detail` | SMALLINT UNSIGNED | PK | 1..N |
| | `kode_so` | VARCHAR(20) | FK | |
| | `urut_so_detail` | SMALLINT UNSIGNED | FK | Menunjuk `sales_order_detail` |
| | `qty_kirim` | DECIMAL(12,3) | | Dalam satuan dagang, > 0 |
| | `qty_basis` | DECIMAL(12,3) | tersimpan | Dalam satuan dasar |
| `sales_invoice` | `kode_inv` | VARCHAR(20) | PK | `INV-2026-00055` |
| | `tgl_inv` | DATE | | Tanggal tagih; jatuh tempo = `tgl_inv + top` |
| | `kode_pelanggan` | CHAR(6) | FK | Wajib |
| | `kode_faktur_pajak` | VARCHAR(30) | | Boleh kosong |
| | `total_inv` | DECIMAL(15,2) | tersimpan | Σ detail |
| | `total_dibayar` | DECIMAL(15,2) | tersimpan | Bertambah dari `ar_payment` |
| | `total_retur` | DECIMAL(15,2) | tersimpan | Dari `retur_penjualan` |
| | `status` | ENUM | | `draft`/`diterbitkan`/`sebagian_dibayar`/`lunas`/`hapus_budi` |
| | `issued_by` | CHAR(5) | FK | Role `finance` |
| | `tgl_terbit` | DATETIME | | |
| | `catatan` | VARCHAR(200) | | Wajib bila `hapus_budi` |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |
| `sales_invoice_detail` | `kode_inv` | VARCHAR(20) | PK,FK | |
| | `urut_detail` | SMALLINT UNSIGNED | PK | 1..N |
| | `kode_do` | VARCHAR(20) | FK | |
| | `urut_do_detail` | SMALLINT UNSIGNED | FK | Menunjuk `delivery_order_detail` |
| | `qty` | DECIMAL(12,3) | | Salinan `qty_kirim` baris DO |
| | `harga_akhir` | DECIMAL(15,2) | | Salinan dari `sales_order_detail` |
| | `total_detail` | DECIMAL(15,2) | tersimpan | `qty × harga_akhir` |
| `ar_payment` | `kode_pmb` | VARCHAR(20) | PK | `PMB-2026-00042` |
| | `tgl_bayar` | DATE | | |
| | `kode_pelanggan` | CHAR(6) | FK | Wajib |
| | `total_diterima` | DECIMAL(15,2) | | > 0 |
| | `metode` | ENUM | | `tunai`/`transfer`/`cek`/`rekonsiliasi` |
| | `no_referensi` | VARCHAR(50) | | Nomor transfer/cek |
| | `status` | ENUM | | `draft`/`diverifikasi`/`ditolak` |
| | `recorded_by` | CHAR(5) | FK | Role `finance` |
| | `verified_by` | CHAR(5) | FK | ≠ `recorded_by` |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |
| `ar_payment_detail` | `kode_pmb` | VARCHAR(20) | PK,FK | |
| | `urut_detail` | SMALLINT UNSIGNED | PK | 1..N |
| | `kode_inv` | VARCHAR(20) | FK | Wajib |
| | `qty_alokasi` | DECIMAL(15,2) | | > 0 |
| `retur_penjualan` | `kode_retur` | VARCHAR(20) | PK | `RP-2026-00011` |
| | `tgl_retur` | DATE | | |
| | `kode_do` | VARCHAR(20) | FK | Wajib; sumber barang kembali |
| | `kode_pelanggan` | CHAR(6) | FK | Salinan DO |
| | `kode_sales` | CHAR(5) | FK | Pengaju |
| | `alasan` | VARCHAR(200) | | Wajib diisi |
| | `status` | ENUM | | `draft`/`menunggu_approval`/`disetujui`/`diproses`/`batal` |
| | `approved_by` | CHAR(5) | FK | Role `spv` |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |
| `retur_penjualan_detail` | `kode_retur` | VARCHAR(20) | PK,FK | |
| | `urut_detail` | SMALLINT UNSIGNED | PK | 1..N |
| | `kode_do` | VARCHAR(20) | FK | |
| | `urut_do_detail` | SMALLINT UNSIGNED | FK | Menunjuk `delivery_order_detail` |
| | `kode_barang` | CHAR(6) | FK | Salinan |
| | `qty_retur` | DECIMAL(12,3) | | > 0, satuan dagang |
| | `qty_basis` | DECIMAL(12,3) | tersimpan | Dalam satuan dasar |
| | `kondisi` | ENUM | | `baik`/`rusak` |
| | `kode_gudang_target` | CHAR(4) | FK | Bawaan `G001`; `RJ1` bila rusak |
| | `nilai_offset` | DECIMAL(15,2) | tersimpan | `qty_retur × harga_akhir` baris SO |

---

### 3.3 Stok Internal & Jurnal (relasi 52–60, 76 + polimorfik)

```mermaid
flowchart TD
    subgraph TRF["stock_transfer"]
        direction TB
        trf_pk[/kode_transfer/]
        trf_tgl[tgl_transfer]
        trf_asal(-.-kode_gudang_asal-.-)
        trf_tuj(-.-kode_gudang_tujuan-.-)
        trf_pj(-.-kode_penanggung-.-)
        trf_stat[status]
        trf_app(-.-approved_by-.-)
        trf_tglkir[tgl_dikirim]
        trf_tglter[tgl_diterima]
    end
    subgraph TRFD["stock_transfer_detail"]
        direction TB
        trfd_trf(-.-kode_transfer-.-)
        trfd_ur[urut_detail]
        trfd_bar(-.-kode_barang-.-)
        trfd_sat(-.-kode_satuan-.-)
        trfd_qty[qty]
        trfd_qbas[qty_basis]
    end
    subgraph OPN["stock_opname"]
        direction TB
        opn_pk[/kode_opname/]
        opn_tgl[tgl_opname]
        opn_gud(-.-kode_gudang-.-)
        opn_hit(-.-kode_penghitung-.-)
        opn_stat[status]
        opn_app(-.-approved_by-.-)
        opn_tglter[tgl_ditutup]
    end
    subgraph OPND["stock_opname_detail"]
        direction TB
        opnd_opn(-.-kode_opname-.-)
        opnd_ur[urut_detail]
        opnd_bar(-.-kode_barang-.-)
        opnd_tercatat[qty_tercatat]
        opnd_fisik[qty_fisik]
        opnd_selisih[selisih]
        opnd_alasan[alasan]
    end
    subgraph JR["jurnal_umum"]
        direction TB
        jr_kj(/-kode_jurnal-/)
        jr_ur(/-urut_baris-/)
        jr_tgl[tgl_jurnal]
        jr_tipe[tipe]
        jr_desc[deskripsi]
        jr_deb(akun_debit)
        jr_kred(akun_kredit)
        jr_jum[jumlah]
        jr_src[sumber_dokumen]
        jr_rec(-.-recorded_by-.-)
    end

    R52a{{52a kode_gudang_asal}} R52b{{52b kode_gudang_tujuan}} R53{{53 penanggung/approved_by}}
    R54{{54 kode_transfer}} R55{{55 kode_barang}} R56{{56 kode_satuan}}
    R57{{57 kode_gudang}} R58{{58 penghitung/approved_by}} R59{{59 kode_opname}}
    R60{{60 kode_barang}} R76{{76 recorded_by}}

    gudang --- R52a --- TRF
    gudang --- R52b --- TRF
    karyawan --- R53 --- TRF
    TRF --- R54 --- TRFD
    barang --- R55 --- TRFD
    satuan --- R56 --- TRFD
    gudang --- R57 --- OPN
    karyawan --- R58 --- OPN
    OPN --- R59 --- OPND
    barang --- R60 --- OPND
    karyawan --- R76 --- JR
    OPN -.-> JR
    INV -.-> JR
    PMT -.-> JR
```

**Tabel atribut — stok internal & jurnal**

| Tabel | Atribut | Tipe | Kunci | Keterangan |
|-------|---------|------|-------|------------|
| `stock_transfer` | `kode_transfer` | VARCHAR(20) | PK | `TRF-2026-00003` |
| | `tgl_transfer` | DATE | | Rencana |
| | `kode_gudang_asal` | CHAR(4) | FK | Wajib; tipe `pusat`/`cabang` |
| | `kode_gudang_tujuan` | CHAR(4) | FK | Wajib; `asal ≠ tujuan` |
| | `kode_penanggung` | CHAR(5) | FK | Pembuat (role `gudang`) |
| | `status` | ENUM | | `draft`/`berjalan`/`diterima`/`batal` |
| | `approved_by` | CHAR(5) | FK | Role `spv` |
| | `tgl_dikirim` / `tgl_diterima` | DATETIME | | Stempel |
| | `catatan` | VARCHAR(200) | | |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |
| `stock_transfer_detail` | `kode_transfer` | VARCHAR(20) | PK,FK | |
| | `urut_detail` | SMALLINT UNSIGNED | PK | 1..N |
| | `kode_barang` | CHAR(6) | FK | Wajib |
| | `kode_satuan` | CHAR(3) | FK | |
| | `qty` | DECIMAL(12,3) | | Dalam satuan dagang, > 0 |
| | `qty_basis` | DECIMAL(12,3) | tersimpan | Dalam satuan dasar |
| `stock_opname` | `kode_opname` | VARCHAR(20) | PK | `OPN-2026-00007` |
| | `tgl_opname` | DATE | | |
| | `kode_gudang` | CHAR(4) | FK | Wajib |
| | `kode_penghitung` | CHAR(5) | FK | Pembuat (role `gudang`) |
| | `status` | ENUM | | `direncanakan`/`sedang_dihitung`/`dicatat`/`ditutup` |
| | `approved_by` | CHAR(5) | FK | Role `spv`, ≠ penghitung |
| | `tgl_ditutup` | DATETIME | | |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |
| `stock_opname_detail` | `kode_opname` | VARCHAR(20) | PK,FK | |
| | `urut_detail` | SMALLINT UNSIGNED | PK | 1..N |
| | `kode_barang` | CHAR(6) | FK | Wajib |
| | `qty_tercatat` | DECIMAL(12,3) | tersimpan | `stok.qty_on_hand` saat dihitung |
| | `qty_fisik` | DECIMAL(12,3) | | Hitungan fisik |
| | `selisih` | DECIMAL(12,3) | tersimpan | `qty_fisik − qty_tercatat` |
| | `alasan` | VARCHAR(100) | | Wajib bila `selisih ≠ 0` |
| `jurnal_umum` | `kode_jurnal` | VARCHAR(20) | PK | `JR-2026-00112` |
| | `urut_baris` | SMALLINT UNSIGNED | PK | 1..N |
| | `tgl_jurnal` | DATE | | |
| | `deskripsi` | VARCHAR(200) | | |
| | `tipe` | ENUM | | `manual`/`sistem` |
| | `akun_debit` | VARCHAR(20) | | Salah satu harus terisi per baris |
| | `akun_kredit` | VARCHAR(20) | | Salah satu harus terisi per baris |
| | `jumlah` | DECIMAL(15,2) | | > 0 |
| | `sumber_dokumen` | VARCHAR(40) | | Polimorfik: `OPN-…`/`INV-…`/`PMT-…` |
| | `recorded_by` | CHAR(5) | FK | Role `finance`/`admin` |
| | `tgl_dibuat`/`tgl_diubah` | DATETIME | otomatis | Jejak audit |

> `jurnal_umum` adalah satu tabel (12 dokumen, 23 tabel total): "detail"-nya adalah barisnya sendiri via `urut_baris`.

### Catatan pembacaan (transaksi)

- **Efek ke `stok`** tidak digambar sebagai relasi kunci asing — itu mutasi aplikasi pada baris `stok` (kunci gabungan `kode_barang` + `kode_gudang`), bukan kunci asing. Daftar peristiwanya di `spect.md` §4.0 (matriks efek).
- **Kardinalitas `o{` = boleh nol:** sebuah PO boleh belum punya GRN, sebuah GRN boleh tidak punya retur — sisi "banyak" pada dokumen turunan memakai `o{` (zero-or-many).
- **`gudang` dua arah di `stock_transfer`** (52a/52b): satu entitas master, dua kolom kunci asing; aturannya `asal ≠ tujuan` (aplikasi).
- **Sisi piutang/utang:** `ar_payment_detail` hanya menunjuk INV (bukan pelanggan); `ap_payment_detail` hanya menunjuk PO — alokasi per dokumen, bukan per pihak.
- **Jumlah:** 52 baris daftar transaksi (relasi 29–80; baris 52 mencakup dua kolom `kode_gudang_asal`/`kode_gudang_tujuan`) + 3 rujukan polimorfik `jurnal_umum.sumber_dokumen` (divalidasi aplikasi, `spect.md` §5).

---

## Ringkasan ERD

| Aspek | Nilai |
|-------|-------|
| Tabel master | 16 tabel |
| Dokumen transaksi | 12 dokumen, 23 tabel (11 header + detail + 1 `jurnal_umum`) |
| Total tabel | 39 |
| Relasi master | 28 (26 fisik + 2 polimorfik) |
| Relasi transaksi | 52 baris daftar (29–80) |
| Total relasi | 80 |
| Notasi | Chen (persegi panjang = entitas, elips = atribut, diamond = relasi, `1`/`N` di sisi garis) |