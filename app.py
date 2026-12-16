import os
import json
import sqlite3
import numpy as np
import pandas as pd
from flask import Flask, render_template, request, redirect, url_for, session, Response, flash
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
from sklearn.preprocessing import StandardScaler

app = Flask(__name__)
app.secret_key = 'kunci_rahasia_spk_umkm_malang'
DB_PATH = 'spk_umkm.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    if os.path.exists(DB_PATH):
        return
    conn = get_db()
    with open('database.sql', 'r') as f:
        conn.executescript(f.read())

    # Seed Users (3 Role)
    users = [
        ('admin', 'admin123', 'Administrator Sistem', 'admin'),
        ('penilai', 'penilai123', 'Tim QC & Purchasing', 'penilai'),
        ('pimpinan', 'pimpinan123', 'Owner UMKM', 'pimpinan')
    ]
    conn.executemany("INSERT INTO users (username, password, nama_lengkap, role) VALUES (?,?,?,?)", users)

    # Seed 5 Kriteria Awal
    kriteria = [
        ('C1', 'Harga Bahan Baku per Kg', 'cost', 4),
        ('C2', 'Kualitas / Grade Bahan Baku', 'benefit', 5),
        ('C3', 'Ketepatan Waktu Pengiriman', 'benefit', 4),
        ('C4', 'Fleksibilitas Minimal Order (MOQ)', 'benefit', 3),
        ('C5', 'Termin Pembayaran / Tempo', 'benefit', 2)
    ]
    conn.executemany("INSERT INTO kriteria (kode_kriteria, nama_kriteria, jenis, bobot) VALUES (?,?,?,?)", kriteria)

    # Seed Skala Penilaian (1-5 untuk tiap kriteria)
    skala_desc = {
        1: ['Sangat Mahal (>Rp 95rb)', 'Mahal (Rp 85-95rb)', 'Standar Pasar (Rp 75-84rb)', 'Murah (Rp 65-74rb)', 'Sangat Murah (<Rp 65rb)'],
        2: ['Banyak Cacat / Afkir', 'Grade C (Standar Rendah)', 'Grade B (Komersial)', 'Grade A (Fine)', 'Grade A+ (Specialty)'],
        3: ['Sering Telat (>3 Hari)', 'Kadang Telat (2-3 Hari)', 'Cukup Tepat (Telat 1 Hari)', 'Tepat Waktu Sesuai Jadwal', 'Selalu Tepat & Responsif'],
        4: ['MOQ Sangat Tinggi (>100kg)', 'MOQ Tinggi (50-100kg)', 'MOQ Sedang (25-49kg)', 'MOQ Rendah (10-24kg)', 'Tanpa MOQ / Eceran'],
        5: ['Cash Sebelum Kirim (CBD)', 'Cash On Delivery (COD)', 'Tempo 7 Hari', 'Tempo 14 Hari', 'Tempo 30 Hari']
    }
    for k_id, labels in skala_desc.items():
        for idx, text in enumerate(labels, start=1):
            conn.execute("INSERT INTO skala_penilaian (kriteria_id, nilai_angka, keterangan) VALUES (?,?,?)", (k_id, idx, text))

    # Seed 60 Data Supplier Realistis + Penilaian + 10 Label Manual Narasumber
    np.random.seed(172)
    nama_prefixes = ['CV Agro', 'UD Sumber', 'PT Mitra', 'Koperasi Tani', 'Supplier Kopi', 'CV Bumi', 'UD Lestari', 'PT Nusantara', 'Tani Makmur', 'CV Jaya']
    daerah = ['Dampit', 'Tirtoyudo', 'Karangploso', 'Pujon', 'Wagir', 'Batu', 'Kepanjen', 'Singosari', 'Lawang', 'Tumpang']
    
    for i in range(1, 61):
        kode = f"S{i:02d}"
        nama = f"{nama_prefixes[i % 10]} {daerah[(i // 3) % 10]} #{i}"
        kontak = f"0812-3456-{1000+i}"
        alamat = f"Kec. {daerah[i % 10]}, Kab. Malang"
        cur = conn.execute("INSERT INTO suppliers (kode_supplier, nama_supplier, kontak, alamat) VALUES (?,?,?,?)", (kode, nama, kontak, alamat))
        sup_id = cur.lastrowid

        # Generate nilai kriteria 1-5
        vals = np.random.randint(1, 6, size=5)
        for k_idx, val in enumerate(vals, start=1):
            skala_row = conn.execute("SELECT id FROM skala_penilaian WHERE kriteria_id=? AND nilai_angka=?", (k_idx, int(val))).fetchone()
            conn.execute("INSERT INTO penilaian (supplier_id, kriteria_id, skala_id, user_id) VALUES (?,?,?,?)", (sup_id, k_idx, skala_row['id'], 2))

    conn.commit()
    conn.close()
    hitung_wp_dan_simpan(seed_narasumber=True)

