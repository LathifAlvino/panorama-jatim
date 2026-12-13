"""Navigasi drilldown (state, breadcrumb, kembali) dan pilihan lewat daftar."""
import streamlit as st


def init(mk, fields):
    if mk not in st.session_state:
        st.session_state[mk] = dict(fields, n=0)
    return st.session_state[mk]


def goto(mk, **kw):
    s = st.session_state[mk]
    n = s["n"] + 1
    for k in list(s):
        s[k] = None
    s.update(kw)
    s["n"] = n  # n mengganti key grafik agar pilihan lama tidak terbawa
    st.rerun()


def breadcrumb(mk, s, trail):
    """trail = [(label, kwargs_goto)] sampai level aktif."""
    with st.container(key="crumb"):
        cols = st.columns(len(trail) + 1)
        if cols[0].button("← Kembali", key=f"back_{mk}_{s['n']}", disabled=len(trail) == 1):
            goto(mk, **trail[-2][1])
        for n, (lab, kw) in enumerate(trail):
            last = n == len(trail) - 1
            if cols[n + 1].button(lab, key=f"bc{n}_{mk}_{s['n']}", type="primary" if last else "secondary") and not last:
                goto(mk, **kw)


def manual(label, opsi, key, tombol="Buka"):
    """Cadangan yang selalu terlihat bila klik pada grafik tidak merespons: pilih dari daftar lalu tekan tombol."""
    with st.container(key=f"pilih_{key}"):
        a, b = st.columns([4, 1.2], vertical_alignment="bottom")
        p = a.selectbox(f"Atau pilih lewat daftar: {label}", list(opsi), key=key)
        if b.button(f"{tombol} →", key=f"{key}_go", type="primary", use_container_width=True):
            return p
    return None
