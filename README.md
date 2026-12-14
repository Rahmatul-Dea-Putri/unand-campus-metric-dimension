# Dimensi Metrik Graf Jaringan Pipa Air Universitas Andalas

Kelompok 16 — Departemen Matematika dan Sains Data, FMIPA Universitas Andalas.

## Deskripsi
Repositori ini berisi data graf (105 simpul, 225 sisi), kode Python untuk
menentukan dimensi metrik menggunakan Integer Linear Programming (ILP),
perbandingan dengan metode greedy, pencarian basis alternatif, serta visualisasi
sebaran sensor.

## Hasil Utama
- Jumlah simpul: 105
- Jumlah sisi: 225
- Diameter graf: 12
- Dimensi metrik: 8
- Basis sensor (W): A5, A7, D3, E2, H3, N1, O1, R4
- Basis alternatif ditemukan: 3 basis berukuran 8

## Versi Perangkat Lunak
- Python 3.13.18
- NetworkX 3.7
- SciPy 1.16.3
- Matplotlib 3.10.0
- Pandas 2.2.3
- NumPy 2.4.6

## Cara Menjalankan
pip install -r requirements.txt
python main.py

## Data
- nodes.csv — daftar 105 gedung
- edges.csv — daftar 225 sisi (hubungan langsung antargedung)

## Lisensi
Untuk keperluan akademik.