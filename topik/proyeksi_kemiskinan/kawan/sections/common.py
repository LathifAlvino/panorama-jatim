"""Navigasi drilldown (state, breadcrumb, kembali) yang dipakai kedua bagian."""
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
    st.session_state["pj_ke_atas"] = True
    st.rerun()


def breadcrumb(mk, s, trail):
    """trail = [(label, kwargs_goto)] sampai level aktif."""
    with st.container(key="crumb"):
        cols = st.columns(6, gap="small")
        if cols[0].button("← Kembali", key=f"back_{mk}_{s['n']}", disabled=len(trail) == 1, use_container_width=True):
            goto(mk, **trail[-2][1])
        for n, (lab, kw) in enumerate(trail):
            last = n == len(trail) - 1
            if cols[n + 1].button(lab, key=f"bc{n}_{mk}_{s['n']}", type="primary" if last else "secondary", use_container_width=True) and not last:
                goto(mk, **kw)


def manual(label, opsi, key):
    with st.expander("Pilih manual (jika klik pada grafik tidak merespons)"):
        p = st.selectbox(label, ["—"] + list(opsi), key=key)
        return None if p == "—" else p
