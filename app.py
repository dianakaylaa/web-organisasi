import os
import time
import pymysql
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "kunci-rahasia-organisasi-2026")

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = int(os.environ.get("DB_PORT", 3306))
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = os.environ.get("DB_NAME", "db_organisasi")


def get_db():
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


def init_db():
    for _ in range(10):
        try:
            conn = get_db()
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS kegiatan (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        judul VARCHAR(150) NOT NULL,
                        tanggal VARCHAR(50) NOT NULL,
                        lokasi VARCHAR(120) NOT NULL,
                        deskripsi TEXT
                    )
                """)
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS presensi (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        nama VARCHAR(100) NOT NULL,
                        divisi VARCHAR(80) NOT NULL,
                        kegiatan_id INT NOT NULL,
                        status ENUM('Hadir', 'Izin', 'Sakit') DEFAULT 'Hadir',
                        waktu_catat TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (kegiatan_id) REFERENCES kegiatan(id) ON DELETE CASCADE
                    )
                """)
                cur.execute("SELECT COUNT(*) AS total FROM kegiatan")
                if cur.fetchone()["total"] == 0:
                    cur.executemany(
                        "INSERT INTO kegiatan (judul, tanggal, lokasi, deskripsi) VALUES (%s, %s, %s, %s)",
                        [
                            ("Rapat Koordinasi Bulanan", "Sabtu, 5 Des 2026 • 09.00 WIB", "Aula Sekretariat", "Evaluasi program kerja dan pembagian panitia akhir tahun."),
                            ("Kerja Bakti & Sosialisasi Lingkungan", "Minggu, 13 Des 2026 • 07.30 WIB", "Balai RW 04", "Pembersihan area taman dan edukasi pilah sampah warga."),
                            ("Pelatihan Desain & Publikasi Digital", "Jumat, 18 Des 2026 • 15.30 WIB", "Ruang Multimedia", "Workshop pembuatan poster kegiatan untuk tim humas.")
                        ]
                    )
            conn.close()
            break
        except Exception as e:
            print("Menunggu koneksi database...", e)
            time.sleep(3)


init_db()


@app.route("/")
def index():
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM kegiatan ORDER BY id DESC")
        daftar_kegiatan = cur.fetchall()
        cur.execute("""
            SELECT p.*, k.judul AS nama_kegiatan
            FROM presensi p
            JOIN kegiatan k ON p.kegiatan_id = k.id
            ORDER BY p.waktu_catat DESC
            LIMIT 30
        """)
        daftar_presensi = cur.fetchall()
    conn.close()
    return render_template("index.html", kegiatan=daftar_kegiatan, presensi=daftar_presensi)


@app.route("/absen", methods=["POST"])
def tambah_absen():
    nama = request.form.get("nama", "").strip()
    divisi = request.form.get("divisi", "").strip()
    kegiatan_id = request.form.get("kegiatan_id")
    status = request.form.get("status", "Hadir")

    if nama and divisi and kegiatan_id:
        conn = get_db()
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO presensi (nama, divisi, kegiatan_id, status) VALUES (%s, %s, %s, %s)",
                (nama, divisi, kegiatan_id, status),
            )
        conn.close()
        flash("Presensi berhasil dicatat!", "success")
    return redirect(url_for("index"))


@app.route("/kegiatan", methods=["POST"])
def tambah_kegiatan():
    judul = request.form.get("judul", "").strip()
    tanggal = request.form.get("tanggal", "").strip()
    lokasi = request.form.get("lokasi", "").strip()
    deskripsi = request.form.get("deskripsi", "").strip()

    if judul and tanggal and lokasi:
        conn = get_db()
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO kegiatan (judul, tanggal, lokasi, deskripsi) VALUES (%s, %s, %s, %s)",
                (judul, tanggal, lokasi, deskripsi),
            )
        conn.close()
        flash("Jadwal kegiatan baru berhasil ditambahkan!", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
