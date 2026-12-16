import sqlite3
import numpy as np

DB_PATH = 'spk_umkm.db'

# Format: (Kode, Nama Supplier, Kontak, Alamat, C1_Harga, C2_Kualitas, C3_Ketepatan, C4_MOQ, C5_Tempo, Label_Manual_Narasumber)
SUPPLIERS_MALANG = [
    # --- 10 DATA VALIDASI MANUAL NARASUMBER (S01 - S10) ---
    ("S01", "Hitam Roastery Malang (House Blend)", "0812-3456-7801", "Jl. Galunggung No. 45, Klojen, Malang", 3, 5, 5, 5, 4, "Sangat Layak"),
    ("S02", "CV Agro Kopi Dampit Makmur", "0813-3489-1102", "Jl. Raya Dampit Km. 4, Kab. Malang", 4, 5, 4, 4, 3, "Sangat Layak"),
    ("S03", "UD Teh Daun Wonosari Lawang", "0821-4102-3303", "Jl. Kebun Teh Wonosari, Lawang, Malang", 4, 5, 5, 4, 4, "Sangat Layak"),
    ("S04", "PT Tirta Roastery Specialty", "0812-5290-4404", "Jl. Soekarno Hatta No. 18, Lowokwaru, Malang", 1, 5, 3, 3, 2, "Layak"),
    ("S05", "Koperasi Susu Segar SAE Pujon", "0857-5512-5505", "Jl. Brigjen Abd Manan Wijaya, Pujon, Batu", 4, 4, 4, 4, 3, "Sangat Layak"),
    ("S06", "UD Sumber Pangan & Sirup Dinoyo", "0819-3780-6606", "Jl. MT Haryono No. 112, Dinoyo, Malang", 3, 3, 4, 4, 3, "Layak"),
    ("S07", "Kelompok Tani Kopi Tirtoyudo", "0852-3319-7707", "Desa Ampelgading, Tirtoyudo, Kab. Malang", 5, 3, 2, 2, 2, "Dipertimbangkan"),
    ("S08", "CV Kemasan Cup Sumbersari", "0813-3671-8808", "Jl. Bendungan Sigura-gura No. 22, Malang", 4, 4, 3, 5, 4, "Layak"),
    ("S09", "UD Biji Robusta Wagir Jaya", "0822-3410-9909", "Jl. Raya Kebonagung, Wagir, Kab. Malang", 5, 2, 3, 3, 1, "Dipertimbangkan"),
    ("S10", "CV Mitra Boga Gula Aren", "0812-3198-1010", "Jl. Galunggung No. 88, Sukun, Malang", 3, 4, 5, 4, 3, "Sangat Layak"),

    # --- 50 DATA LANJUTAN EKOSISTEM SUPPLIER MALANG RAYA (S11 - S60) ---
    ("S11", "Arjuno Highland Coffee Beans", "0812-3001-1111", "Jl. Raya Karangploso No. 14, Malang", 3, 5, 4, 4, 3, None),
    ("S12", "UD Teh Melati Singosari", "0813-3002-1212", "Jl. Perusahaan No. 9, Singosari, Malang", 4, 4, 4, 3, 3, None),
    ("S13", "Supplier Susu UHT & Creamer Blimbing", "0821-3003-1313", "Jl. LA Sucipto No. 77, Blimbing, Malang", 3, 4, 5, 4, 4, None),
    ("S14", "CV Gula Semut & Aren Sumberpucung", "0856-3004-1414", "Jl. Raya Sumberpucung No. 31, Malang", 4, 4, 3, 4, 3, None),
    ("S15", "Toko Bahan Kue & Sirup Tlogomas", "0819-3005-1515", "Jl. Raya Tlogomas No. 54, Malang", 3, 4, 4, 5, 2, None),
    ("S16", "PT Malang Packaging Nusantara", "0812-3006-1616", "Jl. Raya Pakisaji No. 102, Kab. Malang", 4, 3, 4, 3, 4, None),
    ("S17", "Bromo Arabica Roasters", "0813-3007-1717", "Jl. Raya Tumpang No. 19, Kab. Malang", 2, 5, 4, 4, 3, None),
    ("S18", "UD Es Kristal & Air Mineral Sawojajar", "0822-3008-1818", "Jl. Danau Ranau No. 11, Sawojajar, Malang", 4, 4, 5, 5, 2, None),
    ("S19", "CV Sari Buah & Sirup Batu", "0857-3009-1919", "Jl. Diponegoro No. 45, Kota Batu", 3, 4, 3, 4, 3, None),
    ("S20", "Kopi Tani Sridonoretno", "0812-3010-2020", "Desa Sridonoretno, Dampit, Kab. Malang", 5, 4, 3, 3, 2, None),
    ("S21", "UD Teh Hijau & Oolong Ngantang", "0813-3011-2121", "Jl. Raya Ngantang No. 8, Kab. Malang", 4, 3, 3, 4, 3, None),
    ("S22", "Supplier Powder Minuman Sukun", "0821-3012-2222", "Jl. S. Supriadi No. 63, Sukun, Malang", 4, 3, 4, 5, 3, None),
    ("S23", "CV Sablon Cup & Paperbag Malang", "0819-3013-2323", "Jl. Sunan Kalijaga No. 7, Lowokwaru, Malang", 3, 4, 3, 4, 3, None),
    ("S24", "UD Krimer Nabati & Kental Manis Gadang", "0852-3014-2424", "Jl. Kolonel Sugiono No. 140, Gadang, Malang", 4, 3, 4, 3, 4, None),
    ("S25", "Kawi Mountain Coffee Supply", "0812-3015-2525", "Desa Precet, Dau, Kab. Malang", 3, 5, 4, 4, 3, None),
    ("S26", "UD Sedotan Ramah Lingkungan Merjosari", "0813-3016-2626", "Jl. Joyo Grand No. 15, Merjosari, Malang", 4, 4, 4, 5, 3, None),
    ("S27", "CV Distribusi Susu Segar Junrejo", "0822-3017-2727", "Jl. Raya Junrejo No. 29, Kota Batu", 3, 4, 4, 3, 3, None),
    ("S28", "Toko Grosir Gula Pasir & Aren Pasar Besar", "0857-3018-2828", "Jl. Pasar Besar No. 92, Klojen, Malang", 5, 3, 4, 4, 2, None),
    ("S29", "PT Surya Roastery Indonesia", "0812-3019-2929", "Jl. Raya Mondoroko No. 50, Singosari, Malang", 2, 5, 5, 3, 4, None),
    ("S30", "UD Teh Hitam & Tarik Kepanjen", "0813-3020-3030", "Jl. Ahmad Yani No. 33, Kepanjen, Kab. Malang", 4, 3, 3, 4, 3, None),
    ("S31", "Supplier Topping Boba & Jelly Dinoyo", "0821-3021-3131", "Jl. Gajayana No. 21, Dinoyo, Malang", 3, 4, 4, 5, 2, None),
    ("S32", "CV Plastik & Sealer Cup Pakis", "0819-3022-3232", "Jl. Raya Pakis No. 67, Kab. Malang", 4, 3, 3, 4, 3, None),
    ("S33", "UD Kopi Lanang & Peaberry Gondanglegi", "0856-3023-3333", "Jl. Raya Gondanglegi No. 12, Kab. Malang", 3, 4, 3, 3, 2, None),
    ("S34", "Supplier Sirup Premium & Puree Ijen", "0812-3024-3434", "Jl. Besar Ijen No. 40, Klojen, Malang", 1, 5, 5, 4, 4, None),
    ("S35", "UD Cokelat Bubuk & Matcha Cengger Ayam", "0813-3025-3535", "Jl. Cengger Ayam No. 17, Lowokwaru, Malang", 3, 4, 4, 4, 3, None),
    ("S36", "Koperasi Tani Teh & Herbal Bumiaji", "0822-3026-3636", "Jl. Raya Bumiaji No. 5, Kota Batu", 4, 4, 3, 4, 2, None),
    ("S37", "CV Sinar Pangan Mandiri (Susu & Keju)", "0857-3027-3737", "Jl. Borobudur No. 81, Blimbing, Malang", 3, 4, 4, 3, 4, None),
    ("S38", "UD Biji Kopi Mentah (Green Bean) Turen", "0812-3028-3838", "Jl. Panglima Sudirman No. 24, Turen, Malang", 5, 3, 2, 2, 2, None),
    ("S39", "Supplier Madu Hutan & Gula Cair Tajinan", "0813-3029-3939", "Jl. Raya Tajinan No. 11, Kab. Malang", 4, 4, 3, 4, 3, None),
    ("S40", "PT Graha Kemasan Kopi & Pouch", "0821-3030-4040", "Jl. Raya Karanglo No. 88, Singosari, Malang", 2, 5, 4, 3, 4, None),
    ("S41", "UD Es Batu Tube & Balok Kasin", "0819-3031-4141", "Jl. Arif Margono No. 30, Kasin, Malang", 4, 3, 5, 5, 1, None),
    ("S42", "CV Roastery Nusantara Landungsari", "0852-3032-4242", "Jl. Raya Tlogomas No. 190, Landungsari, Malang", 3, 4, 4, 5, 3, None),
    ("S43", "Supplier Susu Evaporasi & Kental Manis Sulfat", "0812-3033-4343", "Jl. Sulfat Agung No. 14, Blimbing, Malang", 4, 3, 4, 4, 3, None),
    ("S44", "UD Teh Tubruk & Wangi Bululawang", "0813-3034-4444", "Jl. Raya Bululawang No. 55, Kab. Malang", 5, 2, 3, 4, 2, None),
    ("S45", "CV Aroma Kopi Kawi Selatan", "0822-3035-4545", "Desa Babadan, Ngajum, Kab. Malang", 4, 4, 3, 3, 3, None),
    ("S46", "Toko Bahan Minuman Kekinian Dieng", "0857-3036-4646", "Jl. Raya Dieng No. 27, Pisangcandi, Malang", 3, 4, 4, 5, 3, None),
    ("S47", "UD Gula Merah & Nira Kelapa Jabung", "0812-3037-4747", "Jl. Raya Jabung No. 19, Kab. Malang", 4, 3, 3, 4, 2, None),
    ("S48", "PT Bintang Packaging Plastik & Lid", "0813-3038-4848", "Jl. Raya Kebonagung No. 72, Pakisaji, Malang", 3, 4, 4, 3, 4, None),
    ("S49", "Supplier Sirup Gula Tebu & Fruktosa Rampal", "0821-3039-4949", "Jl. Panglima Sudirman No. 60, Klojen, Malang", 4, 3, 4, 4, 3, None),
    ("S50", "CV Kopi Specialty Semeru", "0819-3040-5050", "Jl. Raya Poncokusumo No. 16, Kab. Malang", 2, 5, 4, 4, 3, None),
    ("S51", "UD Susu Pasteurisasi & Yogurt Batu", "0856-3041-5151", "Jl. Panglima Sudirman No. 99, Kota Batu", 3, 4, 4, 4, 3, None),
    ("S52", "Supplier Teh Celup & Daun Kering Klojen", "0812-3042-5252", "Jl. Brigjen Slamet Riadi No. 48, Klojen, Malang", 3, 4, 5, 5, 4, None),
    ("S53", "UD Kemasan Kardus & Cup Holder Betek", "0813-3043-5353", "Jl. Mayjen Panjaitan No. 105, Betek, Malang", 4, 3, 4, 5, 2, None),
    ("S54", "CV Sumber Rejeki Bahan Kue & Kopi", "0822-3044-5454", "Jl. Laksda Adi Sucipto No. 120, Malang", 3, 4, 4, 4, 4, None),
    ("S55", "Kopi Robusta Petik Merah Kalipare", "0857-3045-5555", "Jl. Raya Kalipare No. 34, Kab. Malang", 5, 3, 2, 3, 2, None),
    ("S56", "UD Bubuk Taro, Red Velvet & Cokelat Malang", "0812-3046-5656", "Jl. Bendungan Sutami No. 41, Sumbersari, Malang", 4, 4, 4, 5, 3, None),
    ("S57", "Supplier Gula Aren Organik Pujon Kidul", "0813-3047-5757", "Desa Pujon Kidul, Pujon, Kab. Malang", 3, 5, 4, 4, 3, None),
    ("S58", "CV Mitra Kemasan Ramah Lingkungan", "0821-3048-5858", "Jl. Raya Tidar No. 65, Karangbesuki, Malang", 3, 4, 4, 4, 3, None),
    ("S59", "UD Teh Bunga Telang & Rosella Dau", "0819-3049-5959", "Jl. Raya Mulyoagung No. 23, Dau, Kab. Malang", 4, 4, 3, 5, 3, None),
    ("S60", "PT Malang Raya Food & Beverage Supply", "0852-3050-6060", "Jl. Raya Singosari No. 155, Kab. Malang", 3, 5, 5, 4, 4, None),
]

