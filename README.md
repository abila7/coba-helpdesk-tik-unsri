# Chatbot Helpdesk UPT TIK UNSRI (Versi Sederhana)

Prototipe chatbot berbasis **Python + Streamlit** dengan alur **3 lapis hemat biaya** dan **Gemini API (free tier)**, siap di-upload ke GitHub dan di-deploy gratis ke **Streamlit Community Cloud**.

## Isi Folder
- `app.py` — Antarmuka chat Streamlit + logika 3 lapis (Guardrail, FAQ Statis, Cache + TTL, Fallback AI).
- `llm_client.py` — Koneksi terpisah ke Gemini API (*free tier*), mudah diganti ke provider lain nanti.
- `faq.json` — Daftar FAQ/SOP statis non-sensitif dan kata kunci pengalihan ke fakultas.
- `requirements.txt` — Daftar library Python.

## Cara Deploy Gratis (Tanpa Install Berat di Laptop)

1. **Ambil API Key Gratis Gemini**
   - Buka Google AI Studio (`https://aistudio.google.com/`), buat API key gratis.
   - **Jangan pernah** menulis atau meng-upload API key ini ke GitHub.

2. **Upload ke GitHub**
   - Buat repository baru di GitHub (misalnya `helpdesk-tik-unsri`).
   - Upload 4 file: `app.py`, `llm_client.py`, `faq.json`, `requirements.txt` (plus `README.md` ini jika mau).

3. **Deploy ke Streamlit Community Cloud**
   - Buka `https://share.streamlit.io/` lalu login dengan GitHub.
   - Klik **New app** → pilih repository `helpdesk-tik-unsri` → Main file path: `app.py`.
   - Sebelum klik Deploy, buka **Advanced settings** → **Secrets**, lalu isi:
     ```toml
     GEMINI_API_KEY = "MASUKKAN_API_KEY_KAMU_DI_SINI"
     ```
   - Klik **Deploy**. Tunggu beberapa menit sampai link web aktif muncul dan siap ditunjukkan ke dosen PA / kakak pembimbing!

## Cara Menguji 3 Lapis Saat Demo
1. **Lapisan 0 (Guardrail → Fakultas):** Ketik `"cara daftar magang atau KP?"` → langsung dialihkan ke fakultas (0 token).
2. **Lapisan 0 (FAQ Statis):** Klik tombol cepat `"Reset Password E-learning"` → dijawab instan dari `faq.json` (0 token).
3. **Lapisan 2 → Lapisan 1 (AI → Cache):** Ketik pertanyaan baru/kompleks sekali (masuk ke **Fallback AI**), lalu ketik pertanyaan yang **sama persis** kedua kalinya → langsung dijawab dari **Cache Jawaban (0 token)**.
