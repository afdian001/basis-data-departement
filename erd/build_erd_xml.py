#!/usr/bin/env python3
"""Generator diagram Chen notasi draw.io (XML) untuk ERD basis data distributor.

Data dari erd.md (tabel atribut) & spect.md s.5 (80 relasi).
Notasi Chen yang disepakati:
  - persegi (border tebal)      = entitas
  - elips                       = atribut; garis bawah = PK; putus = FK;
                                   miring = generated / polimorfik / audit
  - belah ketupat (rhombus)    = relasi, label "nomor . kolom FK"
  - kardinalitas 1 / N / 0..N  di sisi entitas
  - garis & belah ketupat PUTUS = relasi polimorfik (divalidasi aplikasi)
  - box putus = entitas stub (skema lengkap di ERD 2)

Jalankan:  python3 build_erd_xml.py          # buat semua .drawio
          python3 build_erd_xml.py --qa      # hanya laporkan tabrakan garis
"""
import html
import math
import os

COLW = 470
ROWH = 680
BOX_H = 44
BOX_BASE = 486
ELL_H = 26
ELL_PITCH = 34
ELL_GAP_TOP = 14


def A(name, flag=""):
    return [name, flag]


def PK(name):
    """Stub: hanya PK sebagai atribut."""
    return [A(ATTRS[name][0][0], "pk")]


