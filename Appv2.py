import streamlit as st
from supabase import create_client, Client
import datetime

# --- 1. System Config ---
st.set_page_config(
    page_title="نظام سكنات شكّور", 
    layout="wide", 
    initial_sidebar_state="collapsed"
)

# --- 2. Supabase Connection ---
@st.cache_resource
def init_connection():
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

try:
    supabase: Client = init_connection()
except Exception as e:
    st.error("⚠️ خطأ في الاتصال بقاعدة البيانات. تأكد من إعدادات Secrets.")
    st.stop()

# --- 3. Mobile-First CSS ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap');
    * { font-family: 'Cairo', sans-serif !important; direction: rtl; text-align: right; }
    
    /* Card Design for Mobile & PC */
    .st-card {
        background: white; padding: 20px; border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05); border-right: 6px solid #2E86C1;
        margin-bottom: 15px; border-left: 1px solid #eee; border-top: 1px solid #eee; border-bottom: 1px solid #eee;
    }
    .status-badge-ok { background: #D4EFDF; color: #1D8348; padding: 4px 10px; border-radius: 6px; font-size: 13px; font-weight: bold; }
    .status-badge-warn { background: #FADBD8; color: #943126; padding: 4px 10px; border-radius: 6px; font-size: 13px; font-weight: bold; }
    
    /* Hide Sidebar completely for cleaner mobile view */
    [data-testid="collapsedControl"] { display: none; }
    [data-testid="stSidebar"] { display: none; }
    </style>
    """, unsafe_allow_html=True)

# --- 4. Helper Functions ---
def upload_file(file, student_name, doc_type):
    file_ext = file.name.split('.')[-1]
    timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    # Clean the name to avoid URL issues
    clean_name = student_name.replace(" ", "_")
    file_path = f"{clean_name}_{doc_type}_{timestamp}.{file_ext}"
    supabase.storage.from_("student_files").upload(file_path, file.read())
    return file_path

def delete_file(file_path):
    try: supabase.storage.from_("student_files").remove([file_path])
    except: pass

def fetch_data():
    apts = supabase.table("apartments").select("*").order('name').execute()
    stds = supabase.table("students").select("*, apartments(name)").order('created_at', desc=True).execute()
    return apts.data, stds.data

apartments, students = fetch_data()

# --- 5. Main UI ---
st.title("🏢 إدارة سكنات الطالبات")

tab1, tab2, tab3 = st.tabs(["👥 إدارة الطالبات", "➕ إضافة طالبة", "🗑️ سلة المحذوفات"])

# ==========================================
# TAB 1: MANAGE STUDENTS
# ==========================================
with tab1:
    c1, c2, c3 = st.columns([2, 2, 1])
    search_q = c1.text_input("🔍 بحث باسم الطالبة:")
    apt_filter = c2.selectbox("📍 تصفية حسب الشقة:", ["الكل"] + [a['name'] for a in apartments])
    show_missing_only = c3.toggle("⚠️ النواقص فقط")

    active_students = [s for s in students if not s.get('is_deleted', False)]
    
    # Apply Filters
    if apt_filter != "الكل":
        active_students = [s for s in active_students if s.get('apartments') and s['apartments']['name'] == apt_filter]
    if search_q:
        active_students = [s for s in active_students if search_q.lower() in s['name'].lower()]
    if show_missing_only:
        active_students = [s for s in active_students if not all([s.get('file_id'), s.get('file_contract'), s.get('file_kumbiala')])]

    if not active_students:
        st.info("لا يوجد طالبات تطابق معايير البحث.")

    for s in active_students:
        sid = s['id']
        has_all_files = all([s.get('file_id'), s.get('file_contract'), s.get('file_kumbiala')])
        status_html = "<span class='status-badge-ok'>✅ ملفات مكتملة</span>" if has_all_files else "<span class='status-badge-warn'>⚠️ نواقص في الملفات</span>"
        apt_name = s.get('apartments', {}).get('name', 'غير محدد') if s.get('apartments') else 'غير محدد'
        
        st.markdown(f"""
            <div class="st-card">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                    <h3 style="color:#2E86C1; margin:0; font-size:20px;">{s['name']}</h3>
                    {status_html}
                </div>
                <div style="color:#555; font-size:15px; margin-bottom:5px;">
                    <b>🏠 الشقة:</b> {apt_name} <br>
                    <b>📞 هاتف الطالبة:</b> {s['phone']} | <b>👨‍👩‍👧 هاتف ولي الأمر:</b> {s.get('parent_phone', 'غير متوفر')} <br>
                    <b>📅 تاريخ العقد:</b> {s.get('contract_date', 'غير متوفر')}
                </div>
                <div style="color:gray; font-size:14px;">📝 الملاحظات: {s['notes'] if s['notes'] else 'لا يوجد'}</div>
            </div>
        """, unsafe_allow_html=True)
        
        with st.expander(f"⚙️ إدارة وعرض بيانات ({s['name']})"):
            st.write("📄 **المستندات**")
            f_col1, f_col2, f_col3 = st.columns(3)
            
            # File Upload/View Loop
            file_types = [("file_id", "الهوية", f_col1), ("file_contract", "العقد", f_col2), ("file_kumbiala", "الكمبيالة", f_col3)]
            for db_col, label, col in file_types:
                with col:
                    if s.get(db_col):
                        url = supabase.storage.from_("student_files").get_public_url(s[db_col])
                        st.link_button(f"👁️ عرض {label}", url, use_container_width=True)
                        if st.button(f"🗑️ حذف", key=f"del_{db_col}_{sid}", use_container_width=True):
                            delete_file(s[db_col])
                            supabase.table("students").update({db_col: None}).eq("id", sid).execute()
                            st.rerun()
                    else:
                        new_f = st.file_uploader(f"رفع {label}", type=['pdf', 'jpg', 'png', 'jpeg'], key=f"up_{db_col}_{sid}")
                        if new_f:
                            f_path = upload_file(new_f, s['name'], db_col)
                            supabase.table("students").update({db_col: f_path}).eq("id", sid).execute()
                            st.rerun()
            
            st.divider()
            
            # Edit & Transfer
            st.write("🔄 **نقل أو تعديل**")
            edit_c1, edit_c2 = st.columns(2)
            
            with edit_c1:
                new_apt = st.selectbox("نقل إلى شقة:", [a['name'] for a in apartments], index=[a['name'] for a in apartments].index(apt_name) if apt_name != 'غير محدد' and apt_name in [a['name'] for a in apartments] else 0, key=f"mv_{sid}")
                if st.button("تأكيد النقل", key=f"btn_mv_{sid}", use_container_width=True):
                    target = next(a for a in apartments if a["name"] == new_apt)
                    supabase.table("students").update({"apartment_id": target['id']}).eq("id", sid).execute()
                    st.rerun()
                    
            with edit_c2:
                st.write("") # Spacing
                st.write("")
                if st.button("🗑️ حذف الطالبة (نقل للسلة)", type="primary", key=f"del_{sid}", use_container_width=True):
                    supabase.table("students").update({"is_deleted": True}).eq("id", sid).execute()
                    st.rerun()

# ==========================================
# TAB 2: ADD STUDENT
# ==========================================
with tab2:
    st.subheader("➕ تسجيل طالبة جديدة")
    with st.form("add_student_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        n_name = col1.text_input("الاسم الرباعي أو المزدوج *")
        n_apt = col2.selectbox("الشقة *", [a['name'] for a in apartments])
        
        col3, col4 = st.columns(2)
        n_phone = col3.text_input("رقم هاتف الطالبة *")
        n_parent = col4.text_input("رقم هاتف ولي الأمر *")
        
        n_date = st.date_input("تاريخ توقيع العقد")
        n_notes = st.text_area("ملاحظات إضافية")
        
        st.write("📄 **المستندات الأولية (يمكن رفعها لاحقاً أو التقاطها بالكاميرا)**")
        up1, up2, up3 = st.columns(3)
        f_id = up1.file_uploader("صورة الهوية", type=['pdf', 'jpg', 'png', 'jpeg'])
        f_con = up2.file_uploader("صورة العقد", type=['pdf', 'jpg', 'png', 'jpeg'])
        f_kum = up3.file_uploader("صورة الكمبيالة", type=['pdf', 'jpg', 'png', 'jpeg'])
        
        submitted = st.form_submit_button("💾 حفظ بيانات الطالبة", use_container_width=True)
        
        if submitted:
            if n_name and n_phone and n_parent:
                target_apt = next(a for a in apartments if a["name"] == n_apt)
                
                # Upload files if present
                p_id = upload_file(f_id, n_name, "id") if f_id else None
                p_con = upload_file(f_con, n_name, "contract") if f_con else None
                p_kum = upload_file(f_kum, n_name, "kumbiala") if f_kum else None
                
                # Insert DB
                supabase.table("students").insert({
                    "name": n_name, "phone": n_phone, "parent_phone": n_parent,
                    "apartment_id": target_apt['id'], "contract_date": str(n_date),
                    "notes": n_notes, "is_deleted": False,
                    "file_id": p_id, "file_contract": p_con, "file_kumbiala": p_kum
                }).execute()
                
                st.success("✅ تم تسجيل الطالبة بنجاح!")
                st.rerun()
            else:
                st.error("⚠️ يرجى تعبئة جميع الحقول الإجبارية (*)")

# ==========================================
# TAB 3: RECYCLE BIN
# ==========================================
with tab3:
    st.subheader("🗑️ سلة المحذوفات")
    deleted_students = [s for s in students if s.get('is_deleted', True)]
    
    if not deleted_students:
        st.info("سلة المحذوفات فارغة.")
        
    for ds in deleted_students:
        dsid = ds['id']
        st.markdown(f"**👤 {ds['name']}** (الهاتف: {ds['phone']})")
        rc1, rc2, _ = st.columns([1, 1, 2])
        if rc1.button("🔄 استرجاع", key=f"res_{dsid}", use_container_width=True):
            supabase.table("students").update({"is_deleted": False}).eq("id", dsid).execute()
            st.rerun()
        if rc2.button("❌ حذف نهائي", key=f"perm_{dsid}", type="primary", use_container_width=True):
            # Delete associated files first to save storage
            for f_key in ['file_id', 'file_contract', 'file_kumbiala']:
                if ds.get(f_key): delete_file(ds[f_key])
            # Delete row
            supabase.table("students").delete().eq("id", dsid).execute()
            st.rerun()
        st.divider()