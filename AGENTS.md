# Auto-sync GitHub

- Setiap kali membuka projek ini, jalankan `git pull origin main` dulu.
- Setiap kali selesai mengedit atau menambah file, langsung jalankan `git add .`, `git commit -m "auto update"`, dan `git push origin main`.
- Jangan tanya lagi; lakukan langsung.
- Jika tidak ada perubahan yang ter-stage, jangan membuat commit kosong.
- Gunakan `scripts/open-project.sh` untuk `git pull origin main`.
- Gunakan `scripts/auto-update.sh` untuk `git add .`, `git commit -m "auto update"`, dan `git push origin main`.
- Jangan commit `.env`, secret, token, API key, password, atau `ayaka-qr.png` milik pengguna.