ATTRS = {
    "departemen": [A("kode_departemen", "pk"), A("nama_departemen", "uk")],
    "kota": [A("kode_kota", "pk"), A("nama_kota"), A("kode_provinsi"), A("status")],
    "pemasok": [A("kode_pemasok", "pk"), A("nama_pemasok", "uk"),
                A("kode_kota", "fk"), A("top_default"), A("status")],
    "karyawan": [A("kode_karyawan", "pk"), A("nama_karyawan"), A("role"),
                 A("kode_departemen", "fk"), A("kode_atasan", "fk"), A("kode_kota", "fk")],
    "barang": [A("kode_barang", "pk"), A("nama_barang"), A("kode_barkode", "uk"),
               A("kode_kategori", "fk"), A("kode_satuan_base", "fk"),
               A("kode_pemasok", "fk"), A("kode_tujuan", "fk"),
               A("harga_beli_avg"), A("status")],
    "pelanggan": [A("kode_pelanggan", "pk"), A("nama_pelanggan", "uk"),
                  A("kode_kota", "fk"), A("kode_sales", "fk"), A("kode_spv", "fk"),
                  A("limit_kredit"), A("tipe_pelanggan"), A("status")],
    "mata_uang": [A("kode_mata_uang", "pk"), A("nama_mata_uang"), A("is_base"), A("status")],
    "satuan": [A("kode_satuan", "pk"), A("nama_satuan"), A("tipe")],
    "kategori_barang": [A("kode_kategori", "pk"), A("nama_kategori"),
                        A("parent_kode", "fk"), A("level"), A("status")],
    "gudang": [A("kode_gudang", "pk"), A("nama_gudang"), A("tipe_gudang"),
               A("kode_kota", "fk"), A("penanggung_jawab", "fk"), A("status")],
    "stok": [A("kode_barang", "pkfk"), A("kode_gudang", "pkfk"), A("qty_on_hand"),
             A("qty_allocated"), A("qty_available", "gen"), A("qty_min"), A("qty_max")],
    "konversi_satuan": [A("kode_barang", "pkfk"), A("dari_satuan", "pkfk"),
                       A("ke_satuan", "pkfk"), A("faktor"), A("is_default")],
    "harga_jual": [A("kode_barang", "pkfk"), A("kode_satuan", "pkfk"),
                   A("berlaku_mulai", "pk"), A("tipe_harga", "pk"),
                   A("harga"), A("berlaku_sampai")],
    "pricelist_pelanggan": [A("kode_pelanggan", "pkfk"), A("kode_barang", "pkfk"),
                            A("kode_satuan", "pkfk"), A("berlaku_mulai", "pk"),
                            A("harga_khusus"), A("kode_sales", "fk")],
    "kurs": [A("kode_mata_uang", "pkfk"), A("tgl_berlaku", "pk"), A("kurs_beli"),
             A("kurs_jual"), A("kurs_tengah", "gen"), A("sumber")],
    "kontak": [A("kode_kontak", "pk"), A("tipe_entitas"), A("kode_entitas", "poly"),
               A("nama_kontak"), A("is_pic_utama"), A("is_pic_kirim"),
               A("is_pic_tagih"), A("status")],
    "purchase_order": [A("kode_po", "pk"), A("tgl_po"), A("kode_pemasok", "fk"),
                      A("kode_gudang", "fk"), A("kode_pembeli", "fk"),
                      A("tgl_terima_janj"), A("total_po"), A("status"),
                      A("approved_by", "fk"), A("tgl_disetujui"), A("catatan"),
                      A("tgl_dibuat / tgl_diubah", "audit")],
    "purchase_order_detail": [A("kode_po", "pkfk"), A("urut_detail", "pk"),
                              A("kode_barang", "fk"), A("kode_satuan", "fk"),
                              A("qty_dipesan"), A("qty_basis"), A("harga_satuan"),
                              A("qty_terima"), A("qty_retur"), A("total_detail")],
    "grn": [A("kode_grn", "pk"), A("tgl_grn"), A("kode_po", "fk"),
            A("kode_gudang", "fk"), A("kode_penerima", "fk"), A("status"),
            A("verified_by", "fk"), A("tgl_verifikasi"), A("catatan"),
            A("tgl_dibuat / tgl_diubah", "audit")],
    "grn_detail": [A("kode_grn", "pkfk"), A("urut_detail", "pk"), A("kode_po", "fk"),
                   A("urut_po_detail", "fk"), A("qty_diterima"), A("qty_rusak"),
                   A("harga_satuan"), A("keterangan")],
    "retur_pembelian": [A("kode_retur", "pk"), A("tgl_retur"), A("kode_grn", "fk"),
                        A("kode_pemasok", "fk"), A("alasan"), A("status"),
                        A("approved_by", "fk"), A("tgl_dibuat / tgl_diubah", "audit")],
    "retur_pembelian_detail": [A("kode_retur", "pkfk"), A("urut_detail", "pk"),
                               A("kode_grn", "fk"), A("urut_grn_detail", "fk"),
                               A("kode_barang", "fk"), A("qty_retur"), A("kondisi"),
                               A("nilai_offset")],
    "ap_payment": [A("kode_pmt", "pk"), A("tgl_bayar"), A("kode_pemasok", "fk"),
                   A("total_dibayar"), A("metode"), A("kode_mata_uang", "fk"),
                   A("kurs_terpakai"), A("qty_asli"), A("status"),
                   A("paid_by", "fk"), A("verified_by", "fk"),
                   A("tgl_dibuat / tgl_diubah", "audit")],
    "ap_payment_detail": [A("kode_pmt", "pkfk"), A("urut_detail", "pk"),
                          A("kode_po", "fk"), A("qty_alokasi")],
    "sales_order": [A("kode_so", "pk"), A("tgl_so"), A("kode_pelanggan", "fk"),
                    A("kode_sales", "fk"), A("tgl_kirim_janj"), A("total_so"),
                    A("status"), A("approved_by", "fk"), A("tgl_disetujui"),
                    A("catatan"), A("tgl_dibuat / tgl_diubah", "audit")],
    "sales_order_detail": [A("kode_so", "pkfk"), A("urut_detail", "pk"),
                           A("kode_barang", "fk"), A("kode_satuan", "fk"),
                           A("qty_dipesan"), A("qty_basis"), A("harga_satuan"),
                           A("diskon_pct"), A("harga_akhir"), A("qty_terkirim"),
                           A("qty_retur"), A("total_detail")],
    "delivery_order": [A("kode_do", "pk"), A("tgl_do"), A("kode_so", "fk"),
                       A("kode_pelanggan", "fk"), A("kode_gudang", "fk"),
                       A("kode_kurir", "fk"), A("status"), A("tgl_dikirim"),
                       A("catatan"), A("tgl_dibuat / tgl_diubah", "audit")],
    "delivery_order_detail": [A("kode_do", "pkfk"), A("urut_detail", "pk"),
                              A("kode_so", "fk"), A("urut_so_detail", "fk"),
                              A("qty_kirim"), A("qty_basis")],
    "sales_invoice": [A("kode_inv", "pk"), A("tgl_inv"), A("kode_pelanggan", "fk"),
                      A("kode_faktur_pajak"), A("total_inv"), A("total_dibayar"),
                      A("total_retur"), A("status"), A("issued_by", "fk"),
                      A("tgl_terbit"), A("catatan"), A("tgl_dibuat / tgl_diubah", "audit")],
    "sales_invoice_detail": [A("kode_inv", "pkfk"), A("urut_detail", "pk"),
                             A("kode_do", "fk"), A("urut_do_detail", "fk"),
                             A("qty"), A("harga_akhir"), A("total_detail")],
    "ar_payment": [A("kode_pmb", "pk"), A("tgl_bayar"), A("kode_pelanggan", "fk"),
                   A("total_diterima"), A("metode"), A("no_referensi"), A("status"),
                   A("recorded_by", "fk"), A("verified_by", "fk"),
                   A("tgl_dibuat / tgl_diubah", "audit")],
    "ar_payment_detail": [A("kode_pmb", "pkfk"), A("urut_detail", "pk"),
                          A("kode_inv", "fk"), A("qty_alokasi")],
    "retur_penjualan": [A("kode_retur", "pk"), A("tgl_retur"), A("kode_do", "fk"),
                        A("kode_pelanggan", "fk"), A("kode_sales", "fk"),
                        A("alasan"), A("status"), A("approved_by", "fk"),
                        A("tgl_dibuat / tgl_diubah", "audit")],
    "retur_penjualan_detail": [A("kode_retur", "pkfk"), A("urut_detail", "pk"),
                               A("kode_do", "fk"), A("urut_do_detail", "fk"),
                               A("kode_barang", "fk"), A("qty_retur"), A("qty_basis"),
                               A("kondisi"), A("kode_gudang_target", "fk"),
                               A("nilai_offset")],
    "stock_transfer": [A("kode_transfer", "pk"), A("tgl_transfer"),
                       A("kode_gudang_asal", "fk"), A("kode_gudang_tujuan", "fk"),
                       A("kode_penanggung", "fk"), A("status"),
                       A("approved_by", "fk"), A("tgl_dikirim"), A("tgl_diterima"),
                       A("catatan"), A("tgl_dibuat / tgl_diubah", "audit")],
    "stock_transfer_detail": [A("kode_transfer", "pkfk"), A("urut_detail", "pk"),
                              A("kode_barang", "fk"), A("kode_satuan", "fk"),
                              A("qty"), A("qty_basis")],
    "stock_opname": [A("kode_opname", "pk"), A("tgl_opname"), A("kode_gudang", "fk"),
                     A("kode_penghitung", "fk"), A("status"), A("approved_by", "fk"),
                     A("tgl_ditutup"), A("tgl_dibuat / tgl_diubah", "audit")],
    "stock_opname_detail": [A("kode_opname", "pkfk"), A("urut_detail", "pk"),
                            A("kode_barang", "fk"), A("qty_tercatat"),
                            A("qty_fisik"), A("selisih"), A("alasan")],
    "jurnal_umum": [A("kode_jurnal", "pk"), A("urut_baris", "pk"), A("tgl_jurnal"),
                    A("deskripsi"), A("tipe"), A("akun_debit"), A("akun_kredit"),
                    A("jumlah"), A("sumber_dokumen", "poly"), A("recorded_by", "fk"),
                    A("tgl_dibuat / tgl_diubah", "audit")],
}

def R(n, a, b, lbl, ca="1", cb="N", dashed=False, par=0, via=None, loop=None, t=0.5):
    return dict(n=n, a=a, b=b, lbl=lbl, ca=ca, cb=cb, dashed=dashed, par=par,
                via=via, loop=loop, t=t)

# ---------------------------------------------------------------- data
D1 = dict(
    file="erd_1_entitas_inti.drawio",
    page="ERD 1 - Entitas Inti",
    title="ERD Chen - 5 entitas inti distributor (departemen, kota, pemasok, karyawan, "
          "barang) + pelanggan; gudang digambar sebagai stub",
    slots={"departemen": (0, 0), "kota": (1, 0), "gudang": (2, 0),
           "pemasok": (0, 1), "karyawan": (1, 1), "pelanggan": (2, 1),
           "barang": (1, 2)},
    stubs=["gudang"],
    rels=[
        R(1, "departemen", "karyawan", "kode_departemen", t=0.3),
        R(2, "karyawan", "karyawan", "kode_atasan (merujuk diri)", "1", "0..N",
          loop=(0, 172)),
        R(3, "kota", "pemasok", "kode_kota", t=0.7),
        R(4, "kota", "pelanggan", "kode_kota"),
        R(5, "kota", "gudang", "kode_kota", "1", "0..N"),
        R(6, "kota", "karyawan", "kode_kota", "1", "0..N"),
        R(7, "pemasok", "barang", "kode_pemasok"),
        R(8, "pelanggan", "barang", "kode_tujuan (tujuan bawaan)", "1", "0..N"),
        R(9, "karyawan", "pelanggan", "kode_sales", "1", "0..N", par=-1),
        R(10, "karyawan", "pelanggan", "kode_spv", "1", "0..N", par=1),
    ],
    footnote="Gudang = entitas stub (skema lengkap di ERD 2). Relasi 9 & 10 berbagi pasangan "
             "entitas - dua kolom FK berbeda di pelanggan (kode_sales & kode_spv).",
)

