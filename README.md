# Pasukan Apps (Django)

Aplikasi dokumentasi gudang (Inbound/Outbound) berbasis Django, meniru aplikasi pada video:
form pengiriman + 12 slot foto (kamera), Master PIC + tanda tangan digital, History dengan
Edit / Lihat PDF / Download / Hapus, PDF laporan otomatis, dan Bagikan (WhatsApp/Gmail) + ZIP.

## Menjalankan
```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```
Buka `http://IP-KOMPUTER:8000` dari HP (satu Wi-Fi). Catatan: kamera & tombol Bagikan (Web Share)
di HP butuh **HTTPS** — untuk produksi taruh di belakang Nginx + sertifikat, atau uji lewat tunnel HTTPS.

Opsional: `python manage.py createsuperuser` lalu buka `/admin/` untuk mengelola data.

## Yang perlu Anda sesuaikan (`core/models.py`)
- `PHOTO_SLOTS`: label & slot wajib. Label slot 7 saya tebak karena tidak terbaca jelas di video.
- `VEHICLE_TYPES`, `PLANTS`: daftar pilihan (Plant selain CIKARANG hanya contoh).
- Logo/splash: ganti blok `.logo-box` di `templates/core/index.html` dengan `<img>` logo asli;
  logo di PDF: tambahkan di `core/pdf.py`.

## Struktur
- `core/views.py` API JSON (PIC, laporan, PDF, ZIP) · `core/pdf.py` generator PDF (ReportLab)
- `core/static/core/app.js|css` tampilan mobile satu halaman
- `core/tests.py` tes alur lengkap (`python manage.py test`)

## Belum ada (sengaja, karena tidak tampak di video)
Login/hak akses pengguna. Tambahkan `django.contrib.auth` + `@login_required` bila dipakai banyak orang.
