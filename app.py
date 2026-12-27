import os
import streamlit as st
import pandas as pd
from datetime import date, datetime
import database as db
import doc_parser

st.set_page_config(
    page_title="AcademicTrack – Portal Clienți & Administrare",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

db.init_db()


def get_admin_pin() -> str:
    env_pin = os.environ.get("ADMIN_PIN")
    if env_pin:
        return str(env_pin)
    try:
        return str(st.secrets["ADMIN_PIN"])
    except Exception:
        return "1234"


ADMIN_PIN = get_admin_pin()

st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%);
        color: white;
        padding: 1.5rem 2rem;
        border-radius: 14px;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 14px rgba(30, 58, 138, 0.15);
    }
    .main-header h1 {
        margin: 0;
        font-size: 1.85rem;
        font-weight: 700;
        color: white;
    }
    .main-header p {
        margin: 0.35rem 0 0 0;
        opacity: 0.92;
        font-size: 0.98rem;
    }
    .review-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #1E3A8A;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.9rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
    }
    .status-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 600;
        background-color: #DBEAFE;
        color: #1E3A8A;
    }
    .note-admin {
        background-color: #EFF6FF;
        border-left: 3px solid #1E3A8A;
        padding: 0.7rem 1rem;
        border-radius: 6px;
        margin-bottom: 0.6rem;
    }
    .note-client {
        background-color: #F1F5F9;
        border-left: 3px solid #0F766E;
        padding: 0.7rem 1rem;
        border-radius: 6px;
        margin-bottom: 0.6rem;
    }