D2 = dict(
    file="erd_2_master_penuh.drawio",
    page="ERD 2 - Master Penuh",
    title="ERD Chen - 16 tabel master, 28 relasi (relasi 1-28, spect.md s.5)",
    slots={"kota": (0, 0), "departemen": (1, 0), "kategori_barang": (2, 0),
           "mata_uang": (3, 0), "kontak": (4, 0),
           "pemasok": (0, 1), "karyawan": (1, 1), "barang": (2, 1),
           "gudang": (3, 1), "kurs": (4, 1),
           "satuan": (0, 2), "konversi_satuan": (1, 2), "harga_jual": (2, 2),
           "stok": (3, 2), "pelanggan": (4, 2),
           "pricelist_pelanggan": (1, 3)},
    stubs=[],
    rels=[
        R(1, "departemen", "karyawan", "kode_departemen"),
        R(2, "karyawan", "karyawan", "kode_atasan (merujuk diri)", "1", "0..N",
          loop=(195, 172)),
        R(3, "kota", "pemasok", "kode_kota"),
        R(4, "kota", "pelanggan", "kode_kota"),
        R(5, "kota", "gudang", "kode_kota", "1", "0..N"),
        R(6, "kota", "karyawan", "kode_kota", "1", "0..N"),
        R(7, "pemasok", "barang", "kode_pemasok"),
        R(8, "pelanggan", "barang", "kode_tujuan (tujuan bawaan)", "1", "0..N"),
        R(9, "karyawan", "pelanggan", "kode_sales", "1", "0..N", par=-1),
        R(10, "karyawan", "pelanggan", "kode_spv", "1", "0..N", par=1),
        R(11, "karyawan", "gudang", "penanggung_jawab", "1", "0..N"),
        R(12, "kategori_barang", "kategori_barang",
          "parent_kode (pohon kategori)", "1", "0..N", loop=(0, -210)),
        R(13, "kategori_barang", "barang", "kode_kategori"),
        R(14, "satuan", "barang", "kode_satuan_base"),
        R(15, "satuan", "konversi_satuan", "dari_satuan", par=-1),
        R(16, "satuan", "konversi_satuan", "ke_satuan", par=1),
        R(17, "barang", "konversi_satuan", "kode_barang"),
        R(18, "satuan", "harga_jual", "kode_satuan"),
        R(19, "barang", "harga_jual", "kode_barang"),
        R(20, "pelanggan", "pricelist_pelanggan", "kode_pelanggan"),
        R(21, "barang", "pricelist_pelanggan", "kode_barang"),
        R(22, "satuan", "pricelist_pelanggan", "kode_satuan"),
        R(23, "karyawan", "pricelist_pelanggan", "kode_sales (pengesah)"),
        R(24, "barang", "stok", "kode_barang"),
        R(25, "gudang", "stok", "kode_gudang"),
        R(26, "pelanggan", "kontak", "tipe_entitas + kode_entitas (polimorfik)",
          "1", "0..N", dashed=True),
        R(27, "pemasok", "kontak", "tipe_entitas + kode_entitas (polimorfik)",
          "1", "0..N", dashed=True),
        R(28, "mata_uang", "kurs", "kode_mata_uang"),
    ],
    footnote="Relasi putus-putus (26-27) = rujukan logis polimorfik, tanpa FK fisika MySQL, "
             "divalidasi di lapisan aplikasi (spect.md s.3.16). Kolom miring = generated column. "
             "Relasi 9/10 & 15/16 berbagi pasangan entitas (dua kolom FK berbeda).",
)

D3A = dict(
    file="erd_3a_alur_pembelian_utang.drawio",
    page="ERD 3a - Pembelian & Utang",
    title="ERD Chen - alur pembelian & utang: PO, POD, GRN, GRND, RTB, RTBD, PMT, PMTD "
          "(relasi 29-36, 65-68, 72-75, 78, 80)",
    slots={"pemasok": (0, 0), "gudang": (0, 1), "karyawan": (0, 2),
           "barang": (0, 3), "satuan": (0, 4), "mata_uang": (0, 5),
           "purchase_order": (1, 0), "grn": (2, 0),
           "purchase_order_detail": (1, 1), "grn_detail": (2, 1),
           "retur_pembelian": (2, 2), "ap_payment": (3, 2),
           "retur_pembelian_detail": (2, 3), "ap_payment_detail": (3, 3)},
    stubs=["pemasok", "gudang", "karyawan", "barang", "satuan", "mata_uang"],
    rels=[
        R(29, "pemasok", "purchase_order", "kode_pemasok"),
        R(30, "gudang", "purchase_order", "kode_gudang"),
        R(31, "karyawan", "purchase_order", "pembeli / approved_by"),
        R(32, "purchase_order", "purchase_order_detail", "detail dokumen"),
        R(33, "purchase_order_detail", "grn_detail",
          "kode_po + urut_po_detail", "1", "0..N"),
        R(34, "purchase_order", "grn", "kode_po (penerimaan parsial)", "1", "0..N"),
        R(35, "gudang", "grn", "kode_gudang"),
        R(36, "karyawan", "grn", "penerima / verifikator"),
        R(65, "grn", "retur_pembelian", "kode_grn (sumber barang)", "1", "0..N"),
        R(66, "pemasok", "retur_pembelian", "kode_pemasok (salinan GRN)"),
        R(67, "karyawan", "retur_pembelian", "approved_by (spv + finance)"),
        R(68, "grn_detail", "retur_pembelian_detail",
          "kode_grn + urut_grn_detail", "1", "0..N"),
        R(78, "retur_pembelian", "retur_pembelian_detail", "detail dokumen"),
        R(72, "pemasok", "ap_payment", "kode_pemasok"),
        R(73, "mata_uang", "ap_payment", "kode_mata_uang (opsional)", "1", "0..N"),
        R(74, "karyawan", "ap_payment", "pelunasan / verifikator"),
        R(75, "purchase_order", "ap_payment_detail",
          "kode_po (alokasi utang)", "1", "0..N"),
        R(80, "ap_payment", "ap_payment_detail", "detail dokumen"),
    ],
    footnote="Master (kolom kiri) = stub entitas + PK; skema lengkap di ERD 2. "
             "Kolom audit tgl_dibuat/tgl_diubah digabung jadi satu atribut.",
)