def hitung_wp_dan_simpan(seed_narasumber=False):
    conn = get_db()
    kriteria = conn.execute("SELECT * FROM kriteria ORDER BY id ASC").fetchall()
    suppliers = conn.execute("SELECT * FROM suppliers ORDER BY id ASC").fetchall()

    if not kriteria or not suppliers:
        conn.close()
        return

    # 1. Normalisasi Bobot (W_j = w_j / sum(w))
    total_bobot = sum(k['bobot'] for k in kriteria)
    bobot_norm = {}
    for k in kriteria:
        w = k['bobot'] / total_bobot if total_bobot > 0 else 0
        # Pangkat negatif jika cost, positif jika benefit
        bobot_norm[k['id']] = -w if k['jenis'] == 'cost' else w

    # 2. Hitung Vektor S tiap alternatif
    hasil_list = []
    for s in suppliers:
        nilai_rows = conn.execute("""
            SELECT p.kriteria_id, sp.nilai_angka 
            FROM penilaian p 
            JOIN skala_penilaian sp ON p.skala_id = sp.id 
            WHERE p.supplier_id = ?
        """, (s['id'],)).fetchall()
        nilai_map = {r['kriteria_id']: r['nilai_angka'] for r in nilai_rows}

        vektor_s = 1.0
        for k in kriteria:
            x_ij = nilai_map.get(k['id'], 1) # Default 1 jika kriteria baru belum diisi
            vektor_s *= (x_ij ** bobot_norm[k['id']])
        hasil_list.append({'supplier_id': s['id'], 'vektor_s': vektor_s})

    # 3. Hitung Vektor V & Peringkat
    total_s = sum(item['vektor_s'] for item in hasil_list)
    for item in hasil_list:
        item['vektor_v'] = item['vektor_s'] / total_s if total_s > 0 else 0

    hasil_list.sort(key=lambda x: x['vektor_v'], reverse=True)

    # Pembagian 3 Kelas Berlabel Berdasarkan Kuantil Peringkat (Top 33% = Sangat Layak, Mid = Layak, Bottom = Dipertimbangkan)
    n = len(hasil_list)
    for rank, item in enumerate(hasil_list, start=1):
        if rank <= n // 3:
            label = 'Sangat Layak'
        elif rank <= (2 * n) // 3:
            label = 'Layak'
        else:
            label = 'Dipertimbangkan'

        existing = conn.execute("SELECT label_manual_narasumber FROM hasil_wp WHERE supplier_id=?", (item['supplier_id'],)).fetchone()
        manual_lbl = existing['label_manual_narasumber'] if existing else None

        # Simulasi 10 keputusan manual narasumber untuk data S01..S10
        if seed_narasumber and item['supplier_id'] <= 10:
            manual_lbl = label if item['supplier_id'] != 4 else ('Layak' if label == 'Sangat Layak' else 'Sangat Layak')

        conn.execute("""
            INSERT INTO hasil_wp (supplier_id, vektor_s, vektor_v, peringkat, label_kelas, label_manual_narasumber)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(supplier_id) DO UPDATE SET
                vektor_s=excluded.vektor_s,
                vektor_v=excluded.vektor_v,
                peringkat=excluded.peringkat,
                label_kelas=excluded.label_kelas
        """, (item['supplier_id'], item['vektor_s'], item['vektor_v'], rank, label, manual_lbl))

    conn.commit()
    conn.close()

