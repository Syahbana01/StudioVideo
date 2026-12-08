"""Fungsi pengolahan yang dipakai oleh aplikasi Streamlit."""

from contextlib import contextmanager
from dataclasses import dataclass
from math import ceil, isfinite
from pathlib import Path
import subprocess
import tempfile

import cv2
import imageio_ffmpeg
import numpy as np


@dataclass(frozen=True)
class InfoVideo:
    lebar: int
    tinggi: int
    fps: float
    jumlah_frame: int

    @property
    def durasi(self):
        return self.jumlah_frame / self.fps


@contextmanager
def buka_video(path):
    video = cv2.VideoCapture(str(path))
    try:
        if not video.isOpened():
            raise ValueError("Video gagal dibuka. Pilih file MP4 yang valid.")
        yield video
    finally:
        video.release()


def baca_frame(video):
    berhasil, frame = video.read()
    if not berhasil:
        raise ValueError("Frame tidak dapat dibaca. Periksa kondisi video sumber.")
    return frame


def info_video(path):
    with buka_video(path) as video:
        fps = video.get(cv2.CAP_PROP_FPS)
        jumlah = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
        if not isfinite(fps) or fps <= 0 or jumlah <= 0:
            raise ValueError("FPS atau jumlah frame tidak dapat dibaca.")
        tinggi, lebar = baca_frame(video).shape[:2]
        return InfoVideo(lebar, tinggi, fps, jumlah)


def ambil_frame(path, indeks):
    with buka_video(path) as video:
        if indeks and not video.set(cv2.CAP_PROP_POS_FRAMES, indeks):
            raise ValueError("Posisi frame tidak dapat ditemukan.")
        return baca_frame(video)


def simpan_png(frame):
    berhasil, data = cv2.imencode(".png", frame)
    if not berhasil:
        raise ValueError("Frame gagal dikodekan ke PNG.")
    return data.tobytes()


def olah_frame(frame, grayscale=False, brightness=0, contrast=1.0):
    if grayscale:
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    if brightness != 0 or contrast != 1.0:
        # Klip nilai negatif ke 0, tanpa memantulkannya menjadi positif.
        frame = np.clip(frame.astype(np.float32) * contrast + brightness, 0, 255)
        frame = frame.astype(np.uint8)
    if grayscale:
        frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
    return frame


def beda_frame(sebelum, sesudah):
    return cv2.absdiff(sebelum, sesudah)


def ubah_ukuran(frame, lebar, tinggi):
    tinggi_asal, lebar_asal = frame.shape[:2]
    mengecil = lebar <= lebar_asal and tinggi <= tinggi_asal
    metode = cv2.INTER_AREA if mengecil else cv2.INTER_LINEAR
    return cv2.resize(frame, (lebar, tinggi), interpolation=metode)


def putar(frame, sudut):
    kode_rotasi = {
        90: cv2.ROTATE_90_CLOCKWISE,
        180: cv2.ROTATE_180,
        270: cv2.ROTATE_90_COUNTERCLOCKWISE,
    }
    return cv2.rotate(frame, kode_rotasi[sudut])


def balik(frame, arah):
    kode_flip = {"Horizontal": 1, "Vertikal": 0}
    return cv2.flip(frame, kode_flip[arah])


def rentang_potong(info, awal, akhir):
    if not 0 <= awal < akhir <= info.durasi:
        raise ValueError("Waktu mulai harus lebih kecil dari waktu selesai dan berada dalam durasi video.")
    # Frame dimulai pada indeks/fps. Batas selesai tidak ikut disertakan.
    pertama = min(info.jumlah_frame, ceil(awal * info.fps - 1e-8))
    batas = min(info.jumlah_frame, ceil(akhir * info.fps - 1e-8))
    if pertama >= batas:
        raise ValueError("Rentang tersebut tidak memuat frame. Pilih rentang yang lebih panjang.")
    return pertama, batas