D3B = dict(
    file="erd_3b_alur_penjualan_piutang.drawio",
    page="ERD 3b - Penjualan & Piutang",
    title="ERD Chen - alur penjualan & piutang: SO, SOD, DO, DOD, INV, INVD, PMB, PMBD, "
          "RP, RPD (relasi 37-51, 61-64, 69-71, 77, 79)",
    slots={"pelanggan": (0, 0), "karyawan": (0, 1), "gudang": (0, 2),
           "barang": (0, 3), "satuan": (0, 4),
           "sales_order": (1, 0), "delivery_order": (2, 0), "sales_invoice": (3, 0),
           "retur_penjualan": (4, 0),
           "sales_order_detail": (1, 1), "delivery_order_detail": (2, 1),
           "sales_invoice_detail": (3, 1), "retur_penjualan_detail": (4, 1),
           "ar_payment": (3, 2), "ar_payment_detail": (3, 3)},
    stubs=["pelanggan", "karyawan", "gudang", "barang", "satuan"],
    rels=[
        R(37, "pelanggan", "sales_order", "kode_pelanggan"),
        R(38, "karyawan", "sales_order", "sales / approved_by"),
        R(39, "sales_order", "sales_order_detail", "detail dokumen"),
        R(40, "barang", "sales_order_detail", "kode_barang"),
        R(41, "satuan", "sales_order_detail", "kode_satuan"),
        R(42, "sales_order", "delivery_order", "kode_so (1 SO, banyak DO)"),
        R(43, "pelanggan", "delivery_order", "kode_pelanggan (salinan SO)"),
        R(44, "gudang", "delivery_order", "kode_gudang (gudang sumber)"),
        R(45, "karyawan", "delivery_order", "kode_kurir (opsional)", "1", "0..N"),
        R(46, "delivery_order", "delivery_order_detail", "detail dokumen"),
        R(47, "sales_order_detail", "delivery_order_detail",
          "kode_so + urut_so_detail", "1", "0..N"),
        R(48, "pelanggan", "sales_invoice", "kode_pelanggan"),
        R(49, "karyawan", "sales_invoice", "issued_by (finance)"),
        R(50, "sales_invoice", "sales_invoice_detail", "detail dokumen"),
        R(51, "delivery_order_detail", "sales_invoice_detail",
          "kode_do + urut_do_detail (maks 1x)", "1", "0..1"),
        R(61, "delivery_order", "retur_penjualan", "kode_do (sumber barang)", "1", "0..N"),
        R(62, "pelanggan", "retur_penjualan", "kode_pelanggan (salinan DO)"),
        R(63, "karyawan", "retur_penjualan", "sales / approved_by"),
        R(64, "delivery_order_detail", "retur_penjualan_detail",
          "kode_do + urut_do_detail", "1", "0..N"),
        R(77, "retur_penjualan", "retur_penjualan_detail", "detail dokumen"),
        R(69, "pelanggan", "ar_payment", "kode_pelanggan"),
        R(70, "karyawan", "ar_payment", "pencatat / verifikator"),
        R(71, "sales_invoice", "ar_payment_detail",
          "kode_inv (alokasi piutang)", "1", "0..N"),
        R(79, "ar_payment", "ar_payment_detail", "detail dokumen"),
    ],
    footnote="Master = stub entitas + PK. Salinan SO/DO (relasi 43, 62) dicek di lapisan "
             "aplikasi, bukan FK fisik antar dokumen. 'maks 1x' = relasi 51 kardinalitas 0..1.",
)

D3C = dict(
    file="erd_3c_stok_internal_jurnal.drawio",
    page="ERD 3c - Stok Internal & Jurnal",
    title="ERD Chen - stok internal & jurnal: TRF, TRFD, OPN, OPND, JR "
          "(relasi 52-60, 76 + rujukan polimorfik jurnal)",
    slots={"gudang": (0, 0), "karyawan": (0, 1), "barang": (0, 2),
           "satuan": (0, 3), "sales_invoice": (0, 4), "ap_payment": (0, 5),
           "stock_transfer": (1, 0), "stock_opname": (2, 0), "jurnal_umum": (3, 0),
           "stock_transfer_detail": (1, 1), "stock_opname_detail": (2, 1)},
    stubs=["gudang", "karyawan", "barang", "satuan", "sales_invoice", "ap_payment"],
    rels=[
        R("52a", "gudang", "stock_transfer", "kode_gudang_asal", par=-1),
        R("52b", "gudang", "stock_transfer", "kode_gudang_tujuan", par=1),
        R(53, "karyawan", "stock_transfer", "penanggung / approved_by"),
        R(54, "stock_transfer", "stock_transfer_detail", "detail dokumen"),
        R(55, "barang", "stock_transfer_detail", "kode_barang"),
        R(56, "satuan", "stock_transfer_detail", "kode_satuan"),
        R(57, "gudang", "stock_opname", "kode_gudang"),
        R(58, "karyawan", "stock_opname", "penghitung / approved_by"),
        R(59, "stock_opname", "stock_opname_detail", "detail dokumen"),
        R(60, "barang", "stock_opname_detail", "kode_barang"),
        R(76, "karyawan", "jurnal_umum", "recorded_by (finance/admin)"),
        R("P1", "stock_opname", "jurnal_umum",
          "sumber_dokumen OPN-... (polimorfik)", "1", "0..N", dashed=True),
        R("P2", "sales_invoice", "jurnal_umum",
          "sumber_dokumen INV-... (polimorfik)", "1", "0..N", dashed=True),
        R("P3", "ap_payment", "jurnal_umum",
          "sumber_dokumen PMT-... (polimorfik)", "1", "0..N", dashed=True),
    ],
    footnote="sales_invoice & ap_payment = stub entitas dari alur 3b/3a. Relasi putus-putus = "
             "sumber_dokumen polimorfik jurnal (divalidasi aplikasi). Aturan gudang: "
             "asal != tujuan (divalidasi aplikasi).",
)

DIAGRAMS = [D1, D2, D3A, D3B, D3C]

