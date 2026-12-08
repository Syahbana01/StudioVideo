# Hasil pengujian Video Processing Studio

Semua pengujian menggunakan `video_asli.mp4`, klip uji sintetis berdurasi 10 detik. Video sumber beresolusi 640 × 360, memiliki 240 frame, dan berjalan pada 24 FPS. Pengujian dijalankan pada Linux, Python 3.12, OpenCV 5.1.0, dan Streamlit 1.68.0.

| Fitur | Skenario yang diuji | Hasil |
| --- | --- | --- |
| Input dan informasi | Buka `video_asli.mp4` dan baca metadata serta frame pertama. | Resolusi 640 × 360, FPS 24, 240 frame, 10 detik. |
| Ekstraksi | Ambil frame nomor 1, 120, dan 240. Buka kembali PNG dan cocokkan piksel dengan frame sumber. | Tiga PNG cocok dengan sumber. |
| Grayscale | Konversi ke keabuan dan periksa kesamaan nilai ketiga kanal warna. | Kanal sama. Tersedia satu PNG dan satu MP4 hasil. |
| Kecerahan | Uji penambahan 25 dan pengurangan 40 tingkat intensitas. | Nilai rerata bergerak sesuai arah pengaturan. Tersedia PNG dan MP4 untuk +25. |
| Kontras | Atur faktor kontras menjadi 1,4 dan periksa perubahan intensitas. | Intensitas berubah sesuai pengaturan. Tersedia PNG dan MP4. |
| Perbedaan frame | Bandingkan frame 61 dan 62 dengan penghitungan absolut per piksel. Ekspor semua pasangan. | PNG cocok dengan selisih acuan. MP4 memuat 239 frame hasil. |
| Resize | Atur keluaran ke 480 × 270. | MP4 beresolusi 480 × 270 pada 24 FPS. |
| Rotasi | Uji hasil putaran 90°, 180°, dan 270° terhadap orientasi acuan. | Ketiga arah cocok. Resolusi menjadi 360 × 640 pada 90° dan 270°. |
| Flip | Cocokkan flip horizontal dan vertikal dengan pembalikan urutan piksel acuan. | Kedua arah cocok. Masing-masing menghasilkan MP4. |
| Potong video | Atur waktu mulai 2 detik dan selesai 6 detik. Uji juga waktu terbalik dan rentang yang tidak memuat frame. | Potongan memuat 96 frame atau 4 detik. Rentang tidak valid ditolak. |
| Watermark | Uji keempat sudut dengan dua ukuran. Simpan contoh teks **UAS TPM A2** pada sudut kanan bawah, skala 0,8. | Piksel yang berubah berada di sudut yang dipilih. |
| Penyimpanan | Dekode 12 MP4 hasil hingga frame terakhir dan periksa resolusi, FPS, serta jumlah frame. Bandingkan SHA-256 sumber sebelum dan sesudah. | Seluruh MP4 berhasil didekode. Berkas sumber tetap utuh. |

## Pemeriksaan antarmuka

Pengujian di Chromium mencakup unggah MP4 dari komputer, pemutaran sumber, penggunaan semua menu, perubahan parameter, pemutaran hasil, serta unduhan PNG dan MP4. Antarmuka menampilkan pesan saat file rusak, tiga nomor ekstraksi memuat duplikat, atau waktu mulai potongan melebihi waktu selesai.

## Daftar berkas hasil

| Pengolahan | Berkas |
| --- | --- |
| Ekstraksi | `frame_0001.png`, `frame_0120.png`, `frame_0240.png` |
| Grayscale, kecerahan, dan kontras | `frame_grayscale.png`, `frame_brightness.png`, `frame_contrast.png`, `hasil_grayscale.mp4`, `hasil_brightness.mp4`, `hasil_contrast.mp4` |
| Perbedaan frame | `beda_0061_0062.png`, `hasil_perbedaan_frame.mp4` |
| Resize | `hasil_resize_480x270.mp4` |
| Rotasi | `hasil_rotasi_90.mp4`, `hasil_rotasi_180.mp4`, `hasil_rotasi_270.mp4` |
| Flip | `hasil_flip_horizontal.mp4`, `hasil_flip_vertikal.mp4` |
| Potong | `hasil_potong.mp4` |
| Watermark | `hasil_watermark.mp4` |
