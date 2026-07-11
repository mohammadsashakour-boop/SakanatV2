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

# --- 3. Mobile-First CSS Customizations ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap');
    * { font-family: 'Cairo', sans-serif !important; direction: rtl; text-align: right; }
    
    /* Elegant and high-contrast Card Design for Mobile screens */
    .st-card {
        background: white; padding: 18px; border-radius: 12px;
        box-shadow: 0 4px 10px rgba(0,0,0,0.04); border-right: 6px solid #2E86C1;
        margin-bottom: 15px; border-left: 1px solid #eee; border-top: 1px solid #eee; border-bottom: 1px solid #eee;
    }
    .status-badge-ok { background: #D4EFDF; color: #1D8348; padding: 4px 10px; border-radius: 6px; font-size: 13px; font-weight: bold; }
    .status-badge-warn { background: #FADBD8; color: #943126; padding: 4px 10px; border-radius: 6px; font-size: 13px; font-weight: bold; }
    
    /* Clean UI Overrides for clean mobile viewports */
    [data-testid="collapsedControl"] { display: none; }
    [data-testid="stSidebar"] { display: none; }
    
    /* Make tab headers text highly readable on small viewports */
    button[data-baseweb="tab"] { font-size: 16px !important; font-weight: bold !important; }
    </style>
    """, unsafe_allow_html=True)

# --- 4. Core Core Functions ---
def upload_file(file, student_name, doc_type):
    file_ext = file.name.split('.')[-1]
    timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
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

all_apartments, all_students = fetch_data()

# --- 5. Main Responsive Dashboard Interface ---
st.title("🏢 لوحة إدارة سكنات الطالبات")

tab1, tab2, tab3, tab4 = st.tabs([
    "👥 إدارة الطالبات", 
    "➕ إضافة طالبة", 
    "🏢 إدارة الشقق", 
    "🗑️ سلة المحذوفات"
])

# ==========================================
# TAB 1: MANAGE STUDENTS
# ==========================================
with tab1:
    # Top Filter panel responsive rows
    c1, c2, c3 = st.columns([2, 2, 1])
    search_q = c1.text_input("🔍 بحث باسم الطالبة:")
    
    # Only show active apartments in the filter dropdown
    active_apts_for_filter = [a['name'] for a in all_apartments if not a.get('is_deleted', False)]
    apt_filter = c2.selectbox("📍 تصفية حسب الشقة:", ["الكل"] + active_apts_for_filter)
    show_missing_only = c3.toggle("⚠️ النواقص فقط")

    active_students = [s for s in all_students if not s.get('is_deleted', False)]
    
    if apt_filter != "الكل":
        active_students = [s for s in active_students if s.get('apartments') and s['apartments']['name'] == apt_filter]
    if search_q:
        active_students = [s for s in active_students if search_q.lower() in s['name'].lower()]
    if show_missing_only:
        active_students = [s for s in active_students if not all([s.get('file_id'), s.get('file_contract'), s.get('file_kumbiala')])]

    if not active_students:
        st.info("لا يوجد طالبات نشطات يطابقن خيارات البحث حالياً.")

    for s in active_students:
        sid = s['id']
        has_all_files = all([s.get('file_id'), s.get('file_contract'), s.get('file_kumbiala')])
        status_html = "<span class='status-badge-ok'>✅ ملفات مكتملة</span>" if has_all_files else "<span class='status-badge-warn'>⚠️ نواقص في الملفات</span>"
        apt_name = s.get('apartments', {}).get('name', 'غير محدد') if s.get('apartments') else 'غير محدد'
        
        # Displaying data inside clear responsive cards
        st.markdown(f"""
            <div class="st-card">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                    <h3 style="color:#2E86C1; margin:0; font-size:19px;">{s['name']}</h3>
                    {status_html}
                </div>
                <div style="color:#444; font-size:15px; line-height: 1.6; margin-bottom:5px;">
                    <b>🏠 الشقة الإيجارية:</b> {apt_name} <br>
                    <b>📞 هاتف الطالبة:</b> {s['phone']} <br>
                    <b>👨‍👩‍👧 هاتف ولي الأمر:</b> {s.get('parent_phone', 'غير متوفر')} <br>
                    <b>📅 تاريخ توقيع العقد:</b> {s.get('contract_date', 'غير متوفر')}
                </div>
                <div style="color:#777; font-size:14px; background:#f9f9f9; padding:5px 8px; border-radius:4px; margin-top:5px;">📝 ملاحظات: {s['notes'] if s['notes'] else 'لا يوجد'}</div>
            </div>
        """, unsafe_allow_html=True)
        
        with st.expander(f"⚙️ لوحة ملفات وإجراءات ({s['name']})"):
            st.write("📄 **إدارة المستندات الثبوتية والأوراق**")
            f_col1, f_col2, f_col3 = st.columns(3)
            
            file_types = [("file_id", "الهوية", f_col1), ("file_contract", "العقد", f_col2), ("file_kumbiala", "الكمبيالة", f_col3)]
            for db_col, label, col in file_types:
                with col:
                    if s.get(db_col):
                        url = supabase.storage.from_("student_files").get_public_url(s[db_col])
                        st.link_button(f"👁️ عرض {label}", url, use_container_width=True)
                        if st.button(f"🗑️ حذف السند", key=f"del_{db_col}_{sid}", use_container_width=True):
                            delete_file(s[db_col])
                            supabase.table("students").update({db_col: None}).eq("id", sid).execute()
                            st.rerun()
                    else:
                        # Streamlit standard uploader opens the native mobile camera UI automatically on iOS/Android
                        new_f = st.file_uploader(f"رفع {label}", type=['pdf', 'jpg', 'png', 'jpeg'], key=f"up_{db_col}_{sid}")
                        if new_f:
                            f_path = upload_file(new_f, s['name'], db_col)
                            supabase.table("students").update({db_col: f_path}).eq("id", sid).execute()
                            st.rerun()
            
            st.divider()
            st.write("🔄 **خيارات النقل الإداري والتعديل**")
            edit_c1, edit_c2 = st.columns(2)
            
            with edit_c1:
                active_apts_list = [a['name'] for a in all_apartments if not a.get('is_deleted', False)]
                current_idx = active_apts_list.index(apt_name) if apt_name in active_apts_list else 0
                
                new_apt = st.selectbox("نقل الطالبة لشقة أخرى:", active_apts_list, index=current_idx, key=f"mv_{sid}")
                if st.button("تأكيد النقل السكني", key=f"btn_mv_{sid}", use_container_width=True):
                    target = next(a for a in all_apartments if a["name"] == new_apt)
                    supabase.table("students").update({"apartment_id": target['id']}).eq("id", sid).execute()
                    st.rerun()
                    
            with edit_c2:
                st.write("") 
                st.write("")
                if st.button("🗑️ إرسال الطالبة لسلة المحذوفات", type="primary", key=f"del_{sid}", use_container_width=True):
                    supabase.table("students").update({"is_deleted": True}).eq("id", sid).execute()
                    st.rerun()

# ==========================================
# TAB 2: ADD NEW STUDENT
# ==========================================
with tab2:
    st.subheader("➕ تسجيل وتسكين طالبة جديدة")
    
    active_apts_only = [a['name'] for a in all_apartments if not a.get('is_deleted', False)]
    
    if not active_apts_only:
        st.warning("⚠️ لا توجد شقق متاحة حالياً. يرجى إضافة شقة أولاً من تبويب 'إدارة الشقق'.")
    else:
        with st.form("add_student_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            n_name = col1.text_input("اسم الطالبة الثنائي أو الرباعي *")
            n_apt = col2.selectbox("تخصيص الشقة السكنية *", active_apts_only)
            
            col3, col4 = st.columns(2)
            n_phone = col3.text_input("رقم هاتف الطالبة الشخصي *")
            n_parent = col4.text_input("رقم هاتف ولي الأمر للطالبة *")
            
            n_date = st.date_input("تاريخ توقيع وتحرير العقد الرسمي", datetime.date.today())
            n_notes = st.text_area("أية ملاحظات إضافية أو شروط خاصة")
            
            st.write("📄 **رفع المرفقات والمستندات الأولية (اختياري، يمكن تصويرها بالكاميرا)**")
            up1, up2, up3 = st.columns(3)
            f_id = up1.file_uploader("وثيقة الهوية الشخصية", type=['pdf', 'jpg', 'png', 'jpeg'])
            f_con = up2.file_uploader("نسخة عقد الإيجار", type=['pdf', 'jpg', 'png', 'jpeg'])
            f_kum = up3.file_uploader("سند الكمبيالة المُوقع", type=['pdf', 'jpg', 'png', 'jpeg'])
            
            submitted = st.form_submit_button("💾 حفظ وإدخال بيانات الطالبة", use_container_width=True)
            
            if submitted:
                if n_name and n_phone and n_parent:
                    target_apt = next(a for a in all_apartments if a["name"] == n_apt)
                    
                    p_id = upload_file(f_id, n_name, "id") if f_id else None
                    p_con = upload_file(f_con, n_name, "contract") if f_con else None
                    p_kum = upload_file(f_kum, n_name, "kumbiala") if f_kum else None
                    
                    supabase.table("students").insert({
                        "name": n_name, "phone": n_phone, "parent_phone": n_parent,
                        "apartment_id": target_apt['id'], "contract_date": str(n_date),
                        "notes": n_notes, "is_deleted": False,
                        "file_id": p_id, "file_contract": p_con, "file_kumbiala": p_kum
                    }).execute()
                    
                    st.success("✅ تم تسجيل وإضافة بيانات الطالبة بنجاح!")
                    st.rerun()
                else:
                    st.error("⚠️ يرجى ملء وتعبئة كافة البيانات المطلوبة والتي تحتوي على علامة (*)")

# ==========================================
# TAB 3: APARTMENT MANAGEMENT
# ==========================================
with tab3:
    st.subheader("🏢 لوحة التحكم وإدارة الشقق")
    
    # Add new apartment section
    with st.expander("➕ إضافة شقة سكنية جديدة إلى النظام", expanded=False):
        with st.form("add_apartment_form", clear_on_submit=True):
            new_apt_name = st.text_input("اسم أو رقم الشقة الجديدة (مثال: شقة 4 - الطابق الثاني) *")
            apt_submitted = st.form_submit_button("🔨 إضافة الشقة الآن", use_container_width=True)
            
            if apt_submitted:
                if new_apt_name.strip():
                    supabase.table("apartments").insert({"name": new_apt_name.strip(), "is_deleted": False}).execute()
                    st.success("✅ تم إضافة الشقة بنجاح إلى النظام!")
                    st.rerun()
                else:
                    st.error("⚠️ يرجى كتابة اسم الشقة بشكل صحيح.")
                    
    st.divider()
    st.write("📋 **قائمة الشقق الفعالة الحالية:**")
    
    active_apts_list = [a for a in all_apartments if not a.get('is_deleted', False)]
    if not active_apts_list:
        st.info("لا توجد شقق مسجلة وفعالة حالياً.")
        
    for apt in active_apts_list:
        # Count students inside this apartment dynamically
        count_stds = len([s for s in all_students if not s.get('is_deleted', False) and s.get('apartment_id') == apt['id']])
        
        st.markdown(f"""
            <div style="background:#F2F4F4; padding:12px; border-radius:8px; margin-bottom:8px; display:flex; justify-content:space-between; align-items:center;">
                <span style="font-size:16px; font-weight:bold; color:#1F618D;">🏢 {apt['name']}</span>
                <span style="background:#E5E8E8; padding:3px 8px; border-radius:5px; font-size:13px; color:#5D6D7E;">عدد الطالبات الحالي: {count_stds}</span>
            </div>
        """, unsafe_allow_html=True)
        
        # Soft delete button directly for each apartment
        if st.button(f"🗑️ إرسال ({apt['name']}) للسلة", key=f"del_apt_{apt['id']}", use_container_width=True):
            supabase.table("apartments").update({"is_deleted": True}).eq("id", apt['id']).execute()
            st.rerun()

# ==========================================
# TAB 4: RECYCLE BIN (STUDENTS & APARTMENTS)
# ==========================================
with tab4:
    st.subheader("🗑️ سلة المحذوفات المشتركة")
    
    st.write("### 👥 طاقم الطالبات المحذوفات")
    deleted_students = [s for s in all_students if s.get('is_deleted', True)]
    
    if not deleted_students:
        st.info("لا توجد أية طالبات في سلة المحذوفات حالياً.")
    else:
        for ds in deleted_students:
            dsid = ds['id']
            st.markdown(f"**👤 {ds['name']}** (رقم الهاتف: {ds['phone']})")
            rc1, rc2 = st.columns(2)
            if rc1.button("🔄 استعادة الطالبة ونظامها", key=f"res_std_{dsid}", use_container_width=True):
                supabase.table("students").update({"is_deleted": False}).eq("id", dsid).execute()
                st.rerun()
            if rc2.button("❌ حذف نهائي مطلق", key=f"perm_std_{dsid}", type="primary", use_container_width=True):
                for f_key in ['file_id', 'file_contract', 'file_kumbiala']:
                    if ds.get(f_key): delete_file(ds[f_key])
                supabase.table("students").delete().eq("id", dsid).execute()
                st.rerun()
            st.divider()
            
    st.write("### 🏢 الشقق المحذوفة مؤقتاً")
    deleted_apartments = [a for a in all_apartments if a.get('is_deleted', True)]
    
    if not deleted_apartments:
        st.info("لا توجد أية شقق إيجارية في سلة المحذوفات حالياً.")
    else:
        for da in deleted_apartments:
            daid = da['id']
            st.markdown(f"**🏢 {da['name']}**")
            rac1, rac2 = st.columns(2)
            if rac1.button("🔄 استعادة الشقة الفعالة", key=f"res_apt_{daid}", use_container_width=True):
                supabase.table("apartments").update({"is_deleted": False}).eq("id", daid).execute()
                st.rerun()
            if rac2.button("❌ تدمير وحذف نهائي", key=f"perm_apt_{daid}", type="primary", use_container_width=True):
                # Will safely set connected student records to null or block if safety rules apply
                supabase.table("apartments").delete().eq("id", daid).execute()
                st.rerun()
            st.divider()