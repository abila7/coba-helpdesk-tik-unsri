import json
import re
import time
from pathlib import Path
from typing import Optional

import streamlit as st
from PIL import Image

from llm_client import ask_ai

# ==============================================================================
# KONFIGURASI HALAMAN
# ==============================================================================
st.set_page_config(
    page_title="Helpdesk UPT TIK UNSRI",
    page_icon="🎓",
    layout="centered",
)

FAQ_PATH = Path(__file__).parent / "faq.json"
CACHE_TTL_SECONDS = 60 * 60  # 60 menit (TTL cache jawaban umum)


@st.cache_data
def load_faq_data() -> dict:
    with open(FAQ_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def is_out_of_scope(text: str, non_tik_keywords: list[str]) -> bool:
    norm = normalize_text(text)
    padded = f" {norm} "
    for kw in non_tik_keywords:
        kw_norm = normalize_text(kw)
        if f" {kw_norm} " in padded:
            return True
    return False


def match_static_faq(text: str, faqs: list[dict]) -> Optional[dict]:
    norm = normalize_text(text)
    for faq in faqs:
        # Hindari pencocokan terlalu longgar bila ada kata pengecualian
        if any(normalize_text(ex) in norm for ex in faq.get("exclude_keywords", [])):
            continue
        if any(normalize_text(kw) in norm for kw in faq.get("keywords", [])):
            return faq
    return None


@st.cache_resource
def get_shared_cache() -> dict:
    """
    Cache sederhana di memori server agar pertanyaan umum yang sama
    dari mahasiswa berbeda tidak memakan kuota AI lagi selama TTL belum habis.
    (Tahap produksi bisa diganti ke Supabase / Firebase.)
    """
    return {}


def get_cached_answer(cache_key: str) -> Optional[str]:
    cache = get_shared_cache()
    entry = cache.get(cache_key)
    if not entry:
        return None
    if time.time() - entry["timestamp"] > CACHE_TTL_SECONDS:
        del cache[cache_key]
        return None
    return entry["answer"]


def set_cached_answer(cache_key: str, answer: str) -> None:
    cache = get_shared_cache()
    cache[cache_key] = {
        "answer": answer,
        "timestamp": time.time(),
    }


def render_layer_badge(layer_label: str) -> None:
    if st.session_state.get("show_layer_badges", True):
        st.caption(f"⚙️ Sumber jawaban: **{layer_label}**")


def process_question(prompt: str, uploaded_image: Optional[Image.Image] = None) -> tuple[str, str]:
    """
    Alur 3 Lapis Helpdesk UPT TIK UNSRI:
    - Lapisan 0a: Guardrail (pertanyaan di luar TIK -> arahkan ke fakultas/prodi)
    - Lapisan 0b: FAQ / SOP Statis (jawaban instan tanpa AI)
    - Lapisan 1 : Cache Jawaban + TTL (pertanyaan berulang -> 0 token AI)
    - Lapisan 2 : Fallback AI (Gemini API free tier, hanya untuk kasus baru/kompleks/gambar)
    """
    faq_data = load_faq_data()

    # Jika ada gambar -> langsung ke AI (tidak disimpan ke cache demi privasi)
    if uploaded_image is not None:
        answer = ask_ai(
            prompt=prompt,
            chat_history=st.session_state.messages[:-1],
            image=uploaded_image,
        )
        return answer, "Lapisan 2 — AI (Vision / Gambar tidak di-cache)"

    # Lapisan 0a: Guardrail ruang lingkup (di luar TIK)
    if is_out_of_scope(prompt, faq_data.get("non_tik_keywords", [])):
        answer = (
            "Mohon maaf, layanan terkait topik tersebut (seperti magang/KP, KRS manual, "
            "jadwal kuliah, atau beasiswa) **bukan wewenang UPT TIK**. "
            "Silakan berkoordinasi langsung dengan **bagian akademik fakultas atau program studi** masing-masing."
        )
        return answer, "Lapisan 0 — Guardrail (Diarahkan ke Fakultas • 0 token)"

    # Lapisan 0b: FAQ / SOP Statis
    matched_faq = match_static_faq(prompt, faq_data.get("faqs", []))
    if matched_faq:
        answer = f"**{matched_faq['title']}**\n\n{matched_faq['answer']}"
        return answer, "Lapisan 0 — FAQ / SOP Statis (0 token)"

    # Lapisan 1: Cek Cache Jawaban + TTL
    cache_key = normalize_text(prompt)
    cached_answer = get_cached_answer(cache_key)
    if cached_answer:
        return cached_answer, "Lapisan 1 — Cache Jawaban (TTL 60 mnt • 0 token)"

    # Lapisan 2: Fallback AI (Gemini API Free Tier)
    answer = ask_ai(
        prompt=prompt,
        chat_history=st.session_state.messages[:-1],
    )
    # Simpan ke cache hanya jika berhasil dan bukan pesan error teknis
    if answer and not answer.startswith("API key Gemini belum diatur") and "sedang sibuk atau terkena batas kuota" not in answer:
        set_cached_answer(cache_key, answer)

    return answer, "Lapisan 2 — Fallback AI (Gemini API • disimpan ke Cache)"


# ==============================================================================
# INISIALISASI SESI (TANPA LOGIN, HISTORI SESI AKTIF SAJA)
# ==============================================================================
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Halo! Saya asisten virtual **Helpdesk UPT TIK UNSRI**.\n\n"
                "Silakan pilih topik cepat di bawah atau ketik kendalamu langsung seputar "
                "**SIMAK, E-learning, Email UNSRI, atau SSO**. Kamu juga bisa melampirkan *screenshot* error "
                "(mohon tutup/jangan tampilkan password)."
            ),
            "layer": None,
        }
    ]

