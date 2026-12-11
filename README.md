# RPH Pintar — AI Web App (Render Free)

Aplikasi web responsif untuk telefon/tablet/komputer. Backend FastAPI menjalankan panggilan OpenAI Responses API secara terus dari pelayan. Frontend tidak meminta pengguna menyalin prompt.

## Fungsi utama
- Bahasa Melayu Tahun 2–6 dan Sejarah Tahun 4–6.
- Pangkalan data DSKP daripada lapan PDF yang dibekalkan pengguna, diimport dan dibenamkan dalam `data/rph.sqlite3`.
- Pemilihan SK/SP yang dipautkan kepada rekod DSKP; AI tidak dibenarkan mereka kod atau mengubah teks rasmi.
- Butang **JANA RPH LENGKAP DENGAN AI** membuat tiga panggilan backend berturutan: cadangan kurikulum (objektif/kriteria/PSA/PBD), pedagogi dan pelan PdP (langkah/BBM/pentaksiran). Pengguna tidak perlu menulis langkah PdP atau salin-tampal prompt.
- Semua komponen RPH boleh disunting sebelum eksport DOCX.
- Refleksi dan kehadiran tidak direka oleh AI.
- Draf dan profil disimpan dalam localStorage pelayar pada peranti pengguna.
- Pintu log masuk kata laluan melindungi penggunaan API awam.

## Penerbitan percuma melalui Render (tanpa terminal)
1. Muat turun ZIP projek ini dan ekstrak.
2. Dalam Chrome tablet, buka GitHub dan daftar/log masuk. Cipta repository baharu bernama `rph-pintar` (private disyorkan).
3. Pilih **Add file → Upload files**, muat naik semua fail dan folder daripada kandungan folder `rph-pintar` yang diekstrak. Pastikan `render.yaml`, `app.py`, `ai.py`, `kurikulum.py`, `exporter.py`, folder `static` dan `data/rph.sqlite3` berada di root repository. Tekan **Commit changes**.
4. Buka https://dashboard.render.com/ dan sambungkan akaun GitHub. Pilih **New → Blueprint**, pilih repository `rph-pintar`, kemudian deploy. Render membaca `render.yaml` dan membina perkhidmatan web percuma.
5. Semasa diminta mengisi nilai rahsia, masukkan `OPENAI_API_KEY` (API key akaun OpenAI anda) dan `RPH_APP_PASSWORD` (kata laluan unik untuk website). `SECRET_KEY` dijana automatik. Jangan kongsi API key dalam ChatGPT, GitHub atau kod frontend.
6. Tunggu deploy selesai. Render memberikan alamat `https://rph-pintar.onrender.com` (nama sebenar mungkin berubah jika sudah digunakan). Buka pautan, log masuk dengan kata laluan website dan mula bina RPH.

Jika Render tidak memaparkan pilihan Blueprint, pilih **New → Web Service**, sambungkan repository yang sama dan gunakan: Runtime Python; Build Command `pip install -r requirements.txt`; Start Command `uvicorn app:app --host 0.0.0.0 --port $PORT`. Tambahkan environment variables yang disenaraikan di bawah.

## Environment variables wajib
- `OPENAI_API_KEY`: rahsia API key OpenAI.
- `OPENAI_MODEL`: `gpt-4.1-mini` (boleh tukar kepada model lain yang menyokong Responses API dan Structured Outputs).
- `RPH_APP_PASSWORD`: kata laluan untuk akses website.
- `SECRET_KEY`: rahsia sesi; Render generateValue dalam Blueprint.
- `MAX_AI_CALLS_PER_DAY`: had permintaan harian (lalai 20; satu RPH lengkap menggunakan 3 panggilan).
- `MAX_OUTPUT_TOKENS`: had output AI (lalai 10000).

## Penting tentang pelan percuma dan data
- Render Free menghentikan perkhidmatan selepas 15 minit tanpa trafik. Lawatan pertama selepas tidur mengambil kira-kira satu minit untuk bangun.
- Pelan percuma tidak menyediakan persistent disk. Oleh itu DSKP disertakan sebagai pangkalan data SQLite read-only-secara-amalan di dalam pakej, manakala draf/profil disimpan pada localStorage tablet. Draf tidak disegerakkan ke peranti lain dan boleh hilang jika data pelayar dipadam. Eksport/backup DOCX disyorkan selepas setiap RPH penting.
- Jadual penggunaan AI disimpan pada SQLite hos dan boleh reset apabila deploy/instance diganti; had harian bukan perlindungan bil mutlak. Kata laluan akses mengurangkan risiko penyalahgunaan tetapi jangan kongsi URL/kata laluan secara terbuka.
- OpenAI API bukan percuma secara automatik. Caj penggunaan API berasingan mengikut akaun, model dan token. Tetapkan had penggunaan/billing di platform OpenAI.
- Jangan masukkan data peribadi atau sensitif murid.

## Kualiti sumber DSKP
Ekstrak DSKP disediakan daripada lapan fail PDF yang dimuat naik pengguna. Rekod SK/SP mengandungi halaman rujukan. Ekstraksi automatik bukan pengesahan rasmi; semak teks terhadap PDF asal sebelum penggunaan rasmi. Bagi BM Tahun 2, dua rekod SP 5.3.1/5.3.2 pada PDF halaman 52 tidak mempunyai kod SK yang jelas pada sumber dan tidak dipadankan secara automatik kepada SK rekaan.

## Jalankan secara setempat (pilihan)
`pip install -r requirements.txt` kemudian `uvicorn app:app --host 127.0.0.1 --port 8000`. Untuk ujian AI, tetapkan environment variables di atas.