# ---------------------------------------------------------------- geometri

def text_w(s, pt=10):
    return 46 + len(s) * 6.8 * (pt / 10)


def attr_label(name, flag):
    if flag == "gen":
        return name + " (generated)"
    if flag == "poly":
        return name + " (polimorfik)"
    return name


def layout(d):
    ents = {}
    for name, (c, r) in d["slots"].items():
        real = name
        attrs = PK(real) if real in d.get("stubs", []) else ATTRS[real]
        cx = c * COLW + COLW / 2
        box_w = min(360, max(190, 40 + 8 * len(name)))
        box_x = cx - box_w / 2
        box_y = r * ROWH + BOX_BASE
        stack, y = [], box_y - ELL_GAP_TOP
        for a in attrs:
            lbl = attr_label(a[0], a[1])
            w = min(260, text_w(lbl))
            y -= ELL_H
            stack.append(dict(lbl=lbl, flag=a[1], x=cx - w / 2, y=y, w=w, h=ELL_H))
        ents[name] = dict(cx=cx, box=(box_x, box_y, box_w, BOX_H), stack=stack,
                          stub=real in d.get("stubs", []))
    for rel in d["rels"]:
        Lbl = "%s · %s" % (rel["n"], rel["lbl"])
        rel["dw"] = min(300, 64 + 7 * len(Lbl))
        rel["dh"] = 46
    return ents


def diamond_center(rel, ents, poly=None):
    """Pusat belah ketupat: titik f (t) di garis lurus A-B, offset tegak lurus
    untuk relasi paralel; loop = offset dari pusat box entitas (merujuk diri)."""
    ea, eb = ents[rel["a"]], ents[rel["b"]]
    ax, ay = ea["cx"], ea["box"][1] + BOX_H / 2
    bx, by = eb["cx"], eb["box"][1] + BOX_H / 2
    if rel["a"] == rel["b"]:
        if rel.get("loop"):
            return (ax + rel["loop"][0], ay + rel["loop"][1])
        off = 170 + 40 * abs(rel.get("par", 0))
        return (ea["box"][0] + ea["box"][2] + off, ea["box"][1] + BOX_H / 2)
    t = rel.get("t", 0.5)
    mx, my = ax + (bx - ax) * t, ay + (by - ay) * t
    if rel.get("par"):
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) or 1
        mx += -dy / L * rel["par"] * 55
        my += dx / L * rel["par"] * 55
    return (mx, my)


def clip_to_box(e, tx, ty):
    bx, by, bw, bh = e["box"]
    cx, cy = bx + bw / 2, by + bh / 2
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return (cx, cy)
    s = min((bw / 2) / abs(dx) if dx else float("inf"),
            (bh / 2) / abs(dy) if dy else float("inf"))
    if s > 1:
        s = 1.0
    return (cx + dx * s, cy + dy * s)


def poly_for(rel, ents):
    ea, eb = ents[rel["a"]], ents[rel["b"]]
    if rel["a"] == rel["b"]:
        dc = rel["dc"]
        bx, by, bw, bh = ea["box"]
        cx, cy = bx + bw / 2, by + bh / 2
        dx, dy = dc[0] - cx, dc[1] - cy
        if abs(dx) >= abs(dy):  # diamond di samping
            side = 1 if dx > 0 else -1
            p1 = (bx + bw if side > 0 else bx, cy - 12)
            p2 = (bx + bw if side > 0 else bx, cy + 12)
        else:  # diamond di atas/bawah
            side = 1 if dy > 0 else -1
            p1 = (cx - 16, by + bh if side > 0 else by)
            p2 = (cx + 16, by + bh if side > 0 else by)
        rel["poly"] = [p1, (dc[0] - rel["dw"] / 2 * (1 if dx > 0 else -1), dc[1])
                       if abs(dx) >= abs(dy) else (dc[0], dc[1] - rel["dh"] / 2 * (1 if dy > 0 else -1))]
        rel["poly2"] = [p2, rel["poly"][1]]
        return
    via = rel.get("via") or []
    dc = rel["dc"]
    p0 = via[0] if via else dc
    p1 = via[-1] if via else dc
    ca, cb = (ea["cx"], ea["box"][1] + BOX_H / 2), (eb["cx"], eb["box"][1] + BOX_H / 2)
    rel["poly"] = [clip_to_box(ea, *ca), *via, clip_to_box(eb, *cb)]


def point_at(poly, frac):
    lens, total = [], 0.0
    for i in range(len(poly) - 1):
        L = math.hypot(poly[i + 1][0] - poly[i][0], poly[i + 1][1] - poly[i][1])
        lens.append(L)
        total += L
    if total == 0:
        return poly[0]
    target = total * frac
    cum = 0.0
    for i, L in enumerate(lens):
        if target <= cum + L:
            t = 0 if L == 0 else (target - cum) / L
            return (poly[i][0] + (poly[i + 1][0] - poly[i][0]) * t,
                    poly[i][1] + (poly[i + 1][1] - poly[i][1]) * t)
        cum += L
    return poly[-1]


# ------------------------------------------------- routing graph (koridor)
# Model: kisi lintasan = koridor vertikal (celah antar kolom, tepi kiri/kanan)
# x jalur horizontal (band antar baris, bawah baris terakhir). Detour = jalur
# terpendek (sedikit lekukan) pada kisi 2-lapis; garis lurus digambar persis
# lewat titik waypoint (edge tanpa edgeStyle = straight, sesuai dokumentasi
# draw.io), jadi hasil render == model QA.

def corridors(d, ents):
    """Koridor vertikal: tepi kiri, celah antar kolom, tepi kanan.
    x harus bersih dari box DAN elips atribut semua entitas di baris manapun.
    Return (xs, half_widths)."""
    cols = sorted({c for c, _ in d["slots"].values()})
    be, ae = {}, {}
    for name, e in ents.items():
        c = d["slots"][name][0]
        bx, by, bw, bh = e["box"]
        lo, hi = be.get(c, (10 ** 9, -10 ** 9))
        be[c] = (min(lo, bx), max(hi, bx + bw))
        alo, ahi = ae.get(c, (10 ** 9, -10 ** 9))
        for s in e["stack"]:
            alo, ahi = min(alo, s["x"]), max(ahi, s["x"] + s["w"])
        ae[c] = (alo, ahi)
    vs, hw = [max(15.0, min(be[cols[0]][0], ae[cols[0]][0]) - 45)], [25.0]
    for c1, c2 in zip(cols, cols[1:]):
        lo = max(be[c1][1], ae[c1][1]) + 20
        hi = min(be[c2][0], ae[c2][0]) - 20
        if lo < hi:
            vs.append((lo + hi) / 2)
            hw.append((hi - lo) / 2)
    vs.append(max(be[cols[-1]][1], ae[cols[-1]][1]) + 45)
    hw.append(25.0)
    return vs, hw