def beri_watermark(frame, teks, posisi, ukuran):
    if not teks.strip() or any(not " " <= karakter <= "~" for karakter in teks):
        raise ValueError("Masukkan teks watermark dengan huruf Latin dasar, angka, atau tanda baca.")
    jenis = cv2.FONT_HERSHEY_SIMPLEX
    tebal = max(1, round(ukuran * 2))
    (lebar_teks, tinggi_teks), garis_dasar = cv2.getTextSize(teks, jenis, ukuran, tebal)
    tinggi, lebar = frame.shape[:2]
    margin = max(4, round(min(lebar, tinggi) * 0.035))
    if lebar_teks + 2 * margin > lebar or tinggi_teks + garis_dasar + 2 * margin > tinggi:
        raise ValueError("Teks tidak muat. Perkecil ukuran atau pendekkan teks watermark.")
    x = lebar - lebar_teks - margin if posisi.endswith("kanan") else margin
    y = tinggi - garis_dasar - margin if posisi.startswith("Bawah") else tinggi_teks + margin
    hasil = frame.copy()
    cv2.putText(hasil, teks, (x, y), jenis, ukuran, (12, 12, 12), tebal + 2, cv2.LINE_AA)
    cv2.putText(hasil, teks, (x, y), jenis, ukuran, (255, 255, 255), tebal, cv2.LINE_AA)
    return hasil


def iter_hasil(path, mulai, selesai, olah, perbedaan):
    with buka_video(path) as video:
        if mulai and not video.set(cv2.CAP_PROP_POS_FRAMES, mulai):
            raise ValueError("Posisi awal video tidak dapat ditemukan.")
        if perbedaan:
            sebelumnya = baca_frame(video)
            mulai += 1
            for _ in range(mulai, selesai):
                sekarang = baca_frame(video)
                yield beda_frame(sebelumnya, sekarang)
                sebelumnya = sekarang
        else:
            for _ in range(mulai, selesai):
                yield olah(baca_frame(video))


def ekspor_video(path, tujuan, info, olah=None, rentang=None, perbedaan=False, progres=None):
    if tujuan.resolve() == Path(path).resolve():
        raise ValueError("Nama video hasil harus berbeda dari video sumber.")
    if olah is None:
        olah = lambda frame: frame
    mulai, selesai = rentang if rentang is not None else (0, info.jumlah_frame)
    jumlah = selesai - mulai - int(perbedaan)
    if not 0 <= mulai < selesai <= info.jumlah_frame or jumlah < 1:
        raise ValueError("Jumlah frame untuk video hasil tidak mencukupi.")

    with tempfile.TemporaryDirectory(dir=tujuan.parent) as folder:
        sementara = Path(folder) / "hasil.mp4"
        frames = iter_hasil(path, mulai, selesai, olah, perbedaan)
        try:
            pertama = next(frames)
            tinggi, lebar = pertama.shape[:2]
            perintah = [
                imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
                "-f", "rawvideo", "-pixel_format", "bgr24",
                "-video_size", f"{lebar}x{tinggi}", "-framerate", str(info.fps),
                "-i", "pipe:0", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "19",
                "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(sementara),
            ]
            with tempfile.TemporaryFile() as pesan:
                with subprocess.Popen(perintah, stdin=subprocess.PIPE, stderr=pesan) as ffmpeg:
                    try:
                        ffmpeg.stdin.write(pertama.tobytes())
                        for urutan, frame in enumerate(frames, start=2):
                            ffmpeg.stdin.write(frame.tobytes())
                            if progres and urutan % max(1, jumlah // 100) == 0:
                                progres(urutan / jumlah)
                    except BrokenPipeError:
                        pass
                    except BaseException:
                        ffmpeg.kill()
                        raise
                    finally:
                        try:
                            ffmpeg.stdin.close()
                        except BrokenPipeError:
                            pass
                    kode = ffmpeg.wait()
                if kode or not sementara.is_file() or sementara.stat().st_size == 0:
                    raise ValueError("Penyimpanan MP4 gagal. Periksa ruang disk dan dukungan encoder H.264.")
            sementara.replace(tujuan)
        finally:
            frames.close()
    if progres:
        progres(1.0)