def run_seed():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Bersihkan data lama agar murni 60 data Malang
    c.execute("DELETE FROM hasil_wp")
    c.execute("DELETE FROM penilaian")
    c.execute("DELETE FROM suppliers")
    c.execute("DELETE FROM sqlite_sequence WHERE name IN ('suppliers', 'penilaian', 'hasil_wp')")

    # Ambil kriteria & skala
    kriteria = c.execute("SELECT id, jenis, bobot FROM kriteria ORDER BY id").fetchall()
    skala_map = {}
    for row in c.execute("SELECT id, kriteria_id, nilai_angka FROM skala_penilaian").fetchall():
        skala_map[(row[1], row[2])] = row[0]

    manual_labels = {}
    for kode, nama, kontak, alamat, c1, c2, c3, c4, c5, manual_label in SUPPLIERS_MALANG:
        c.execute("INSERT INTO suppliers (kode_supplier, nama_supplier, kontak, alamat) VALUES (?, ?, ?, ?)",
                  (kode, nama, kontak, alamat))
        sup_id = c.lastrowid
        nilai_list = [c1, c2, c3, c4, c5]
        for idx, (k_id, _, _) in enumerate(kriteria):
            skala_id = skala_map[(k_id, nilai_list[idx])]
            c.execute("INSERT INTO penilaian (supplier_id, kriteria_id, skala_id, user_id) VALUES (?, ?, ?, 2)",
                      (sup_id, k_id, skala_id))
        if manual_label:
            manual_labels[sup_id] = manual_label

    # Hitung ulang Vektor S, Vektor V, Peringkat & Label Otomatis
    total_bobot = sum(k[2] for k in kriteria)
    bobot_norm = {k[0]: (k[2] / total_bobot, k[1]) for k in kriteria}

    rows = c.execute('''
        SELECT p.supplier_id, p.kriteria_id, s.nilai_angka
        FROM penilaian p JOIN skala_penilaian s ON p.skala_id = s.id
    ''').fetchall()

    sup_scores = {}
    for sup_id, k_id, val in rows:
        sup_scores.setdefault(sup_id, {})[k_id] = val

    vektor_s = {}
    for sup_id, k_vals in sup_scores.items():
        s_val = 1.0
        for k_id, (w, jenis) in bobot_norm.items():
            val = k_vals.get(k_id, 1)
            pangkat = w if jenis == 'benefit' else -w
            s_val *= (val ** pangkat)
        vektor_s[sup_id] = s_val

    total_s = sum(vektor_s.values())
    vektor_v = {sup_id: s / total_s for sup_id, s in vektor_s.items()}

    v_values = list(vektor_v.values())
    q33, q66 = np.percentile(v_values, [33.3, 66.6])

    sorted_sups = sorted(vektor_v.items(), key=lambda x: x[1], reverse=True)
    for rank, (sup_id, v_val) in enumerate(sorted_sups, start=1):
        label = "Sangat Layak" if v_val >= q66 else ("Layak" if v_val >= q33 else "Dipertimbangkan")
        m_label = manual_labels.get(sup_id, None)
        c.execute("""
            INSERT INTO hasil_wp (supplier_id, vektor_s, vektor_v, peringkat, label_kelas, label_manual_narasumber)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (sup_id, vektor_s[sup_id], v_val, rank, label, m_label))

    conn.commit()
    conn.close()
    print("Sukses! 60 data supplier Malang dan 10 label narasumber berhasil diperbarui ke spk_umkm.db.")

if __name__ == '__main__':
    run_seed()