def bands(d, ents):
    """Jalur horizontal: band di bawah tiap baris (antara box bawah baris r
    dan puncak tumpukan atribut baris r+1; bawah baris terakhir jika ada)."""
    rows = sorted({r for _, r in d["slots"].values()})

    def top(e):
        return min((s["y"] for s in e["stack"]), default=e["box"][1])

    hs, hw = [], []
    for i, r in enumerate(rows):
        up = [ents[n] for n in d["slots"] if d["slots"][n][1] == r]
        y_lo = max(e["box"][1] + BOX_H for e in up) + 20
        if i + 1 < len(rows):
            dn = [ents[n] for n in d["slots"] if d["slots"][n][1] == rows[i + 1]]
            y_hi = min(top(e) for e in dn) - 20
            hs.append((y_lo + y_hi) / 2)
            hw.append(max((y_hi - y_lo) / 2, 40.0))
        else:
            hs.append(y_lo + 60)
            hw.append(90.0)
    return hs, hw


def auto_route(d, ents):
    """Pilih detour untuk setiap relasi non-lurus (graph: lintasan kisi
    koridor x band, biaya = jumlah lekukan + panjang), lalu beri lane agar
    garis/delah ketupat segrup tidak tumpang tindih. Mengisi rel['via'].
    Relasi yang punya via manual/loop tetap seperti apa adanya."""
    vs, vh = corridors(d, ents)
    hs, hh = bands(d, ents)

    def vi_of(x):
        return min(range(len(vs)), key=lambda i: (abs(vs[i] - x), i))

    specs = []
    zones = []
    for name, e in ents.items():
        zones.append((name + ":box", e["box"]))
        for s in e["stack"]:
            zones.append((name + ":attr:" + s["lbl"], (s["x"], s["y"], s["w"], s["h"])))
    for rel in d["rels"]:
        if rel["a"] == rel["b"] or rel.get("loop"):
            continue
        if rel.get("via") and not rel.get("_via_auto"):
            continue  # via manual
        ca, ra = d["slots"][rel["a"]]
        cb, rb = d["slots"][rel["b"]]
        xa, xb = ents[rel["a"]]["cx"], ents[rel["b"]]["cx"]
        rel.pop("_via_auto", None)
        rel.pop("via", None)
        if ra == rb:
            if ca != cb and abs(ca - cb) == 1:
                continue  # tetangga kolom, lurus aman
            specs.append(dict(rel=rel, hs=ra, he=ra, xa=xa, xb=xb))
            continue
        # garis lurus (clip tengah box ke clip tengah box) yang bersih tidak perlu detour
        ea, eb = ents[rel["a"]], ents[rel["b"]]
        pa = (ea["cx"], ea["box"][1] + BOX_H / 2)
        pb = (eb["cx"], eb["box"][1] + BOX_H / 2)
        seg = [clip_to_box(ea, *pb), clip_to_box(eb, *pa)]
        if not any(seg_hits(seg[0], seg[1], (ox, oy, ow, oh))
                   for oid, (ox, oy, ow, oh) in zones
                   if oid.split(":")[0] not in (rel["a"], rel["b"])):
            continue
        hi_s = ra
        hi_e = rb - 1 if ra < rb else rb
        specs.append(dict(rel=rel, hs=hi_s, he=hi_e, xa=xa, xb=xb))
    # pilih koridor vertikal per detour: vi terdekat dari tengah rentang
    for sp in specs:
        sp["vi"] = vi_of((sp["xa"] + sp["xb"]) / 2)
    # lane horizontal per band
    import collections
    hgrp = collections.defaultdict(list)
    for sp in specs:
        if sp["hs"] == sp["he"]:
            hgrp[sp["hs"]].append((sp["xa"], sp["xb"], sp))
        else:
            hgrp[sp["hs"]].append((min(sp["xa"], vs[sp["vi"]]), max(sp["xa"], vs[sp["vi"]]), sp, "s"))
            hgrp[sp["he"]].append((min(sp["xb"], vs[sp["vi"]]), max(sp["xb"], vs[sp["vi"]]), sp, "e"))
    for b, grp in hgrp.items():
        grp.sort(key=lambda t: (t[0], t[2]["rel"]["n"]))
        for i, item in enumerate(grp):
            off = 55 * i - 55 * (len(grp) - 1) / 2
            sp = item[2]
            key = "hy_s" if len(item) == 4 and item[3] == "s" else "hy_e" if len(item) == 4 else "hy"
            sp[key] = max(-hh[b] + 35, min(hh[b] - 35, off))
    # lane vertikal per koridor
    vgrp = collections.defaultdict(list)
    for sp in specs:
        if sp["hs"] != sp["he"]:
            vgrp[sp["vi"]].append(sp)
    for vi, grp in vgrp.items():
        grp.sort(key=lambda sp: sp["rel"]["n"])
        for j, sp in enumerate(grp):
            off = 45 * j - 45 * (len(grp) - 1) / 2
            sp["vx"] = max(-vh[vi] + 40, min(vh[vi] - 40, off)) if len(grp) > 1 else 0.0
    # bangun via + dc
    for sp in specs:
        rel = sp["rel"]
        Hs, He = hs[sp["hs"]], hs[sp["he"]]
        if sp["hs"] == sp["he"]:
            y = Hs + sp.get("hy", 0.0)
            rel["via"] = [(sp["xa"], y), (sp["xb"], y)]
            rel["dc"] = ((sp["xa"] + sp["xb"]) / 2, y)
            rel["_via_auto"] = True
            continue
        X = vs[sp["vi"]] + sp.get("vx", 0.0)
        ys, ye = Hs + sp.get("hy_s", 0.0), He + sp.get("hy_e", 0.0)
        rel["via"] = [(sp["xa"], ys), (X, ys), (X, ye), (sp["xb"], ye)]
        if rel["dw"] > 130:  # label panjang: letakkan di jalur horizontal dekat entitas b
            rel["dc"] = ((X + sp["xb"]) / 2, ye)
        else:
            rel["dc"] = (X, (ys + ye) / 2)
        rel["_via_auto"] = True


