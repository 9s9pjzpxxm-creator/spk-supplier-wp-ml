-- 1. Tabel Users (Role: admin, penilai, pimpinan)
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    nama_lengkap VARCHAR(100) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK(role IN ('admin', 'penilai', 'pimpinan'))
);

-- 2. Tabel Alternatif (Supplier Bahan Baku UMKM)
CREATE TABLE suppliers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_supplier VARCHAR(10) UNIQUE NOT NULL,
    nama_supplier VARCHAR(100) NOT NULL,
    kontak VARCHAR(50),
    alamat TEXT
);

-- 3. Tabel Kriteria
CREATE TABLE kriteria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_kriteria VARCHAR(10) UNIQUE NOT NULL,
    nama_kriteria VARCHAR(100) NOT NULL,
    jenis VARCHAR(10) NOT NULL CHECK(jenis IN ('benefit', 'cost')),
    bobot REAL NOT NULL
);

-- 4. Tabel Skala Penilaian (Dipisah sesuai aturan 3NF)
CREATE TABLE skala_penilaian (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kriteria_id INTEGER NOT NULL,
    nilai_angka INTEGER NOT NULL,
    keterangan VARCHAR(100) NOT NULL,
    FOREIGN KEY (kriteria_id) REFERENCES kriteria(id) ON DELETE CASCADE
);

-- 5. Tabel Penilaian (Matriks Keputusan)
CREATE TABLE penilaian (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_id INTEGER NOT NULL,
    kriteria_id INTEGER NOT NULL,
    skala_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE CASCADE,
    FOREIGN KEY (kriteria_id) REFERENCES kriteria(id) ON DELETE CASCADE,
    FOREIGN KEY (skala_id) REFERENCES skala_penilaian(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- 6. Tabel Hasil Perhitungan WP & Pelabelan
CREATE TABLE hasil_wp (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_id INTEGER UNIQUE NOT NULL,
    vektor_s REAL NOT NULL,
    vektor_v REAL NOT NULL,
    peringkat INTEGER NOT NULL,
    label_kelas VARCHAR(30) NOT NULL,
    label_manual_narasumber VARCHAR(30) DEFAULT NULL,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE CASCADE
);

-- 7. Tabel Log Prediksi Mode Pengguna
CREATE TABLE log_prediksi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    input_json TEXT NOT NULL,
    prediksi_mlp VARCHAR(30) NOT NULL,
    prediksi_dt VARCHAR(30) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);