</style>
""", unsafe_allow_html=True)

if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False
if "client_code" not in st.session_state:
    st.session_state.client_code = ""

with st.sidebar:
    st.markdown("### 🎓 AcademicTrack")
    st.caption("Portal transparent pentru urmărirea lucrărilor academice.")
    page = st.radio(
        "Navigare",
        ["🔍 Verifică lucrarea mea", "⭐ Recenzii clienți", "🔐 Panou Admin"],
        index=0,
    )
    st.divider()
    st.caption("💡 Coduri demo (dacă nu au fost șterse):")
    st.code("LIC-2026-01", language=None)
    st.code("DIS-2026-02", language=None)
    st.code("ESE-2026-03", language=None)
    st.caption("PIN Admin implicit: `1234`")

if page == "🔍 Verifică lucrarea mea":
    st.markdown("""
    <div class="main-header">
        <h1>Stadiul Lucrării Tale</h1>
        <p>Introdu codul unic primit după achitarea avansului pentru a vedea exclusiv progresul și situația lucrării tale.</p>
    </div>
    """, unsafe_allow_html=True)

    col_in, col_btn = st.columns([3, 1])
    with col_in:
        code_input = st.text_input(
            "Cod unic proiect",
            value=st.session_state.client_code,
            placeholder="Ex: LIC-2026-01",
            label_visibility="collapsed",
        )
    with col_btn:
        if st.button("🔎 Accesează lucrarea", use_container_width=True, type="primary"):
            st.session_state.client_code = code_input.strip().upper()

    if st.session_state.client_code:
        proj = db.get_project_by_code(st.session_state.client_code)
        if not proj:
            st.error("Nu am găsit nicio lucrare cu acest cod. Verifică codul primit sau contactează administratorul.")
        else:
            details = db.get_project_details(proj["id"])
            p = details["project"]
            milestones = details["milestones"]
            payments = details["payments"]
            notes = details["notes"]
            review = details["review"]

            st.success(f"Lucrare identificată: **{p['code']}** — acces securizat exclusiv pentru acest proiect.")

            st.markdown(f"### {p['title']}")
            st.markdown(
                f"**Tip lucrare:** {p['work_type']} &nbsp;|&nbsp; "
                f"**Termen predare:** {p['deadline']} &nbsp;|&nbsp; "
                f"<span class='status-badge'>{p['status']}</span>",
                unsafe_allow_html=True,
            )
            if p.get("faculty"):
                st.caption(f"Facultate / Specializare: {p['faculty']}")

            st.write("")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Progres realizat", f"{p['progress']}%")
            m2.metric("Preț total", f"{p['total_price']:,.0f} RON")
            m3.metric("Achitat până acum", f"{details['total_paid']:,.0f} RON")
            m4.metric("Rest de achitat", f"{details['remaining']:,.0f} RON")

            st.progress(max(0, min(100, int(p["progress"]))) / 100.0)

            st.divider()
            col_left, col_right = st.columns([1.2, 1])

            with col_left:
                st.subheader("📋 Etape și capitole")
                if not milestones:
                    st.info("Nu au fost adăugate etape încă.")
                else:
                    for ms in milestones:
                        icon = "✅" if ms["done"] else "⏳"
                        st.markdown(f"{icon} **{ms['label']}**")

                st.write("")
                st.subheader("💬 Observații & Feedback")
                with st.form("client_note_form", clear_on_submit=True):
                    new_note = st.text_area(
                        "Adaugă o observație sau un feedback de la coordonator:",
                        placeholder="Scrie aici cerințe noi, corecturi sau întrebări...",
                        height=90,
                    )
                    if st.form_submit_button("Trimite observația", type="primary"):
                        if new_note.strip():
                            db.add_note(p["id"], "Client", new_note)
                            st.success("Observația ta a fost trimisă!")
                            st.rerun()
                        else:
                            st.warning("Te rugăm să scrii un mesaj înainte de a trimite.")

                for n in notes:
                    css_cls = "note-admin" if n["author"] == "Admin" else "note-client"
                    label = "👨‍🏫 Echipă / Admin" if n["author"] == "Admin" else "🧑‍🎓 Tu (Client)"
                    st.markdown(
                        f"<div class='{css_cls}'><strong>{label}</strong> <small>({n['created_at']})</small><br>{n['message']}</div>",
                        unsafe_allow_html=True,
                    )

            with col_right:
                st.subheader("💳 Istoric plăți")
                if not payments:
                    st.info("Nu există plăți înregistrate.")
                else:
                    df_pay = pd.DataFrame(payments)[["payment_date", "amount", "note"]]
                    df_pay.columns = ["Data", "Suma (RON)", "Mențiune"]
                    st.dataframe(df_pay, use_container_width=True, hide_index=True)

                st.write("")
                st.subheader("⭐ Recenzia ta")
                if review:
                    stars = "⭐" * review["rating"]
                    st.success(f"Ai lăsat deja o recenzie ({stars}). Îți mulțumim!")
                    st.info(f"„{review['comment']}”")
                elif p["status"] == "Finalizată" or p["progress"] >= 100:
                    st.write("Lucrarea este finalizată! Ne ajută mult părerea ta (va apărea public în pagina de **Recenzii clienți**).")
                    with st.form("review_form"):
                        author_disp = st.text_input("Numele afișat public (poți folosi doar inițiala)", value=p["client_name"].split()[0])
                        rating = st.slider("Nota acordată", 1, 5, 5)
                        comment = st.text_area("Cum a fost colaborarea?", placeholder="Scrie câteva cuvinte despre experiență...")
                        if st.form_submit_button("Publică recenzia", type="primary"):
                            if comment.strip():
                                db.add_review(p["id"], author_disp or "Client", p["work_type"], rating, comment)
                                st.success("Mulțumim! Recenzia ta a fost publicată.")
                                st.rerun()
                            else:
                                st.warning("Te rugăm să scrii un comentariu.")
                else:
                    st.info("Formularul de recenzie se va debloca automat imediat ce lucrarea ajunge la **100% / Finalizată**.")

    st.divider()
    st.caption("Vrei să vezi părerea altor clienți? Accesează secțiunea **⭐ Recenzii clienți** din meniul din stânga.")

elif page == "⭐ Recenzii clienți":
    st.markdown("""
    <div class="main-header">
        <h1>Recenzii Verificate ale Clienților</h1>
        <p>Părerile reale ale clienților după finalizarea lucrărilor — vizibile public pentru toată lumea.</p>
    </div>
    """, unsafe_allow_html=True)

    reviews = db.get_all_reviews()
    if not reviews:
        st.info("Încă nu există recenzii publicate.")
    else:
        avg_rating = sum(r["rating"] for r in reviews) / len(reviews)
        c1, c2 = st.columns(2)
        c1.metric("Rating mediu", f"{avg_rating:.1f} / 5.0 ⭐")
        c2.metric("Total recenzii verificate", len(reviews))
        st.write("")

        for r in reviews:
            stars = "⭐" * r["rating"]
            st.markdown(f"""
            <div class="review-card">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <strong>{r['author_name']}</strong>
                    <span>{stars}</span>
                </div>
                <small style="color:#64748B;">{r['work_type']} • {r['created_at']}</small>
                <p style="margin-top:0.5rem; margin-bottom:0; color:#0F172A;">„{r['comment']}”</p>
            </div>
            """, unsafe_allow_html=True)

elif page == "🔐 Panou Admin":
    st.markdown("""
    <div class="main-header">
        <h1>Panou de Administrare</h1>
        <p>Gestionează toate lucrările, încarcă structura pentru preluare automată a datelor și urmărește plățile.</p>
    </div>
    """, unsafe_allow_html=True)

    if not st.session_state.admin_logged_in:
        pin = st.text_input("Introdu PIN-ul de administrator:", type="password")
        if st.button("Autentificare", type="primary"):
            if pin == ADMIN_PIN:
                st.session_state.admin_logged_in = True
                st.rerun()
            else:
                st.error("PIN incorect.")
        st.stop()

    if st.button("Deconectare Admin"):
        st.session_state.admin_logged_in = False
        st.rerun()

    projects = db.get_all_projects()
    tab_list, tab_add, tab_manage, tab_reviews = st.tabs([
        "📊 Toate lucrările",
        "➕ Adaugă lucrare nouă",
        "✏️ Editează / Importă document",
        "⭐ Recenzii primite",
    ])

    with tab_list:
        if not projects:
            st.info("Nu există lucrări înregistrate.")
        else:
            total_val = sum(p["total_price"] for p in projects)
            total_collected = sum(db.get_project_details(p["id"])["total_paid"] for p in projects)
            total_rem = total_val - total_collected
            finalized = sum(1 for p in projects if p["status"] == "Finalizată")

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Total lucrări", len(projects))
            k2.metric("Finalizate", finalized)
            k3.metric("Total încasat", f"{total_collected:,.0f} RON")
            k4.metric("Total de încasat", f"{total_rem:,.0f} RON")

            rows = []
            for p in projects:
                d = db.get_project_details(p["id"])
                rows.append({
                    "Cod": p["code"],
                    "Client": p["client_name"],
                    "Tip": p["work_type"],
                    "Titlu": p["title"],
                    "Status": p["status"],
                    "Progres (%)": p["progress"],
                    "Termen": p["deadline"],
                    "Total (RON)": p["total_price"],
                    "Plătit (RON)": d["total_paid"],
                    "Rest (RON)": d["remaining"],
                })
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)

    with tab_add:
        st.subheader("1. Opțional: Încarcă structura lucrării (.docx / .pdf / .txt)")
        st.caption("Aplicația preia automat **titlul**, **facultatea**, **specializarea** și **capitolele** din document; apoi completezi manual restul câmpurilor.")

        struct_file = st.file_uploader("Încarcă documentul cu structura", type=["docx", "pdf", "txt"], key="add_struct_uploader")
        if struct_file is not None:
            file_sig = f"{struct_file.name}_{len(struct_file.getvalue())}"
            if st.session_state.get("last_struct_sig") != file_sig:
                try:
                    parsed_add = doc_parser.parse_uploaded_document(struct_file.getvalue(), struct_file.name)
                    st.session_state["add_title_prefill"] = parsed_add["title"]
                    fac_spec_parts = [x for x in [parsed_add["faculty"], parsed_add["specialization"]] if x]
                    st.session_state["add_faculty_prefill"] = " — ".join(fac_spec_parts)
                    if parsed_add["chapters"]:
                        st.session_state["add_ms_prefill"] = "\n".join(parsed_add["chapters"])
                    st.session_state["last_struct_sig"] = file_sig
                    st.success(f"Am extras automat datele din **{struct_file.name}**! Verifică câmpurile de mai jos și completează restul manual.")
                except Exception as exc:
                    st.error(f"Eroare la citirea structurii: {exc}")

        st.divider()
        with st.form("add_project_form", clear_on_submit=False):
            c1, c2 = st.columns(2)
            with c1:
                c_name = st.text_input("Nume client *")
                c_type = st.selectbox("Tip lucrare *", db.TIPURI_LUCRARE)
                c_faculty = st.text_input("Facultate / Specializare", value=st.session_state.get("add_faculty_prefill", ""))
            with c2:
                c_title = st.text_input("Titlu lucrare *", value=st.session_state.get("add_title_prefill", ""))
                c_deadline = st.date_input("Termen predare *", value=date.today())
                c_price = st.number_input("Preț total (RON) *", min_value=0.0, value=1500.0, step=50.0)
                c_deposit = st.number_input("Avans achitat (RON)", min_value=0.0, value=0.0, step=50.0)

            ms_raw = st.text_area(
                "Etape / Capitole inițiale (câte una pe rând)",
                value=st.session_state.get(
                    "add_ms_prefill",
                    "Plan și bibliografie\nIntroducere\nCapitolul 1 – Cadru teoretic\nCapitolul 2 – Studiu de caz\nConcluzii",
                ),
            )
            if st.form_submit_button("Salvează și generează cod unic", type="primary"):
                if not c_name.strip() or not c_title.strip():
                    st.warning("Completează numele clientului și titlul lucrării.")
                else:
                    ms_list = [line.strip() for line in ms_raw.splitlines() if line.strip()]
                    _, new_code = db.create_project(c_name, c_title, c_type, c_faculty, c_deadline, c_price, c_deposit, ms_list)
                    st.session_state["add_title_prefill"] = ""
                    st.session_state["add_faculty_prefill"] = ""
                    st.session_state["add_ms_prefill"] = "Plan și bibliografie\nIntroducere\nCapitolul 1 – Cadru teoretic\nCapitolul 2 – Studiu de caz\nConcluzii"
                    st.session_state["last_struct_sig"] = ""
                    st.success(f"Lucrare creată! Codul unic pentru client este: **`{new_code}`**")
                    st.code(f"Bună! Poți urmări stadiul lucrării tale oricând pe portal introducând codul: {new_code}", language=None)

    with tab_manage:
        if not projects:
            st.info("Nu există lucrări de editat.")
        else:
            options = {f"{p['code']} — {p['client_name']} ({p['work_type']})": p["id"] for p in projects}
            sel_label = st.selectbox("Selectează lucrarea", list(options.keys()))
            pid = options[sel_label]
            details = db.get_project_details(pid)
            p = details["project"]

            with st.expander("📄 Importă automat capitole & estimează progresul din document (.docx / .pdf / .txt)", expanded=True):
                uploaded_doc = st.file_uploader("Încarcă versiunea curentă a lucrării", type=["docx", "pdf", "txt"], key=f"up_{pid}")
                target_words = st.number_input("Număr țintă de cuvinte (pentru estimarea procentului)", min_value=500, max_value=100000, value=8000, step=500)
                if uploaded_doc is not None:
                    doc_cache = st.session_state.setdefault("parsed_docs_cache", {})
                    doc_sig = f"{pid}_{uploaded_doc.name}_{uploaded_doc.size}_{int(target_words)}"
                    if doc_sig not in doc_cache:
                        with st.spinner("Se analizează documentul (cache activat după prima citire)..."):
                            try:
                                doc_cache[doc_sig] = {
                                    "ok": True,
                                    "data": doc_parser.parse_uploaded_document(
                                        uploaded_doc.getvalue(),
                                        uploaded_doc.name,
                                        target_words=int(target_words),
                                    ),
                                }
                            except Exception as exc:
                                doc_cache[doc_sig] = {"ok": False, "error": str(exc)}

                    cached = doc_cache[doc_sig]
                    if not cached["ok"]:
                        st.error(f"Eroare la citirea documentului: {cached['error']}")
                    else:
                        parsed = cached["data"]
                        fallback_note = " *(mod compatibilitate XML pentru fișiere mari)*" if parsed.get("used_fallback") else ""
                        st.success(
                            f"Analizat **{parsed['filename']}**{fallback_note}: **{parsed['word_count']} cuvinte** | "
                            f"**{len(parsed['chapters'])} capitole detectate** | "
                            f"Progres estimat: **{parsed['estimated_progress']}%**"
                        )
                        if parsed["chapters"]:
                            st.write("**Capitole detectate:**")
                            st.write(", ".join(parsed["chapters"]))
                        if st.button("Aplică capitolele și progresul estimat în proiect", type="primary", key=f"apply_{pid}"):
                            if parsed["chapters"]:
                                db.replace_milestones(pid, parsed["chapters"])
                            new_st = "Finalizată" if parsed["estimated_progress"] >= 100 else p["status"]
                            db.update_project_status_progress(pid, new_st, parsed["estimated_progress"], p["total_price"], p["deadline"])
                            st.success("Capitolele și progresul au fost actualizate automat!")
                            st.rerun()

            st.divider()
            col_a, col_b = st.columns(2)
            with col_a:
                st.subheader("Actualizează progres & preț")
                with st.form("edit_proj_form"):
                    new_status = st.selectbox("Status", db.STATUSURI, index=db.STATUSURI.index(p["status"]) if p["status"] in db.STATUSURI else 0)
                    new_prog = st.slider("Progres (%)", 0, 100, int(p["progress"]))
                    new_price = st.number_input("Preț total (RON)", min_value=0.0, value=float(p["total_price"]), step=50.0)
                    try:
                        dl_val = datetime.strptime(p["deadline"], "%Y-%m-%d").date()
                    except Exception:
                        dl_val = date.today()
                    new_dl = st.date_input("Termen predare", value=dl_val)
                    if st.form_submit_button("Salvează modificările", type="primary"):
                        db.update_project_status_progress(pid, new_status, new_prog, new_price, new_dl)
                        st.success("Lucrare actualizată!")
                        st.rerun()

                st.subheader("Adaugă plată nouă")
                with st.form("add_pay_form", clear_on_submit=True):
                    p_amt = st.number_input("Suma încasată (RON)", min_value=1.0, value=500.0, step=50.0)
                    p_date = st.date_input("Data plății", value=date.today())
                    p_note = st.text_input("Mențiune", placeholder="Ex: Tranșa 2 / Lichidare")
                    if st.form_submit_button("Înregistrează plata"):
                        db.add_payment(pid, p_amt, p_date, p_note)
                        st.success("Plată înregistrată!")
                        st.rerun()

            with col_b:
                st.subheader("Etape / Capitole")
                for ms in details["milestones"]:
                    checked = st.checkbox(ms["label"], value=bool(ms["done"]), key=f"ms_{ms['id']}")
                    if checked != bool(ms["done"]):
                        db.toggle_milestone(ms["id"], checked)
                        st.rerun()
                with st.form("add_ms_form", clear_on_submit=True):
                    new_ms = st.text_input("Adaugă o etapă nouă")
                    if st.form_submit_button("Adaugă etapă") and new_ms.strip():
                        db.add_milestone(pid, new_ms)
                        st.rerun()

                st.subheader("Observații & Răspuns client")
                with st.form("admin_note_form", clear_on_submit=True):
                    adm_msg = st.text_area("Mesaj către client")
                    if st.form_submit_button("Trimite mesaj") and adm_msg.strip():
                        db.add_note(pid, "Admin", adm_msg)
                        st.success("Mesaj trimis!")
                        st.rerun()
                for n in details["notes"]:
                    st.markdown(f"**{n['author']}** ({n['created_at']}): {n['message']}")

            st.divider()
            if st.button("🗑️ Șterge definitiv această lucrare", type="secondary"):
                db.delete_project(pid)
                st.success("Lucrarea a fost ștearsă.")
                st.rerun()

    with tab_reviews:
        reviews = db.get_all_reviews()
        if not reviews:
            st.info("Nu există recenzii încă.")
        else:
            for r in reviews:
                stars = "⭐" * r["rating"]
                st.markdown(f"**{r['author_name']}** ({r['work_type']}) — {stars}")
                st.write(r["comment"])
                st.caption(r["created_at"])
                st.divider()
