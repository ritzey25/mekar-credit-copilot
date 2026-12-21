# Dokumen strategi: MEKAR Credit Copilot

Nama: Dicky Haarits Zairul
Untuk: Mekar Product Test. Lampiran untuk catatan Opsi B, dan bisa dibaca sendiri sebagai dokumen Opsi A
Tanggal: 21 Desember 2026
Prototype: ritzey25.github.io/mekar-credit-copilot
Kode: github.com/ritzey25/mekar-credit-copilot

## 1. Masalah

Mekar mendanai invoice B2B dan pinjaman koperasi sampai Rp2 miliar per tiket. Statistik mekar.id per 13 November 2026 mencatat Rp432,3 miliar tersalurkan tahun ini ke 1.426 penerima dana, jadi tiketnya besar. Setiap pengajuan butuh 11 dokumen RIPLAY untuk Invoice atau 13 untuk Koperasi. Analis membacanya, mencocokkannya, mencari pemalsuan dan pendanaan ganda, lalu menulis memo.

Biayanya ada di tiga tempat. Waktu: saya perkirakan 3 sampai 5 jam kerja dokumen per paket, ditambah 1 sampai 2 putaran kirim ulang yang memakan beberapa hari. Kerugian: satu fraud Rp2 miliar dengan kerugian 60% bernilai sekitar Rp1,2 miliar, jauh di atas biaya jam kerja analis. Tren: OJK memperingatkan pemalsuan identitas dan dokumen dengan AI pada Agustus 2026, POJK 40/2024 mewajibkan verifikasi dokumen, dan TWP90 industri tercatat 5,93% pada Oktober 2026, di atas batas aman 5%.

Copilot ini menurunkan risiko yang sudah terlihat saat pengajuan. Ia tidak memprediksi usaha yang memburuk setelah dana cair.

## 2. Pengguna dan alur kerja

Pengguna utamanya analis kredit. Anti-fraud menerima eskalasi. Mitra hanya menerima permintaan dokumen dan tidak pernah melihat temuan fraud.

| Langkah | Hari ini | Dengan copilot | Siapa |
|---|---|---|---|
| 1. Unggah | File datang lewat berbagai kanal dan nama | Setiap file masuk ke slot checklist RIPLAY | Sistem |
| 2. Baca | Analis membaca setiap halaman | Gemini membaca field beserta halaman dan kutipannya; baris rekening koran diurai kode | AI dan kode |
| 3. Periksa | Cocokkan manual | Lebih dari 30 pemeriksaan di kode | Kode |
| 4. Tandai | Catatan di memo | Temuan dikelompokkan per akar masalah: Blocker, High, Medium, Info | Kode |
| 5. Putuskan | Memo ditulis dari nol | Rekomendasi data, rentang plafon dan draf memo; analis menerima atau override dengan kode alasan | Analis |

Di produksi ada enam langkah tambahan di belakang cost gate, mirip alur Camunda. Registri publik lebih dulu (AHU, OSS, ODS Kemenkop, Satgas PASTI, DTTOT, QR e-Faktur), lalu biro berbayar (SLIK, FDC, e-KYC Dukcapil, PEFINDO atau CLIK), lalu konfirmasi pembeli. Panggilan berbayar hanya jalan kalau paket tidak punya Blocker.

## 3. Desain solusi

Prinsipnya: AI membaca, kode memeriksa, analis memutuskan. Aturan tetap tidak bisa membaca ratusan format dokumen. Sebaliknya, satu panggilan model yang langsung "menyetujui" tidak bisa diaudit dan bisa mengarang angka.

Pemeriksaan di kode:

- kelengkapan dan format: slot RIPLAY, NIB 13 digit, NPWP 16 digit, SKDU masih berlaku, halaman pengesahan AD/ART
- identitas: digit NIK cocok dengan tanggal lahir dan jenis kelamin di KTP, setiap pengurus di akta terbaru punya KTP
- konsistensi: nama entitas sama di semua dokumen, pengurus di akta sama dengan susunan pengurus, KTP dan CV; variasi ejaan cukup ditandai Info
- invoice: pembeli sama dengan MOU, tanggal di dalam masa MOU, nilai di bawah batas MOU, jatuh tempo di dalam tenor, invoice belum pernah didanai Mekar
- keuangan: saldo berjalan rekening koran, pembayaran dari pembeli, pendapatan dibanding dana masuk, neraca seimbang, total aging Koperasi dibanding laporan keuangan, NPL, RAT tepat waktu
- integritas: teks tersembunyi dibuang sebelum AI membaca lalu dilaporkan, NIK dicocokkan dengan pemohon yang pernah ditolak

Pengaman. Nilai hanya dipakai kalau kutipannya ditemukan di halaman itu (lapisan teks, atau OCR Tesseract untuk scan). Kalau tidak, analis yang mengonfirmasi. Model tidak pernah menghitung. Temuan fraud tidak pernah masuk ke pesan untuk mitra, jadi pemalsu tidak belajar apa pun.

Rekomendasi data. "Possible fraud" muncul kalau ada Blocker atau sinyal fraud: pendanaan ganda, teks tersembunyi, baris rekening yang diedit, NIK tidak cocok, atau keterkaitan dengan pemohon yang ditolak. "Needs clarification" muncul kalau masih ada temuan High atau Medium, atau nilai yang belum dikonfirmasi. Selain itu "Data clear", yang tetap butuh cek eksternal sebelum komite.

