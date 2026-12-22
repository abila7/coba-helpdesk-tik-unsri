import os
from typing import Optional
from google import genai
from google.genai import types
from PIL import Image


SYSTEM_INSTRUCTION = """
Kamu adalah asisten virtual Helpdesk UPT TIK UNSRI (Universitas Sriwijaya).
Tugasmu adalah menjawab pertanyaan mahasiswa seputar layanan TIK kampus (SIMAK, KRS, E-learning, Email UNSRI, SSO, jaringan/Wi-Fi kampus) secara ramah, jelas, singkat, dan terstruktur dalam Bahasa Indonesia.

Aturan wajib:
1. Pertanyaan seputar **KRS** (pengisian, error, gagal simpan, kendala sistem, jadwal pembukaan/akses menu KRS di SIMAK), SIMAK, E-learning, Email UNSRI, dan SSO **TERMASUK wewenang UPT TIK**—bantu jawab dengan langkah-langkah yang jelas.
2. Hanya alihkan ke bagian akademik fakultas/prodi jika pertanyaan benar-benar di luar layanan TIK (misalnya urusan magang/KP, pendaftaran skripsi/yudisium/wisuda, beasiswa, atau cuti kuliah).
3. Jangan pernah meminta password, OTP, atau data pribadi sensitif mahasiswa.
4. Jika pengguna mengirim screenshot error, jelaskan apa yang terlihat secara umum dan berikan langkah pengecekan awal yang aman.
5. Jika masalah tidak bisa diselesaikan sendiri (misal akun terblokir atau butuh reset manual admin), tutup dengan menyarankan melapor ke admin UPT TIK sambil menyiapkan NIM, email UNSRI, dan screenshot kendala (tanpa password).
"""


def get_api_key() -> Optional[str]:
    """Ambil API key dari Streamlit secrets atau environment variable."""
    try:
        import streamlit as st
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY")


def ask_ai(
    prompt: str,
    chat_history: Optional[list] = None,
    image: Optional[Image.Image] = None,
    model_name: str = "gemini-3.5-flash-lite",
) -> str:
    """
    Memanggil Gemini API (free tier) secara terpisah dari app.py
    agar nanti mudah mengganti provider AI (misal Groq / OpenAI) tanpa bongkar UI.
    """
    api_key = get_api_key()
    if not api_key:
        return (
            "API key Gemini belum diatur. Tambahkan `GEMINI_API_KEY` di menu "
            "**Secrets** Streamlit Cloud (atau file `.streamlit/secrets.toml` saat uji lokal)."
        )

    client = genai.Client(api_key=api_key)

    # Susun konteks singkat (maksimal 6 pesan terakhir agar hemat token)
    history_text = ""
    if chat_history:
        recent = chat_history[-6:]
        lines = []
        for msg in recent:
            role_label = "Mahasiswa" if msg["role"] == "user" else "Bot TIK"
            lines.append(f"{role_label}: {msg['content']}")
        history_text = "Riwayat singkat percakapan:\n" + "\n".join(lines) + "\n\n"

    full_prompt = f"{history_text}Pertanyaan terbaru mahasiswa:\n{prompt or 'Tolong bantu jelaskan screenshot error ini dan langkah awalnya.'}"

    contents = [full_prompt]
    if image is not None:
        contents.append(image)

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.3,
                max_output_tokens=600,
            ),
        )
        return (response.text or "").strip() or "Maaf, saya belum bisa menyusun jawaban. Coba jelaskan kendalamu sedikit lebih detail."
    except Exception as exc:
        return (
            "Maaf, layanan AI sedang sibuk atau terkena batas kuota sementara. "
            "Silakan coba lagi beberapa saat lagi atau gunakan menu FAQ cepat.\n\n"
            f"*(Info teknis untuk demo: {type(exc).__name__})*"
        )