def seg_hits(p, q, r):
    rx, ry, rw, rh = r
    # Liang-Barsky: persis, tidak bergantung sampling (sampling 40 titik bisa
    # lolos dari elips setinggi 26 px pada diagonal panjang).
    x0, y0 = p
    x1, y1 = q
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for p_, q_ in ((-dx, x0 - rx), (dx, rx + rw - x0),
                   (-dy, y0 - ry), (dy, ry + rh - y0)):
        if p_ == 0:
            if q_ < 0:
                return False
        else:
            t = q_ / p_
            if p_ < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def aabb_overlap(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)


def qa(d):
    ents = prepare(d)
    obstacles = []
    for name, e in ents.items():
        obstacles.append((name + ":box", e["box"][0], e["box"][1], e["box"][2], e["box"][3]))
        for s in e["stack"]:
            obstacles.append((name + ":attr:" + s["lbl"], s["x"], s["y"], s["w"], s["h"]))
    for rel in d["rels"]:
        obstacles.append(("R%s:diamond" % rel["n"],
                          rel["dc"][0] - rel["dw"] / 2, rel["dc"][1] - rel["dh"] / 2,
                          rel["dw"], rel["dh"]))
    issues = []
    # belah ketupat menabrak elemen lain
    for rel in d["rels"]:
        dr = (rel["dc"][0] - rel["dw"] / 2, rel["dc"][1] - rel["dh"] / 2,
              rel["dw"], rel["dh"])
        for oid, ox, oy, ow, oh in obstacles:
            own = oid.split(":")[0]
            if own in (rel["a"], rel["b"]) or oid == "R%s:diamond" % rel["n"]:
                continue
            if aabb_overlap(dr, (ox, oy, ow, oh)):
                issues.append("diamond R%s menabrak %s" % (rel["n"], oid))
    # garis menabrak elemen lain
    for rel in d["rels"]:
        polys = [rel["poly"], rel["poly2"]] if rel["a"] == rel["b"] else [rel["poly"]]
        for poly in polys:
            for i in range(len(poly) - 1):
                for oid, ox, oy, ow, oh in obstacles:
                    own = oid.split(":")[0]
                    if own in (rel["a"], rel["b"]):
                        continue  # box/elips milik ujung garis boleh
                    if oid == "R%s:diamond" % rel["n"]:
                        continue
                    if seg_hits(poly[i], poly[i + 1], (ox, oy, ow, oh)):
                        issues.append("%s garis %s->%s menabrak %s" %
                                      (rel["n"], tuple(round(v) for v in poly[i]),
                                       tuple(round(v) for v in poly[i + 1]), oid))
    return issues


# ---------------------------------------------------------------- XML

STYLE_ENTITY = ("rounded=0;whiteSpace=wrap;html=1;fillColor=#E1F5FE;strokeColor=#1565C0;"
                "strokeWidth=3;fontStyle=1;fontSize=13;")
STYLE_STUB = ("rounded=0;whiteSpace=wrap;html=1;fillColor=#FAFAFA;strokeColor=#1565C0;"
              "strokeWidth=2;dashed=1;fontStyle=5;fontSize=12;")


def style_attr(flag):
    base = "ellipse;whiteSpace=wrap;html=1;fontSize=10;"
    if "pk" in flag:
        return base + "fontStyle=4;fillColor=#FFFDE7;strokeColor=#333333;strokeWidth=2;"
    if flag in ("fk", "pkfk"):
        return base + "dashed=1;strokeColor=#9E9E9E;fontColor=#555555;"
    if flag == "gen":
        return base + "dashed=1;fontStyle=2;strokeColor=#C21852;fontColor=#AD1457;"
    if flag == "poly":
        return base + "dashed=1;fontStyle=2;strokeColor=#9E9E9E;fontColor=#555555;"
    if flag == "audit":
        return base + "strokeColor=#BDBDBD;fontColor=#757575;fontStyle=2;fillColor=#FAFAFA;"
    if flag == "uk":
        return base + "fontStyle=4;"
    return base + "fillColor=#FFFFFF;strokeColor=#424242;"


def style_edge(dashed):
    st = "html=1;rounded=0;endArrow=none;startArrow=none;strokeWidth=1.5;"
    return st + ("strokeColor=#9E9E9E;dashed=1;" if dashed else "strokeColor=#616161;")


def style_diamond(dashed):
    base = "rhombus;whiteSpace=wrap;html=1;fontSize=11;fontStyle=1;strokeWidth=2;"
    if dashed:
        return base + "dashed=1;fillColor=#F5F5F5;strokeColor=#9E9E9E;fontColor=#616161;"
    return base + "fillColor=#FFF2CC;strokeColor=#B46504;"


LEGEND = ("PERSEGI = entitas | ELIPS = atribut (garis bawah = PK, putus = FK, "
          "miring = generated/polimorfik/audit) | BELAH KETUPAT = relasi | "
          "1/N/0..N = kardinalitas di sisi entitas | garis PUTUS = relasi polimorfik "
          "(divalidasi aplikasi) | box putus = entitas stub (skema lengkap di ERD 2)")


def esc(s):
    return html.escape(s, quote=False)


def prepare(d):
    ents = layout(d)
    auto_route(d, ents)
    for rel in d["rels"]:
        if "dc" not in rel:
            rel["dc"] = diamond_center(rel, ents)
        poly_for(rel, ents)
        if rel.get("via") and not rel.get("_via_auto"):
            rel["dc"] = point_at(rel["poly"], 0.5)
    return ents


