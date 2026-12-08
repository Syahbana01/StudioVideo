"""Video Processing Studio. Jalankan dengan python -m streamlit run app.py."""

from base64 import b64encode
from functools import partial
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import streamlit as st

from video_processing import (
    ambil_frame, balik, beda_frame, beri_watermark, ekspor_video, info_video,
    olah_frame, putar, rentang_potong, simpan_png, ubah_ukuran,
)

DIREKTORI = Path(__file__).parent
CONTOH = DIREKTORI / "pengujian" / "video_asli.mp4"
SAMPUL = DIREKTORI / "pengujian" / "frame_0120.png"
SUMBER = ("Unggah MP4", "Video uji bawaan")
MENU = (
    "Informasi video", "Ekstraksi frame", "Pengolahan frame", "Perbedaan frame",
    "Transformasi video", "Potong video", "Watermark",
)
GALAT = (ValueError, OSError, cv2.error)

st.set_page_config(page_title="Video Processing Studio", page_icon="🎬", layout="wide")
st.html(DIREKTORI / "ui.css")


@st.cache_data(show_spinner=False)
def gambar_sampul():
    if not SAMPUL.is_file():
        return ""
    return b64encode(SAMPUL.read_bytes()).decode("ascii")


def tampil_banner(ringkas):
    kelas = "studio-hero studio-hero-compact" if ringkas else "studio-hero"
    gambar = gambar_sampul() if not ringkas else ""
    visual = (
        f'<div class="studio-film" aria-hidden="true"><div class="studio-film-inner">'
        f'<img src="data:image/png;base64,{gambar}" alt=""></div></div>'
        if gambar else ""
    )
    deskripsi = (
        "<p>Ekstrak frame, olah gambar, dan simpan hasilnya sebagai video baru.</p>"
        if not ringkas else ""
    )
    judul = "Video Processing Studio" if ringkas else "Video Processing<br>Studio"
    st.html(
        f'<section class="{kelas}"><div>'
        '<p class="studio-hero-course">UAS TPM A2 · Teknik Pengolahan Multimedia</p>'
        f'<h1>{judul}</h1>{deskripsi}</div>{visual}</section>'
    )


def pilih_indeks(label, info, maksimum=None, nilai=1):
    batas = info.jumlah_frame if maksimum is None else maksimum
    return st.number_input(label, 1, batas, min(nilai, batas), step=1) - 1


def tampil_frame(frame, label, kolom=st):
    kolom.image(frame, channels="BGR", caption=label, width="stretch")


def tombol_png(frame, label, nama, kolom=st):
    kolom.download_button(label, simpan_png(frame), nama, "image/png", on_click="ignore")


def perbandingan(sebelum, sesudah):
    kiri, kanan = st.columns(2)
    tampil_frame(sebelum, "Sebelum", kiri.container(border=True))
    tampil_frame(sesudah, "Sesudah", kanan.container(border=True))


def tombol_ekspor(path, info, nama, pengaturan, *, olah=None, rentang=None, perbedaan=False):
    identitas = (st.session_state.sumber_id, nama, pengaturan)
    hasil = st.session_state.get("hasil")
    if hasil and hasil[0] != identitas:
        st.session_state.pop("hasil")
        hasil = None
    if st.button("Proses dan siapkan MP4", type="primary", key=f"proses_{nama}"):
        st.session_state.pop("hasil", None)
        progres = st.progress(0.0, text="Sedang mengolah video…")
        try:
            with TemporaryDirectory() as folder:
                tujuan = Path(folder) / nama
                ekspor_video(path, tujuan, info, olah, rentang, perbedaan,
                             progres=lambda nilai: progres.progress(nilai, text="Sedang mengolah video…"))
                hasil = (identitas, tujuan.read_bytes())
                st.session_state.hasil = hasil
        finally:
            progres.empty()
    if hasil:
        st.success("MP4 siap disimpan.")
        st.video(hasil[1], format="video/mp4", width=540)
        st.download_button("Simpan hasil MP4", hasil[1], nama, "video/mp4", on_click="ignore")