def get_ml_dataset():
    conn = get_db()
    kriteria = conn.execute("SELECT id, kode_kriteria FROM kriteria ORDER BY id ASC").fetchall()
    suppliers = conn.execute("""
        SELECT s.id, s.kode_supplier, s.nama_supplier, h.label_kelas, h.label_manual_narasumber 
        FROM suppliers s JOIN hasil_wp h ON s.id = h.supplier_id ORDER BY s.id ASC
    """).fetchall()

    rows = []
    for s in suppliers:
        nilai_rows = conn.execute("""
            SELECT p.kriteria_id, sp.nilai_angka 
            FROM penilaian p JOIN skala_penilaian sp ON p.skala_id = sp.id 
            WHERE p.supplier_id = ?
        """, (s['id'],)).fetchall()
        nmap = {r['kriteria_id']: r['nilai_angka'] for r in nilai_rows}
        row = {k['kode_kriteria']: nmap.get(k['id'], 1) for k in kriteria}
        row['label'] = s['label_kelas']
        row['manual'] = s['label_manual_narasumber']
        row['kode'] = s['kode_supplier']
        row['nama'] = s['nama_supplier']
        rows.append(row)
    conn.close()
    return pd.DataFrame(rows), [k['kode_kriteria'] for k in kriteria]

def train_and_evaluate(test_size_val=0.30, random_state_val=172):
    df, feature_cols = get_ml_dataset()
    X = df[feature_cols].values
    y = df['label'].values
    classes = sorted(list(set(y)))

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=test_size_val, random_state=random_state_val, stratify=y)

    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_test_sc = scaler.transform(X_test)

    # Model 1: Backpropagation (MLPClassifier)
    mlp = MLPClassifier(hidden_layer_sizes=(16, 8), max_iter=1000, random_state=random_state_val)
    mlp.fit(X_train_sc, y_train)
    y_pred_mlp = mlp.predict(X_test_sc)

    # Model 2: Decision Tree
    dt = DecisionTreeClassifier(max_depth=5, random_state=random_state_val)
    dt.fit(X_train, y_train)
    y_pred_dt = dt.predict(X_test)

    def calc_metrics(y_true, y_pred):
        acc = round(accuracy_score(y_true, y_pred) * 100, 2)
        prec, rec, f1, _ = precision_recall_fscore_support(y_true, y_pred, labels=classes, zero_division=0)
        cm = confusion_matrix(y_true, y_pred, labels=classes).tolist()
        per_class = []
        for i, c in enumerate(classes):
            per_class.append({
                'kelas': c,
                'precision': round(prec[i] * 100, 2),
                'recall': round(rec[i] * 100, 2),
                'f1': round(f1[i] * 100, 2)
            })
        return {'accuracy': acc, 'cm': cm, 'per_class': per_class}

    return {
        'classes': classes,
        'mlp': calc_metrics(y_test, y_pred_mlp),
        'dt': calc_metrics(y_test, y_pred_dt),
        'models': (mlp, dt, scaler, feature_cols)
    }

# --- ROUTES ---
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        uname = request.form['username']
        pwd = request.form['password']
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=? AND password=?", (uname, pwd)).fetchone()
        conn.close()
        if user:
            session['user_id'] = user['id']
            session['nama'] = user['nama_lengkap']
            session['role'] = user['role']
            return redirect(url_for('dashboard'))
        flash('Username atau password salah!')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    hasil = conn.execute("""
        SELECT s.kode_supplier, s.nama_supplier, s.alamat, h.vektor_s, h.vektor_v, h.peringkat, h.label_kelas
        FROM hasil_wp h JOIN suppliers s ON h.supplier_id = s.id
        ORDER BY h.peringkat ASC
    """).fetchall()
    kriteria = conn.execute("SELECT * FROM kriteria").fetchall()
    total_bobot = sum(k['bobot'] for k in kriteria)
    conn.close()
    return render_template('dashboard.html', hasil=hasil, kriteria=kriteria, total_bobot=total_bobot)