def build(d, outdir):
    ents = prepare(d)
    issues = qa(d)
    cells, n = [], [1]

    def nid():
        n[0] += 1
        return str(n[0])

    def add_vertex(value, style, x, y, w, h):
        i = nid()
        cells.append(
            '<mxCell id="%s" value="%s" style="%s" vertex="1" parent="1">'
            '<mxGeometry x="%s" y="%s" width="%s" height="%s" as="geometry"/></mxCell>'
            % (i, esc(value), style, round(x, 1), round(y, 1), round(w, 1), round(h, 1)))
        return i

    add_vertex(d["title"], "text;html=1;align=left;verticalAlign=middle;fontSize=16;fontStyle=1;",
               40, 20, 1500, 30)
    add_vertex(LEGEND, "text;html=1;align=left;verticalAlign=middle;fontSize=10;fontColor=#616161;",
               40, 56, 1750, 60)

    ids = {}
    for name, e in ents.items():
        x, y, w, h = e["box"]
        ids[name] = add_vertex(name, STYLE_STUB if e["stub"] else STYLE_ENTITY, x, y, w, h)
        for s in e["stack"]:
            add_vertex(s["lbl"], style_attr(s["flag"]), s["x"], s["y"], s["w"], s["h"])
            i = nid()
            st = ("html=1;rounded=0;endArrow=none;startArrow=none;strokeWidth=1;" +
                  ("strokeColor=#9E9E9E;dashed=1;" if
                   s["flag"] in ("fk", "pkfk", "gen", "poly", "audit") else
                   "strokeColor=#424242;"))
            cells.append(
                '<mxCell id="%s" style="%s" edge="1" parent="1" source="%s" target="%s">'
                '<mxGeometry relative="1" as="geometry"/></mxCell>'
                % (i, st, ids[name], i))
    for rel in d["rels"]:
        Lbl = "%s · %s" % (rel["n"], rel["lbl"])
        i_d = add_vertex(Lbl, style_diamond(rel.get("dashed", False)),
                         rel["dc"][0] - rel["dw"] / 2, rel["dc"][1] - rel["dh"] / 2,
                         rel["dw"], rel["dh"])
        geom1 = edge_geometry(rel["poly"])
        i_e = nid()
        cells.append(
            '<mxCell id="%s" style="%s" edge="1" parent="1" source="%s" target="%s">%s</mxCell>'
            % (i_e, style_edge(rel.get("dashed", False)), ids[rel["a"]], i_d, geom1))
        i_e2 = nid()
        cells.append(
            '<mxCell id="%s" style="%s" edge="1" parent="1" source="%s" target="%s">%s</mxCell>'
            % (i_e2, style_edge(rel.get("dashed", False)), i_d, ids[rel["b"]],
               edge_geometry2(rel)))
        if rel["a"] == rel["b"]:
            for poly, p_end, card in ((rel["poly"], 0.0, rel["ca"]),
                                       (rel["poly2"], 0.0, rel["cb"])):
                p = poly[int(p_end)]
                p2 = point_at(poly, p_end + 0.35)
                _label_card(cells, add_vertex, p, p2, card)
        else:
            for frac, card in ((0.22, rel["ca"]), (0.78, rel["cb"])):
                p = point_at(rel["poly"], frac)
                p2 = point_at(rel["poly"], frac + (0.08 if frac < 0.5 else -0.08))
                _label_card(cells, add_vertex, p, p2, card)
            dx, dy = p[0] - p2[0], p[1] - p2[1]
            L = math.hypot(dx, dy) or 1
            ox, oy = dx / L * 14, dy / L * 14
            add_vertex(card, "text;html=1;strokeColor=none;fillColor=none;align=center;"
                             "verticalAlign=middle;fontSize=12;fontStyle=1;fontColor=#B71C1C;",
                       p[0] + ox - 14, p[1] + oy - 9, 28, 18)
    fy = max((e["box"][1] for e in ents.values())) + 80
    add_vertex("Catatan: " + d.get("footnote", ""),
               "text;html=1;align=left;verticalAlign=middle;fontSize=11;fontColor=#616161;",
               40, fy, 1600, 40)
    qa_txt = "bersih - tidak ada garis menabrak elemen" if not issues else \
             "PERHATIAN: %d tabrakan (lihat laporan QA)" % len(issues)
    add_vertex("QA: " + qa_txt,
               "text;html=1;align=left;fontSize=10;fontColor=%s;"
               % ("#2E7D32" if not issues else "#D32F2F"), 40, fy + 50, 1700, 30)

    x_max = max(max(e["box"][0] + e["box"][2], s["x"] + s["w"]) for e in ents.values()
                for s in e["stack"]) + 200
    y_max = max(e["box"][1] for e in ents.values()) + 240
    page = ('<mxGraphModel dx="800" dy="600" grid="1" gridSize="10" guides="1" tooltips="1" '
            'connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="%d" '
            'pageHeight="%d" math="0" shadow="0">'
            % (int(x_max), int(y_max)))
    xml = ('<mxfile host="app.diagrams.net" agent="basis_data-erd" version="29.0">\n'
           '  <diagram id="erd" name="%s">\n    %s<root>\n'
           '      <mxCell id="0"/>\n      <mxCell id="1" parent="0"/>\n%s\n'
           '      </root>\n    %s\n  </diagram>\n</mxfile>\n'
           % (esc(d["page"]), page, "\n".join("      " + c for c in cells),
              "</mxGraphModel>"))
    path = os.path.join(outdir, d["file"])
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)
    print("%-42s %5d sel  QA: %s" % (d["file"], len(cells), qa_txt))
    for it in issues:
        print("   -", it)
    return issues


def _label_card(cells, add_vertex, p, p2, card):
    dx, dy = p[0] - p2[0], p[1] - p2[1]
    L = math.hypot(dx, dy) or 1
    ox, oy = dx / L * 14, dy / L * 14
    add_vertex(card, "text;html=1;strokeColor=none;fillColor=none;align=center;"
                     "verticalAlign=middle;fontSize=12;fontStyle=1;fontColor=#B71C1C;",
               p[0] + ox - 14, p[1] + oy - 9, 28, 18)


def edge_geometry(poly):
    pts = [tuple(round(v, 1) for v in p) for p in poly[1:-1]]
    if not pts:
        return '<mxGeometry relative="1" as="geometry"/>'
    arr = ",".join('<mxPoint x="%s" y="%s"/>' % (p[0], p[1]) for p in pts)
    return ('<mxGeometry relative="1" as="geometry">'
            '<Array as="points">%s</Array></mxGeometry>' % arr)


def edge_geometry2(rel):
    if rel["a"] == rel["b"]:
        return edge_geometry(rel["poly2"])
    pts = [tuple(round(v, 1) for v in p) for p in rel["poly"][1:-1]][::-1]
    if not pts:
        return '<mxGeometry relative="1" as="geometry"/>'
    arr = ",".join('<mxPoint x="%s" y="%s"/>' % (p[0], p[1]) for p in pts)
    return ('<mxGeometry relative="1" as="geometry">'
            '<Array as="points">%s</Array></mxGeometry>' % arr)


def main():
    import sys
    args = sys.argv[1:]
    prefixes = []
    if "--only" in args:
        prefixes = [p for p in args[args.index("--only") + 1].split(",") if p]
    outdir = os.path.dirname(os.path.abspath(__file__))
    total = 0
    for d in DIAGRAMS:
        if prefixes and not any(d["file"].startswith(p) for p in prefixes):
            continue
        total += len(build(d, outdir))
    print("total sel: %d" % total)


if __name__ == "__main__":
    main()