Rentang plafon konservatif. Kode menghitung setiap batas dua kali, dengan parameter ketat dan parameter standar. Ujung bawah adalah batas ketat terendah, ujung atas batas standar terendah, dibulatkan ke bawah ke juta penuh. Untuk Invoice: 60% sampai 80% nilai invoice, 1 sampai 1,5 bulan omzet tahunan terendah dari 2 tahun, 1,5 sampai 2 kali rata-rata pembayaran pembeli per bulan, dan batas MOU. Untuk Koperasi: SHU terendah dari 2 tahun dibagi DSCR 1,5 sampai 1,25 sesuai tenor pengajuan dengan asumsi bunga flat 18%, dan 5% sampai 8% pinjaman anggota berstatus lancar. Kalau angka sumbernya diragukan, rentang tidak ditampilkan. Semua parameter ini asumsi saya, untuk diganti tim kredit Mekar. Untuk Koperasi saya menambahkan tiga dokumen di luar RIPLAY (laporan keuangan, aging pinjaman, laporan RAT), karena tanpa itu plafon tidak bisa dihitung.

## 4. Bukti dari prototype

Satu skrip membuat paket dummy yang mengikuti format dokumen asli, menanam kesalahan sebagai saklar, dan menulis kunci jawabannya. Paket twin tanpa kesalahan mengukur alarm palsu.

| Ukuran | AI live (gemini-helium, 1 run per paket) | Aturan saja (offline) |
|---|---|---|
| Kesalahan tertanam yang tertangkap (Pack I 10, Pack K 8) | 18 dari 18, 1 run | 18 dari 18 |
| Alarm palsu di paket twin | 0 | 0 |
| Field yang terbaca benar | 99,6% (98,4% sampai 100%) | 100% |
| Waktu dan token per paket | 38 sampai 128 detik, 23.700 sampai 32.200 token | tidak berlaku |

Biaya dan pilihan model: sekitar USD 0,10 sampai 0,16 per paket (token dikali USD 1,50 dan 7,50 per juta token input dan output). gemini-helium dipakai karena gemini-4-hydrogen tidak tersedia (503, permintaan tinggi) saat uji 21 Desember; kode otomatis pindah ke gemini-4-hydrogen bila gemini-helium gagal.

## 5. Ukuran keberhasilan dan rollout

| Jenis | Ukuran | Target |
|---|---|---|
| Keberhasilan | Menit kerja dokumen analis per paket; putaran kirim ulang | 50% lebih sedikit; paling banyak 1 putaran |
| Kualitas sebelum rilis | Recall untuk kesalahan Blocker dan High; akurasi field | 95% atau lebih; 98% atau lebih |
| Batas aman | Alarm palsu per paket bersih; override "hasil baca salah"; biaya dan waktu per paket | paling banyak 1; di bawah 5%; p95 USD 0,50 dan 2 menit |
| Hasil jangka panjang | Fraud yang ditemukan setelah pencairan; TWP90 pinjaman yang dibantu copilot | tidak lebih tinggi dari baseline |
| Berhenti | Satu fraud yang lolos padahal pemeriksaannya sudah ada | hentikan dan tinjau |

Rollout dimulai dengan mode bayangan selama 4 sampai 6 minggu: hasil copilot disembunyikan dan dibandingkan dengan memo analis, ditambah 50 paket lama yang diberi label oleh analis. Lalu mode Assist (Level 0) dengan tinjauan buta mingguan atas 20% paket. Setelah itu Level 1, dimulai dari permintaan dokumen otomatis. Persetujuan otomatis tidak pernah ada. Setiap langkah mencatat hash file, versi aturan dan model, input, output, biaya dan tindakan analis.

## 6. Risiko dan mitigasi

1. Dokumen yang dipalsukan supaya saling cocok. Tidak ada label "bersih". Ada pemeriksaan yang tidak bergantung pada tampilan halaman (aritmetika, riwayat invoice, pembayaran pembeli), cek eksternal sebelum jalur cepat, dan tinjauan buta.
2. Salah baca, nilai karangan dan prompt injection. Kutipan harus ada di halaman atau dikonfirmasi analis; teks tersembunyi dibuang dan dilaporkan; semua pemeriksaan dan hitungan ada di kode.
3. Data pribadi menurut UU PDP dan data yang keluar negeri. Tier berbayar tanpa training, perjanjian pemrosesan data, DPIA, masking dan aturan retensi. Prototype memakai data dummy.
4. Analis terlalu percaya. Rekomendasi hanya tentang data; setiap temuan butuh tindakan; alasan override dipantau.
5. Parameter plafon yang salah. Parameter dimiliki tim kredit; rentang selalu tampil bersama rumus dan batas pembatasnya.

## 7. Alternatif dan langkah berikutnya

AI robocall dan pengelompokan bucket penagihan tidak saya pilih untuk dibangun. Jumlah peminjam Mekar terlalu kecil untuk model routing, sebagian besar dana ada di pinjaman B2B, dan agen suara yang bernegosiasi menambah risiko perilaku pasar di mata OJK. Kalau dibutuhkan, lebih baik membeli produk vendor. OCR berbasis template plus aturan butuh satu template per format dan rusak saat format berubah. Satu panggilan model untuk setuju atau tolak tidak bisa diaudit.

Langkah berikutnya: langkah registri dan biro kredit, konfirmasi pembeli dan QR e-Faktur, pra-cek oleh mitra saat mengunggah, profil mitra terverifikasi untuk pengajuan berulang, paket bukti yang disamarkan untuk pemberi dana institusi, dan pemantauan setelah pencairan.

Asumsi: waktu per paket, tingkat kerugian, serta semua parameter plafon, NPL dan RAT. Bantuan AI: Claude membantu riset, kode, UI dan draf tulisan; Gemini adalah model di dalam aplikasi; keputusan produk dan pemeriksaan hasil saya lakukan sendiri. Sumber: statistik dan RIPLAY di mekar.id (13 November 2026), pernyataan OJK dan POJK 40/2024, statistik industri OJK (Oktober 2026).