@app.route('/export-csv')
def export_csv():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    rows = conn.execute("""
        SELECT h.peringkat, s.kode_supplier, s.nama_supplier, h.vektor_s, h.vektor_v, h.label_kelas
        FROM hasil_wp h JOIN suppliers s ON h.supplier_id = s.id ORDER BY h.peringkat ASC
    """).fetchall()
    conn.close()
    output = "Peringkat,Kode,Nama Supplier,Vektor S,Vektor V,Label Kelayakan\n"
    for r in rows:
        output += f"{r['peringkat']},{r['kode_supplier']},\"{r['nama_supplier']}\",{r['vektor_s']:.6f},{r['vektor_v']:.6f},{r['label_kelas']}\n"
    return Response(output, mimetype="text/csv", headers={"Content-disposition": "attachment; filename=laporan_peringkat_wp.csv"})

@app.route('/kriteria', methods=['GET', 'POST'])
def kelola_kriteria():
    if session.get('role') != 'admin':
        flash('Akses khusus Admin!')
        return redirect(url_for('dashboard'))
    conn = get_db()
    if request.method == 'POST':
        aksi = request.form.get('aksi')
        if aksi == 'tambah':
            kode = request.form['kode_kriteria']
            nama = request.form['nama_kriteria']
            jenis = request.form['jenis']
            bobot = float(request.form['bobot'])
            cur = conn.execute("INSERT INTO kriteria (kode_kriteria, nama_kriteria, jenis, bobot) VALUES (?,?,?,?)", (kode, nama, jenis, bobot))
            k_id = cur.lastrowid
            # Otomatis buat skala 1-5 untuk kriteria baru
            for idx in range(1, 6):
                ket = request.form.get(f'skala_{idx}', f'Skala Nilai {idx}')
                conn.execute("INSERT INTO skala_penilaian (kriteria_id, nilai_angka, keterangan) VALUES (?,?,?)", (k_id, idx, ket))
            conn.commit()
            hitung_wp_dan_simpan()
            flash('Kriteria baru ditambahkan & WP otomatis dihitung ulang!')
        elif aksi == 'update_bobot':
            for key, val in request.form.items():
                if key.startswith('bobot_'):
                    k_id = int(key.split('_')[1])
                    conn.execute("UPDATE kriteria SET bobot=? WHERE id=?", (float(val), k_id))
            conn.commit()
            hitung_wp_dan_simpan()
            flash('Bobot berhasil diperbarui & WP dihitung ulang!')
        elif aksi == 'hapus':
            k_id = int(request.form['kriteria_id'])
            conn.execute("DELETE FROM kriteria WHERE id=?", (k_id,))
            conn.commit()
            hitung_wp_dan_simpan()
            flash('Kriteria dihapus & WP dihitung ulang!')

    kriteria = conn.execute("SELECT * FROM kriteria ORDER BY id ASC").fetchall()
    skala = conn.execute("SELECT * FROM skala_penilaian ORDER BY kriteria_id, nilai_angka").fetchall()
    conn.close()
    return render_template('kriteria.html', kriteria=kriteria, skala=skala)

