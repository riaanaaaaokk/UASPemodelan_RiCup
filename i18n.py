TEXTS = {
    "id": {
        "app_name": "Seminar & Conference Management",
        "skip_to_content": "Lewati ke konten",
        "nav_home": "Beranda",
        "nav_login": "Masuk",
        "nav_register": "Daftar",
        "nav_logout": "Keluar",
        "nav_dashboard": "Dashboard",
        "lang_label": "Bahasa",
        "login_title": "Masuk",
        "register_title": "Daftar Akun Peserta",
        "label_nama": "Nama lengkap",
        "label_email": "Email",
        "label_password": "Password",
        "label_nim_nip": "NIM/NIP",
        "label_no_telp": "No. telepon",
        "label_institusi": "Institusi",
        "btn_login": "Masuk",
        "btn_register": "Daftar",
        "msg_login_ok": "Selamat datang, {nama}.",
        "msg_login_fail": "Email atau password salah.",
        "msg_logout_ok": "Anda sudah keluar.",
        "msg_register_ok": "Pendaftaran berhasil. Silakan masuk.",
        "msg_email_taken": "Email sudah terdaftar.",
        "msg_field_required": "Nama, email, dan password wajib diisi.",
        "msg_forbidden": "Anda tidak punya akses ke halaman ini.",
        "msg_login_required": "Silakan masuk terlebih dahulu.",
        "home_title": "Daftar Kegiatan",
        "home_empty": "Belum ada kegiatan.",
        "nav_events": "Kegiatan", "nav_categories": "Kategori", "nav_speakers": "Narasumber",
        "nav_participants": "Peserta", "nav_registrations": "Pendaftaran",
        "nav_payments": "Pembayaran", "nav_my_registrations": "Pendaftaran saya",
        "nav_history": "Riwayat saya", "nav_notifications": "Notifikasi",
        "nav_unread": "{count} belum dibaca",
    },
    "en": {
        "app_name": "Seminar & Conference Management",
        "skip_to_content": "Skip to content",
        "nav_home": "Home",
        "nav_login": "Log in",
        "nav_register": "Register",
        "nav_logout": "Log out",
        "nav_dashboard": "Dashboard",
        "lang_label": "Language",
        "login_title": "Log in",
        "register_title": "Register Participant Account",
        "label_nama": "Full name",
        "label_email": "Email",
        "label_password": "Password",
        "label_nim_nip": "Student/Staff ID",
        "label_no_telp": "Phone number",
        "label_institusi": "Institution",
        "btn_login": "Log in",
        "btn_register": "Register",
        "msg_login_ok": "Welcome, {nama}.",
        "msg_login_fail": "Wrong email or password.",
        "msg_logout_ok": "You have logged out.",
        "msg_register_ok": "Registration successful. Please log in.",
        "msg_email_taken": "Email is already registered.",
        "msg_field_required": "Name, email, and password are required.",
        "msg_forbidden": "You do not have access to this page.",
        "msg_login_required": "Please log in first.",
        "home_title": "Event List",
        "home_empty": "No events yet.",
        "nav_events": "Events", "nav_categories": "Categories", "nav_speakers": "Speakers",
        "nav_participants": "Participants", "nav_registrations": "Registrations",
        "nav_payments": "Payments", "nav_my_registrations": "My registrations",
        "nav_history": "My history", "nav_notifications": "Notifications",
        "nav_unread": "{count} unread",
    },
}

DEFAULT_LANG = "id"
SUPPORTED_LANGS = tuple(TEXTS)


def get_lang(session):
    lang = session.get("lang", DEFAULT_LANG)
    return lang if lang in SUPPORTED_LANGS else DEFAULT_LANG


def translate(key, lang, **kwargs):
    """Ambil teks sesuai bahasa; jika tidak ada, pakai key mentah."""
    text = TEXTS.get(lang, TEXTS[DEFAULT_LANG]).get(key, key)
    return text.format(**kwargs) if kwargs else text