def ekstraksi(path, info):
    if info.jumlah_frame < 3:
        st.warning("Ekstraksi membutuhkan video dengan minimal tiga frame.")
        return
    st.caption("Pilih tiga nomor frame berbeda. Nomor frame dimulai dari 1.")
    kolom = st.columns(3)
    indeks = []
    for nomor, (panel, nilai) in enumerate(zip(kolom, (1, (info.jumlah_frame + 1) // 2, info.jumlah_frame)), 1):
        with panel:
            indeks.append(pilih_indeks(f"Nomor frame {nomor}", info, nilai=nilai))
    if len(set(indeks)) < 3:
        st.warning("Pilih tiga nomor frame yang berbeda.")
        return
    for panel, nomor in zip(kolom, indeks):
        frame = ambil_frame(path, nomor)
        tampil_frame(frame, f"Frame {nomor + 1} · {nomor / info.fps:.3f} detik", panel)
        tombol_png(frame, "Simpan PNG", f"frame_{nomor + 1:04d}.png", panel)


def pengolahan(path, info):
    indeks = pilih_indeks("Nomor frame pratinjau", info)
    kiri, kanan = st.columns(2)
    abu = kiri.checkbox("Grayscale")
    terang = kiri.slider("Kecerahan (brightness)", -100, 100, 0)
    kontras = kanan.slider("Kontras (contrast)", 0.2, 3.0, 1.0, 0.1)
    olah = partial(olah_frame, grayscale=abu, brightness=terang, contrast=kontras)
    asli = ambil_frame(path, indeks)
    hasil = olah(asli)
    perbandingan(asli, hasil)
    tombol_png(hasil, "Simpan frame hasil (PNG)", f"olah_frame_{indeks + 1:04d}.png")
    tombol_ekspor(path, info, "hasil_pengolahan_frame.mp4", (abu, terang, kontras), olah=olah)


def perbedaan_frame(path, info):
    if info.jumlah_frame < 2:
        st.warning("Perbandingan membutuhkan video dengan minimal dua frame.")
        return
    indeks = pilih_indeks("Nomor frame pertama", info, maksimum=info.jumlah_frame - 1)
    awal = ambil_frame(path, indeks)
    berikutnya = ambil_frame(path, indeks + 1)
    hasil = beda_frame(awal, berikutnya)
    for panel, frame, label in zip(
        st.columns(3), (awal, berikutnya, hasil),
        (f"Frame {indeks + 1}", f"Frame {indeks + 2}", "Selisih absolut"),
    ):
        tampil_frame(frame, label, panel)
    tombol_png(hasil, "Simpan perbedaan (PNG)", f"beda_{indeks + 1:04d}_{indeks + 2:04d}.png")
    st.caption("Ekspor MP4 menghitung selisih untuk semua pasangan frame berurutan.")
    tombol_ekspor(path, info, "hasil_perbedaan_frame.mp4", (), perbedaan=True)


def transformasi(path, info):
    jenis = st.radio("Jenis transformasi", ("Resize", "Rotasi", "Flip"), horizontal=True, key="jenis_transformasi")
    if jenis == "Resize":
        kiri, kanan = st.columns(2)
        lebar = kiri.number_input("Lebar hasil (piksel)", 2, 4096, min(4096, max(2, info.lebar // 2 * 2)), 2)
        tinggi = kanan.number_input("Tinggi hasil (piksel)", 2, 4096, min(4096, max(2, info.tinggi // 2 * 2)), 2)
        if lebar % 2 or tinggi % 2:
            st.warning("Gunakan lebar dan tinggi genap untuk ekspor H.264.")
            return
        olah = partial(ubah_ukuran, lebar=lebar, tinggi=tinggi)
        pengaturan = (lebar, tinggi)
        nama = f"hasil_resize_{lebar}x{tinggi}.mp4"
    elif jenis == "Rotasi":
        sudut = st.selectbox("Sudut searah jarum jam", (90, 180, 270), format_func=lambda nilai: f"{nilai}°")
        olah = partial(putar, sudut=sudut)
        pengaturan = (sudut,)
        nama = f"hasil_rotasi_{sudut}.mp4"
    else:
        arah = st.selectbox("Arah flip", ("Horizontal", "Vertikal"))
        olah = partial(balik, arah=arah)
        pengaturan = (arah,)
        nama = f"hasil_flip_{arah.lower()}.mp4"
    indeks = pilih_indeks("Nomor frame pratinjau", info)
    frame = ambil_frame(path, indeks)
    perbandingan(frame, olah(frame))
    tombol_ekspor(path, info, nama, pengaturan, olah=olah)


def potong(path, info):
    kiri, kanan = st.columns(2)
    awal = kiri.number_input("Waktu mulai (detik)", 0.0, info.durasi, 0.0, 0.1, "%.6f")
    akhir = kanan.number_input("Waktu selesai (detik)", 0.0, info.durasi, info.durasi, 0.1, "%.6f")
    mulai, batas = rentang_potong(info, awal, akhir)
    kiri, kanan = st.columns(2)
    tampil_frame(ambil_frame(path, 0), "Frame pertama video asli", kiri)
    tampil_frame(ambil_frame(path, mulai), f"Frame awal potongan · {mulai / info.fps:.3f} detik", kanan)
    st.caption(f"Potongan berisi {batas - mulai} frame · {(batas - mulai) / info.fps:.3f} detik.")
    tombol_ekspor(path, info, "hasil_potong.mp4", (mulai, batas), rentang=(mulai, batas))


def watermark(path, info):
    teks = st.text_input("Teks watermark", "UAS TPM A2", max_chars=72)
    kiri, kanan = st.columns(2)
    posisi = kiri.selectbox("Posisi", ("Atas kiri", "Atas kanan", "Bawah kiri", "Bawah kanan"), index=3)
    ukuran = kanan.slider("Skala ukuran teks", 0.3, 3.0, 0.8, 0.1)
    indeks = pilih_indeks("Nomor frame pratinjau", info)
    olah = partial(beri_watermark, teks=teks, posisi=posisi, ukuran=ukuran)
    frame = ambil_frame(path, indeks)
    perbandingan(frame, olah(frame))
    tombol_ekspor(path, info, "hasil_watermark.mp4", (teks, posisi, ukuran), olah=olah)


def pilih_sumber(nama):
    st.session_state.pilihan_sumber = nama


def pilih_menu(nama):
    st.session_state.menu_fitur = nama


def informasi_video(path, info):
    pratinjau, tindakan = st.columns([1.9, 1], gap="medium")
    with pratinjau, st.container(key="studio_preview"):
        st.header("Informasi video")
        st.video(str(path), format="video/mp4", width="stretch")
        with st.expander("Lihat frame pertama"):
            tampil_frame(ambil_frame(path, 0), "Frame pertama")
    with tindakan, st.container(key="studio_actions"):
        st.subheader("Mulai mengolah")
        for nama, penjelasan in (
            ("Ekstraksi frame", "Ambil tiga cuplikan dan simpan sebagai PNG."),
            ("Pengolahan frame", "Atur grayscale, kecerahan, atau kontras."),
            ("Potong video", "Tentukan waktu mulai dan selesai."),
        ):
            st.button(nama, key=f"pintasan_{nama}", on_click=pilih_menu,
                      args=(nama,), width="stretch")
            st.caption(penjelasan)


def aplikasi():
    with st.sidebar:
        st.html('<div class="studio-brand"><span class="studio-brand-mark" aria-hidden="true">'
                '▶</span><span>Studio Video</span></div>')
        st.header("Sumber video")
        sumber = st.radio("Pilih sumber", SUMBER, index=1, label_visibility="collapsed",
                          key="pilihan_sumber")
        unggahan = None
        if sumber == "Unggah MP4":
            unggahan = st.file_uploader(
                "Pilih satu video MP4 (maks. 200 MB)", type=["mp4"],
            )
            st.caption("Seret file MP4 ke kotak unggah atau pilih lewat tombolnya.")
        st.header("Alat pengolahan")
        menu = st.radio("Pilih fitur", MENU, label_visibility="collapsed", key="menu_fitur")
    tampil_banner(menu != "Informasi video")

    sumber_id = "contoh" if sumber == "Video uji bawaan" else (unggahan.file_id if unggahan else None)
    if sumber_id != st.session_state.get("sumber_id"):
        st.session_state.pop("hasil", None)
        st.session_state.pop("info", None)
        folder_lama = st.session_state.pop("folder_sumber", None)
        if folder_lama:
            folder_lama.cleanup()
        st.session_state.sumber_id = sumber_id
    if sumber_id is None:
        with st.container(key="studio_entry"):
            st.subheader("Pilih video untuk memulai")
            st.write("Unggah MP4 dari panel kiri atau gunakan klip uji yang disertakan.")
            st.button("Coba video bawaan", type="primary", on_click=pilih_sumber, args=(SUMBER[1],))
        return

    if unggahan is None:
        path, nama_sumber = CONTOH, CONTOH.name
    else:
        if Path(unggahan.name).suffix.lower() != ".mp4":
            raise ValueError("Pilih video dengan ekstensi .mp4.")
        folder = st.session_state.get("folder_sumber")
        if folder is None:
            folder = TemporaryDirectory()
            (Path(folder.name) / "input.mp4").write_bytes(unggahan.getbuffer())
            st.session_state.folder_sumber = folder
        path, nama_sumber = Path(folder.name) / "input.mp4", unggahan.name
    if "info" not in st.session_state:
        st.session_state.info = info_video(path)
    info = st.session_state.info
    st.html(f'<div class="studio-source">Sumber · {escape(nama_sumber)}</div>')
    with st.container(key="studio_metrics"):
        for panel, (label, nilai) in zip(st.columns(4), (
            ("Resolusi", f"{info.lebar} × {info.tinggi}"), ("FPS", f"{info.fps:g}"),
            ("Jumlah frame", str(info.jumlah_frame)), ("Durasi", f"{info.durasi:.2f} detik"),
        )):
            panel.metric(label, nilai)
    if menu == "Informasi video":
        informasi_video(path, info)
    else:
        st.header(menu)
        fungsi = dict(zip(MENU[1:], (ekstraksi, pengolahan, perbedaan_frame, transformasi, potong, watermark)))
        fungsi[menu](path, info)


try:
    aplikasi()
except GALAT as masalah:
    st.error(str(masalah))