@app.route('/penilaian', methods=['GET', 'POST'])
def penilaian():
    if session.get('role') not in ['admin', 'penilai']:
        flash('Akses khusus Penilai/Admin!')
        return redirect(url_for('dashboard'))
    conn = get_db()
    kriteria = conn.execute("SELECT * FROM kriteria ORDER BY id ASC").fetchall()

    if request.method == 'POST':
        kode = request.form['kode_supplier']
        nama = request.form['nama_supplier']
        kontak = request.form['kontak']
        alamat = request.form['alamat']
        cur = conn.execute("INSERT INTO suppliers (kode_supplier, nama_supplier, kontak, alamat) VALUES (?,?,?,?)", (kode, nama, kontak, alamat))
        sup_id = cur.lastrowid

        for k in kriteria:
            skala_id = int(request.form[f"kriteria_{k['id']}"])
            conn.execute("INSERT INTO penilaian (supplier_id, kriteria_id, skala_id, user_id) VALUES (?,?,?,?)", (sup_id, k['id'], skala_id, session['user_id']))
        conn.commit()
        hitung_wp_dan_simpan()
        flash('Data supplier berhasil dinilai dan masuk peringkat WP!')

    skala_map = {}
    for k in kriteria:
        skala_map[k['id']] = conn.execute("SELECT * FROM skala_penilaian WHERE kriteria_id=? ORDER BY nilai_angka", (k['id'],)).fetchall()
    suppliers = conn.execute("SELECT * FROM suppliers ORDER BY id DESC LIMIT 15").fetchall()
    conn.close()
    return render_template('penilaian.html', kriteria=kriteria, skala_map=skala_map, suppliers=suppliers)

@app.route('/ml-evaluasi')
def ml_evaluasi():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    # Split 70:30 (Sesuai d4=2 genap) dan 80:20, random_state=172
    eval_70_30 = train_and_evaluate(test_size_val=0.30, random_state_val=172)
    eval_80_20 = train_and_evaluate(test_size_val=0.20, random_state_val=172)

    # Perbandingan dengan 10 keputusan manual narasumber
    df, feature_cols = get_ml_dataset()
    df_manual = df[df['manual'].notnull()].head(10)
    mlp, dt, scaler, _ = eval_70_30['models']

    perbandingan_narasumber = []
    cocok_mlp, cocok_dt = 0, 0
    for _, r in df_manual.iterrows():
        x_row = np.array([[r[c] for c in feature_cols]])
        p_mlp = mlp.predict(scaler.transform(x_row))[0]
        p_dt = dt.predict(x_row)[0]
        if p_mlp == r['manual']: cocok_mlp += 1
        if p_dt == r['manual']: cocok_dt += 1
        perbandingan_narasumber.append({
            'kode': r['kode'], 'nama': r['nama'],
            'wp_label': r['label'], 'manual': r['manual'],
            'pred_mlp': p_mlp, 'pred_dt': p_dt
        })

    return render_template('ml_evaluasi.html', e70=eval_70_30, e80=eval_80_20,
                           narasumber=perbandingan_narasumber, cocok_mlp=cocok_mlp, cocok_dt=cocok_dt)

@app.route('/mode-pengguna', methods=['GET', 'POST'])
def mode_pengguna():
    conn = get_db()
    kriteria = conn.execute("SELECT * FROM kriteria ORDER BY id ASC").fetchall()
    skala_map = {k['id']: conn.execute("SELECT * FROM skala_penilaian WHERE kriteria_id=? ORDER BY nilai_angka", (k['id'],)).fetchall() for k in kriteria}
    hasil_prediksi = None

    if request.method == 'POST':
        eval_res = train_and_evaluate(test_size_val=0.30, random_state_val=172)
        mlp, dt, scaler, _ = eval_res['models']

        input_vals = []
        input_dict = {}
        for k in kriteria:
            val = int(request.form[f"k_{k['id']}"])
            input_vals.append(val)
            input_dict[k['kode_kriteria']] = val

        X_in = np.array([input_vals])
        pred_mlp = mlp.predict(scaler.transform(X_in))[0]
        pred_dt = dt.predict(X_in)[0]

        conn.execute("INSERT INTO log_prediksi (input_json, prediksi_mlp, prediksi_dt) VALUES (?,?,?)",
                     (json.dumps(input_dict), pred_mlp, pred_dt))
        conn.commit()
        hasil_prediksi = {'mlp': pred_mlp, 'dt': pred_dt, 'input': input_dict}

    conn.close()
    return render_template('mode_pengguna.html', kriteria=kriteria, skala_map=skala_map, hasil=hasil_prediksi)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)