import customtkinter as ctk
import mysql.connector
from tkinter import messagebox

# --- TEMA ---
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class AppPerpus(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("E-Perpus Pro - Sistem Stok Otomatis")
        self.geometry("1150x750")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR ---
        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        ctk.CTkLabel(self.sidebar, text="E-PERPUS", font=("Arial", 26, "bold"), text_color="#3b8ed0").pack(pady=40)

        self.btn_dash = self.buat_menu("📊 Dashboard", self.buka_dashboard)
        self.btn_cari = self.buat_menu("🔍 Cari Buku", self.buka_cari)
        self.btn_pinjam = self.buat_menu("📤 Pinjam Buku", self.buka_pinjam)
        self.btn_kembali = self.buat_menu("📥 Pengembalian", self.buka_kembali)
        self.btn_buku = self.buat_menu("📚 Tambah Buku", self.buka_buku)
        self.btn_siswa = self.buat_menu("👥 Tambah Siswa", self.buka_siswa)

        self.konten = ctk.CTkFrame(self, corner_radius=20, fg_color="#1a1a1a")
        self.konten.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        self.buka_dashboard()

    def buat_menu(self, teks, perintah):
        btn = ctk.CTkButton(self.sidebar, text=teks, height=45, fg_color="transparent", anchor="w", command=perintah)
        btn.pack(fill="x", padx=20, pady=5)
        return btn

    def bersihkan_layar(self, btn_aktif):
        for widget in self.konten.winfo_children(): widget.destroy()
        for b in [self.btn_dash, self.btn_pinjam, self.btn_kembali, self.btn_cari, self.btn_buku, self.btn_siswa]: 
            b.configure(fg_color="transparent")
        btn_aktif.configure(fg_color="#3b8ed0")

    def koneksi_db(self):
        try:
            return mysql.connector.connect(host="localhost", user="root", password="", database="perpustakaan_db")
        except: return None

    # --- 1. DASHBOARD REVISI (TAMPILAN STOK REAL-TIME) ---
    def buka_dashboard(self):
        self.bersihkan_layar(self.btn_dash)
        ctk.CTkLabel(self.konten, text="MONITORING STOK & PEMINJAMAN", font=("Poppins", 24, "bold"), text_color="#3b8ed0").pack(pady=(20, 10))

        # Tabel Pinjam
        ctk.CTkLabel(self.konten, text="📌 SISWA YANG BELUM MENGEMBALIKAN", font=("Arial", 13, "bold"), text_color="#e67e22").pack(anchor="w", padx=40)
        self.txt_pinjam = ctk.CTkTextbox(self.konten, width=850, height=200, font=("Consolas", 12), fg_color="#1e1e1e", border_color="#e67e22", border_width=1)
        self.txt_pinjam.pack(pady=(5, 15), padx=40)

        # Tabel Stok
        ctk.CTkLabel(self.konten, text="📊 STATUS GUDANG BUKU", font=("Arial", 13, "bold"), text_color="#27ae60").pack(anchor="w", padx=40)
        self.txt_stok = ctk.CTkTextbox(self.konten, width=850, height=200, font=("Consolas", 12), fg_color="#1e1e1e", border_color="#27ae60", border_width=1)
        self.txt_stok.pack(pady=(5, 15), padx=40)

        db = self.koneksi_db()
        if db:
            cur = db.cursor()
            # Ambil Data Pinjam
            cur.execute("SELECT p.id_pinjam, s.nama_siswa, b.judul, p.tgl_pinjam FROM peminjaman p JOIN siswa s ON p.nis=s.nis JOIN buku b ON p.kode_buku=b.kode_buku WHERE p.tgl_kembali IS NULL")
            self.txt_pinjam.insert("0.0", f"{'ID':<6} | {'NAMA SISWA':<25} | {'JUDUL BUKU':<30} | {'TGL PINJAM':<12}\n" + "="*80 + "\n")
            for r in cur.fetchall(): self.txt_pinjam.insert("end", f"{r[0]:<6} | {r[1]:<25} | {r[2]:<30} | {r[3]}\n")
            
            # Ambil Data Stok (Akan berubah otomatis saat kembali)
            cur.execute("SELECT kode_buku, judul, jumlah FROM buku")
            self.txt_stok.insert("0.0", f"{'KODE':<10} | {'JUDUL BUKU':<45} | {'SISA STOK':<10}\n" + "="*80 + "\n")
            for b in cur.fetchall():
                self.txt_stok.insert("end", f"{b[0]:<10} | {b[1]:<45} | {b[2]:<10}\n")
            db.close()

    # --- 2. PINJAM BUKU (MENGURANGI STOK BANYAK) ---
    def buka_pinjam(self):
        self.bersihkan_layar(self.btn_pinjam)
        ctk.CTkLabel(self.konten, text="Form Pinjam Buku", font=("Arial", 24, "bold")).pack(pady=20)
        nis_in = ctk.CTkEntry(self.konten, placeholder_text="NIS Siswa", width=400); nis_in.pack(pady=10)
        kb_in = ctk.CTkEntry(self.konten, placeholder_text="Kode Buku", width=400); kb_in.pack(pady=10)
        jml_in = ctk.CTkEntry(self.konten, placeholder_text="Jumlah Pinjam (Misal: 7)", width=400); jml_in.pack(pady=10)

        def proses():
            try:
                jumlah = int(jml_in.get())
                db = self.koneksi_db()
                if db:
                    cur = db.cursor()
                    cur.execute("SELECT jumlah FROM buku WHERE kode_buku = %s", (kb_in.get(),))
                    res = cur.fetchone()
                    if res and res[0] >= jumlah:
                        # Simpan Pinjaman
                        cur.execute("INSERT INTO peminjaman (nis, kode_buku, id_petugas, tgl_pinjam) VALUES (%s,%s,'P01',CURDATE())", (nis_in.get(), kb_in.get()))
                        # Potong Stok
                        cur.execute("UPDATE buku SET jumlah = jumlah - %s WHERE kode_buku = %s", (jumlah, kb_in.get()))
                        db.commit(); db.close(); messagebox.showinfo("Sukses", f"Berhasil Pinjam {jumlah} Buku!"); self.buka_dashboard()
                    else: messagebox.showerror("Gagal", "Stok tidak cukup!"); db.close()
            except: messagebox.showerror("Error", "Isi jumlah dengan angka!")

        ctk.CTkButton(self.konten, text="KONFIRMASI PINJAM", fg_color="green", width=400, height=45, command=proses).pack(pady=20)

    # --- 3. PENGEMBALIAN REVISI (STOK KEMBALI SEMULA) ---
    def buka_kembali(self):
        self.bersihkan_layar(self.btn_kembali)
        ctk.CTkLabel(self.konten, text="Form Pengembalian", font=("Arial", 24, "bold")).pack(pady=20)
        id_p = ctk.CTkEntry(self.konten, placeholder_text="Masukkan ID Pinjam", width=400); id_p.pack(pady=10)
        jml_k = ctk.CTkEntry(self.konten, placeholder_text="Jumlah yang dikembalikan (Misal: 7)", width=400); jml_k.pack(pady=10)

        def aksi():
            try:
                jumlah_balik = int(jml_k.get())
                db = self.koneksi_db()
                if db:
                    cur = db.cursor()
                    # Cari Kode Buku dari ID Pinjam
                    cur.execute("SELECT kode_buku FROM peminjaman WHERE id_pinjam = %s AND tgl_kembali IS NULL", (id_p.get(),))
                    res = cur.fetchone()
                    if res:
                        kode_buku = res[0]
                        # 1. Update Tanggal Kembali
                        cur.execute("UPDATE peminjaman SET tgl_kembali=CURDATE() WHERE id_pinjam=%s", (id_p.get(),))
                        # 2. Kembalikan Stok (Tambah lagi sesuai jumlah balik)
                        cur.execute("UPDATE buku SET jumlah = jumlah + %s WHERE kode_buku = %s", (jumlah_balik, kode_buku))
                        db.commit(); db.close(); messagebox.showinfo("Sukses", f"Stok Berhasil Kembali (+{jumlah_balik})!"); self.buka_dashboard()
                    else: messagebox.showerror("Gagal", "ID Pinjam tidak ditemukan atau sudah kembali!"); db.close()
            except: messagebox.showerror("Error", "Jumlah harus angka!")

        ctk.CTkButton(self.konten, text="PROSES PENGEMBALIAN", fg_color="orange", width=400, height=45, command=aksi).pack(pady=20)

    # --- FUNGSI PENDUKUNG ---
    def buka_siswa(self):
        self.bersihkan_layar(self.btn_siswa)
        ctk.CTkLabel(self.konten, text="Tambah Siswa", font=("Arial", 24, "bold")).pack(pady=20)
        nis = ctk.CTkEntry(self.konten, width=300, placeholder_text="NIS"); nis.pack(pady=5)
        nama = ctk.CTkEntry(self.konten, width=300, placeholder_text="Nama"); nama.pack(pady=5)
        def simpan():
            db = self.koneksi_db(); cur = db.cursor()
            cur.execute("INSERT INTO siswa (nis, nama_siswa) VALUES (%s,%s)", (nis.get(), nama.get()))
            db.commit(); db.close(); messagebox.showinfo("S", "Siswa Terdaftar")
        ctk.CTkButton(self.konten, text="Simpan", command=simpan).pack(pady=10)

    def buka_buku(self):
        self.bersihkan_layar(self.btn_buku)
        ctk.CTkLabel(self.konten, text="Tambah Buku", font=("Arial", 24, "bold")).pack(pady=20)
        kd = ctk.CTkEntry(self.konten, width=300, placeholder_text="Kode"); kd.pack(pady=5)
        jd = ctk.CTkEntry(self.konten, width=300, placeholder_text="Judul"); jd.pack(pady=5)
        st = ctk.CTkEntry(self.konten, width=300, placeholder_text="Stok Awal"); st.pack(pady=5)
        def simpan():
            db = self.koneksi_db(); cur = db.cursor()
            cur.execute("INSERT INTO buku (kode_buku, judul, jumlah) VALUES (%s,%s,%s)", (kd.get(), jd.get(), st.get()))
            db.commit(); db.close(); messagebox.showinfo("S", "Buku Tersimpan")
        ctk.CTkButton(self.konten, text="Simpan", command=simpan).pack(pady=10)

    def buka_cari(self):
        self.bersihkan_layar(self.btn_cari)
        ctk.CTkLabel(self.konten, text="Cari Buku", font=("Arial", 24, "bold")).pack(pady=20)
        e = ctk.CTkEntry(self.konten, placeholder_text="Judul..."); e.pack()
        t = ctk.CTkTextbox(self.konten, width=600, height=200); t.pack(pady=10)
        def cari():
            db = self.koneksi_db(); cur = db.cursor()
            cur.execute("SELECT * FROM buku WHERE judul LIKE %s", (f"%{e.get()}%",))
            t.delete("1.0", "end")
            for r in cur.fetchall(): t.insert("end", f"{r[1]} | Stok: {r[3]}\n")
            db.close()
        ctk.CTkButton(self.konten, text="Cari", command=cari).pack()

if __name__ == "__main__":
    app = AppPerpus()
    app.mainloop()