if "show_layer_badges" not in st.session_state:
    st.session_state.show_layer_badges = True

# ==============================================================================
# SIDEBAR RINGKAS (UNTUK DEMO KE DOSEN PA / PEMBIMBING)
# ==============================================================================
with st.sidebar:
    st.markdown("### ℹ️ Info Demo Sistem")
    st.session_state.show_layer_badges = st.toggle(
        "Tampilkan Label 3 Lapis",
        value=st.session_state.show_layer_badges,
        help="Matikan saat ingin melihat tampilan bersih mahasiswa.",
    )
    st.caption(
        "• **Lapisan 0:** Guardrail (arahkan ke fakultas) & FAQ statis\n"
        "• **Lapisan 1:** Cache jawaban sementara (TTL 60 mnt)\n"
        "• **Lapisan 2:** Fallback ke Gemini API (*free tier*)"
    )
    st.divider()
    st.caption(f"Jumlah jawaban di cache aktif: **{len(get_shared_cache())}**")
    if st.button("🔄 Chat Baru", use_container_width=True):
        st.session_state.messages = st.session_state.messages[:1]
        st.rerun()

# ==============================================================================
# HALAMAN UTAMA CHAT
# ==============================================================================
st.title("Helpdesk UPT TIK UNSRI")
st.caption("Asisten Layanan TIK Mahasiswa • Input teks & lampiran gambar (tanpa suara)")

faq_data = load_faq_data()

# Tampilkan riwayat percakapan sesi aktif
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("image") is not None:
            st.image(msg["image"], width=280)
        st.markdown(msg["content"])
        if msg.get("layer"):
            render_layer_badge(msg["layer"])

# Tombol cepat FAQ di awal percakapan (hanya saat belum ada chat tambahan)
pending_prompt = None
if len(st.session_state.messages) == 1:
    st.markdown("**Topik Cepat (FAQ Instan):**")
    cols = st.columns(2)
    for idx, faq in enumerate(faq_data.get("faqs", [])):
        if cols[idx % 2].button(faq["label"], key=f"faq_btn_{faq['id']}", use_container_width=True):
            pending_prompt = faq["label"]

# Lampiran gambar opsional (tanpa fitur rekam suara)
with st.expander("📎 Lampirkan Screenshot Error (opsional)", expanded=False):
    st.caption("Jangan unggah foto password, KTP, atau data sensitif lainnya. Gambar tidak disimpan di cache.")
    uploaded_file = st.file_uploader(
        "Pilih gambar (PNG/JPG)",
        type=["png", "jpg", "jpeg"],
        label_visibility="collapsed",
    )

# Input ketik utama
typed_prompt = st.chat_input("Ketik pertanyaan seputar SIMAK, e-learning, email UNSRI...")

active_prompt = pending_prompt or typed_prompt

if active_prompt or (uploaded_file is not None and typed_prompt is not None):
    image_obj = None
    if uploaded_file is not None:
        image_obj = Image.open(uploaded_file)

    user_text = active_prompt.strip() if active_prompt else ""
    user_msg = {"role": "user", "content": user_text or "(Mengirim screenshot error)"}
    if image_obj is not None:
        user_msg["image"] = image_obj
    st.session_state.messages.append(user_msg)

    with st.chat_message("user"):
        if image_obj is not None:
            st.image(image_obj, width=280)
        st.markdown(user_msg["content"])

    with st.chat_message("assistant"):
        with st.spinner("Memproses..."):
            reply_text, layer_label = process_question(user_text, image_obj)
        st.markdown(reply_text)
        render_layer_badge(layer_label)

    st.session_state.messages.append(
        {"role": "assistant", "content": reply_text, "layer": layer_label}
    )
    st.rerun()
