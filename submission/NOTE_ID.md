# Catatan 1 halaman: MEKAR Credit Copilot

Nama: Dicky Haarits Zairul
Untuk: Mekar Product Test, Opsi B (prototype AI)
Tanggal: 21 Desember 2026
Prototype: ritzey25.github.io/mekar-credit-copilot
Kode: github.com/ritzey25/mekar-credit-copilot

## Masalah dan pengguna

Penggunanya analis kredit Mekar. Untuk setiap pengajuan Pendanaan Invoice atau Koperasi, analis membaca 10 sampai 14 dokumen, sebagian besar scan, dengan nilai sampai Rp2 miliar per tiket. Ia mencocokkan nama, angka dan tanggal, mencari pemalsuan dan pendanaan ganda, lalu meminta mitra mengirim ulang yang kurang. Saya perkirakan 3 sampai 5 jam per paket (asumsi). Biaya terbesarnya satu fraud yang lolos: Agustus 2026 OJK memperingatkan pemalsuan dokumen dengan AI, dan POJK 40/2024 mewajibkan verifikasi dokumen.

## Kenapa AI cocok, dan di mana AI berhenti

Format dokumennya terlalu beragam untuk aturan tetap, jadi Gemini membaca setiap halaman menjadi field dan wajib mengutip teks yang dibacanya. Kode menjalankan semua pemeriksaan dan hitungan, lalu analis memutuskan. Copilot memberi rekomendasi tentang datanya, bukan kreditnya ("Data clear", "Needs clarification" atau "Possible fraud", beserta alasannya), dan rentang plafon konservatif yang dihitung kode dari laporan keuangan.

## Hasil pada contoh uji

Paket dummy mengikuti format dokumen asli dan berisi kesalahan yang saya tanam; salinan tanpa kesalahan (twin) mengukur alarm palsu.

| Ukuran | AI live ({{LIVE: model and runs}}) | Aturan saja (offline) |
|---|---|---|
| Kesalahan tertanam yang tertangkap | {{LIVE: recall}} | 18 dari 18 |
| Alarm palsu di 2 paket twin | {{LIVE: false flags}} | 0 |
| Field yang terbaca benar | {{LIVE: extraction accuracy}} | 100% (file kebenaran) |
| Waktu dan token per paket | {{LIVE: seconds}}, {{LIVE: tokens}} | tidak berlaku |

Di Pack I, copilot menemukan invoice yang sudah pernah didanai Mekar (tampil di samping catatan pendanaannya) dan instruksi teks putih di MOU yang tidak pernah sampai ke AI. Paket twin mendapat "Data clear" dan rentang plafon: Invoice Rp456 juta sampai Rp680 juta, Koperasi Rp845 juta sampai Rp1,352 miliar (pengajuan Rp1,5 miliar).

## Tiga risiko

1. Rasa aman palsu. Dokumen yang dipalsukan supaya saling cocok tetap lolos pemeriksaan silang, jadi "Data clear" tetap butuh cek registri, SLIK, FDC dan konfirmasi pembeli.
2. Salah baca dan prompt injection. Nilai baru dipakai kalau kutipannya ada di halaman itu (OCR untuk scan); teks tersembunyi dibuang dan dilaporkan; AI tidak menghitung atau memutuskan.
3. Data pribadi (UU PDP). KTP dan rekening koran keluar dari Indonesia saat dikirim ke API model. Produksi butuh tier berbayar tanpa training, perjanjian pemrosesan data, DPIA dan masking.

## Yang dibangun berikutnya

Mode bayangan pada 50 paket lama atau lebih, lalu cek registri dan biro kredit di balik cost gate (AHU, OSS, SLIK, FDC, PEFINDO), konfirmasi pembeli, parameter plafon dari kebijakan kredit Mekar, dan pra-cek oleh mitra. Usulan kecil: tambahkan laporan keuangan, aging pinjaman dan laporan RAT ke checklist Koperasi.

Asumsi: waktu per paket dan semua parameter plafon, NPL dan RAT adalah asumsi saya, bukan angka Mekar. Bantuan AI: Claude untuk riset, kode, UI dan draf; Gemini sebagai model di aplikasi. Keputusan produk dan pemeriksaan hasil saya lakukan sendiri.
