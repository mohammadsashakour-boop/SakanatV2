import streamlit as st
from supabase import create_client, Client
import datetime

# --- 1. إعدادات النظام وتصميم الصفحة ---
st.set_page_config(
    page_title="نظام سكنات شكّور", 
    layout="wide", 
    initial_sidebar_state="collapsed"
)

# --- 2. الاتصال بقاعدة البيانات (Supabase) ---
@st.cache_resource
def init_connection():
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

try:
    supabase: Client = init_connection()
except Exception as e:
    st.error("⚠️ خطأ في الاتصال بقاعدة البيانات. تأكد من إعدادات Secrets في منصة Streamlit.")
    st.stop()

# --- 3. واجهة التصميم المتقدمة (Responsive CSS) ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@300;400;600;700&display=swap');
    
    /* ضبط الخط والاتجاهات لجميع العناصر */
    * { 
        font-family: 'Cairo', sans-serif !important; 
        direction: rtl; 
        text-align: right; 
    }
    
    /* تصميم بطاقات الطالبات الفاخر */
    .st-card {
        background: #ffffff; 
        padding: 22px; 
        border-radius: 14px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05); 
        border-right: 7px solid #2E86C1;
        margin-bottom: 20px; 
        border-left: 1px solid #eaeaea; 
        border-top: 1px solid #eaeaea; 
        border-bottom: 1px solid #eaeaea;
        transition: transform 0.2s ease;
    }
    .st-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.08);
    }
    
    /* شارات الحالة الملونة */
    .status-badge-ok { 
        background: #E8F8F5; 
        color: #117864; 
        padding: 6px 12px; 
        border-radius: 8px; 
        font-size: 13px; 
        font-weight: 700; 
    }
    .status-badge-warn { 
        background: #FADBD8; 
        color: #78281F; 
        padding: 6px 12px; 
        border-radius: 8px; 
        font-size: 13px; 
        font-weight: 700; 
    }
    
    /* إخفاء القوائم الجانبية تماماً لمنح مساحة كاملة للشاشات الصغيرة */
    [data-testid="collapsedControl"] { display: none !important; }
    [data-testid="stSidebar"] { display: none !important; }
    
    /* تحسين مظهر التبويبات العلوية */
    button[data-baseweb="tab"] { 
        font-size: 16px !important; 
        font-weight: 600 !important; 
        padding: 10px 16px !important;
    }
    
    /* تنسيق قسم التوقيع السفلي */
    .footer-signature {
        text-align: center !important;
        padding: 25px 0;
        font-size: 14px;
        color: #888888;
        font-weight: 400;
        letter-spacing: 0.5px;
        border-top: 1px solid #eeeeee;
        margin-top: 40px;
    }
    .footer-signature strong {
        color: #2E86C1;
        font-weight: 600;
    }
    </style>
    """, unsafe_allow_html=True)

# --- 4. دالات النظام الأساسية ---
def upload_file(file, student_name, doc_type):
    try:
        file_ext = file.name.split('.')[-1]
        timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
        
        # تنظيف الاسم من الرموز لضمان مسارات روابط صحيحة بدون مشاكل
        clean_name = "".join(c for c in student_name if c.isalnum() or c in ['_', '-']).replace(" ", "_")
        file_path = f"{clean_name}_{doc_type}_{timestamp}.{file_ext}"
        
        supabase.storage.from_("student_files").upload(file_path, file.read())
        return file_path
    except Exception as e:
        st.error(f"🛑 فشل رفع مستند ({doc_type}) بسبب قيود السياسة أو السيرفر:")
        st.code(str(e))
        st.stop()

def delete_file(file_path):
    try: 
        supabase.storage.from_("student_files").remove([file_path])
    except: 
        pass

def fetch_data():
    apts = supabase.table("apartments").select("*").order('name').execute()
    stds = supabase.table("students").select("*, apartments(name)").order('created_at', desc=True).execute()
    return apts.data, stds.data

# جلب البيانات الحالية من السيرفر
all_apartments, all_students = fetch_data()

# --- 5. الواجهة الرئيسية للهاتف والكمبيوتر ---
st.title("🏢 لوحة إدارة سكنات الطالبات")

tab1, tab2, tab3, tab4 = st.tabs([
    "👥 إدارة الطالبات", 
    "➕ إضافة طالبة", 
    "🏢 إدارة الشقق", 
    "🗑️ سلة المحذوفات"
])

# ==========================================
# التبويب الأول: إدارة الطالبات النشطات
# ==========================================
with tab1:
    c1, c2, c3 = st.columns([2, 2, 1])
    search_q = c1.text_input("🔍 بحث باسم الطالبة:")
    
    active_apts_for_filter = [a['name'] for a in all_apartments if not a.get('is_deleted', False)]
    apt_filter = c2.selectbox("📍 تصفية حسب الشقة:", ["الكل"] + active_apts_for_filter)
    show_missing_only = c3.toggle("⚠️ النواقص فقط")

    active_students = [s for s in all_students if not s.get('is_deleted', False)]
    
    # تطبيق الفلاتر ديناميكياً
    if apt_filter != "الكل":
        active_students = [s for s in active_students if s.get('apartments') and s['apartments']['name'] == apt_filter]
    if search_q:
        active_students = [s for s in active_students if search_q.lower() in s['name'].lower()]
    if show_missing_only:
        active_students = [s for s in active_students if not all([s.get('file_id'), s.get('file_contract'), s.get('file_kumbiala')])]

    if not active_students:
        st.info("لا توجد طالبات نشطات يطابقن خيارات البحث المحددة.")

    for s in active_students:
        sid = s['id']
        has_all_files = all([s.get('file_id'), s.get('file_contract'), s.get('file_kumbiala')])
        status_html = "<span class='status-badge-ok'>✅ ملفات مكتملة</span>" if has_all_files else "<span class='status-badge-warn'>⚠️ نواقص في الملفات</span>"
        apt_name = s.get('apartments', {}).get('name', 'غير محدد') if s.get('apartments') else 'غير محدد'
        
        st.markdown(f"""
            <div class="st-card">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                    <h3 style="color:#2E86C1; margin:0; font-size:20px; font-weight:700;">{s['name']}</h3>
                    {status_html}
                </div>
                <div style="color:#333333; font-size:15px; line-height: 1.7; margin-bottom:8px;">
                    <b>🏢 الشقة السكنية:</b> {apt_name} <br>
                    <b>📞 هاتف الطالبة:</b> {s['phone']} <br>
                    <b>👨‍👩‍👧 هاتف ولي الأمر:</b> {s.get('parent_phone', 'غير متوفر')} <br>
                    <b>📅 تاريخ توقيع العقد:</b> {s.get('contract_date', 'غير متوفر')}
                </div>
                <div style="color:#666666; font-size:13px; background:#f8f9fa; padding:8px 12px; border-radius:6px; border-right:3px solid #ccc; margin-top:8px;">
                    📝 <b>ملاحظات إدارية:</b> {s['notes'] if s['notes'] else 'لا يوجد ملاحظات مسجلة'}
                </div>
            </div>
        """, unsafe_allow_html=True)
        
        with st.expander(f"⚙️ لوحة التحكم بالمستندات والإجراءات لـ ({s['name']})"):
            st.write("📂 **إدارة المرفقات والمستندات الثبوتية:**")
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
                        # يفتح واجهة الكاميرا أو ألبوم الصور تلقائياً على الهواتف الذكية
                        new_f = st.file_uploader(f"رفع {label}", type=['pdf', 'jpg', 'png', 'jpeg'], key=f"up_{db_col}_{sid}")
                        if new_f:
                            f_path = upload_file(new_f, s['name'], db_col)
                            supabase.table("students").update({db_col: f_path}).eq("id", sid).execute()
                            st.rerun()
            
            st.divider()
            st.write("🔄 **عمليات النقل والحذف السريع:**")
            edit_c1, edit_c2 = st.columns(2)
            
            with edit_c1:
                active_apts_list = [a['name'] for a in all_apartments if not a.get('is_deleted', False)]
                current_idx = active_apts_list.index(apt_name) if apt_name in active_apts_list else 0
                
                new_apt = st.selectbox("نقل الطالبة إلى شقة أخرى:", active_apts_list, index=current_idx, key=f"mv_{sid}")
                if st.button("تأكيد النقل السكني", key=f"btn_mv_{sid}", use_container_width=True):
                    target = next(a for a in all_apartments if a["name"] == new_apt)
                    supabase.table("students").update({"apartment_id": target['id']}).eq("id", sid).execute()
                    st.rerun()
                    
            with edit_c2:
                st.write("") 
                st.write("")
                if st.button("🗑️ إرسال الطالبة إلى سلة المحذوفات", type="primary", key=f"del_{sid}", use_container_width=True):
                    supabase.table("students").update({"is_deleted": True}).eq("id", sid).execute()
                    st.rerun()

# ==========================================
# التبويب الثاني: تسجيل طالبة جديدة
# ==========================================
with tab2:
    st.subheader("➕ تسجيل وتسكين طالبة جديدة")
    
    active_apts_only = [a['name'] for a in all_apartments if not a.get('is_deleted', False)]
    
    if not active_apts_only:
        st.warning("⚠️ لا توجد شقق نشطة متاحة في النظام حالياً. يرجى إضافة شقة أولاً من تبويب 'إدارة الشقق'.")
    else:
        with st.form("add_student_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            n_name = col1.text_input("اسم الطالبة الكامل *")
            n_apt = col2.selectbox("تخصيص الشقة السكنية *", active_apts_only)
            
            col3, col4 = st.columns(2)
            n_phone = col3.text_input("رقم هاتف الطالبة الشخصي *")
            n_parent = col4.text_input("رقم هاتف ولي الأمر الحركي *")
            
            n_date = st.date_input("تاريخ توقيع وتحرير العقد الرسمي", datetime.date.today())
            n_notes = st.text_area("شروط خاصة أو ملاحظات إضافية")
            
            st.write("📄 **المرفقات المبدئية (يمكن تصويرها بالكاميرا أو تخطيها ورفعها لاحقاً):**")
            up1, up2, up3 = st.columns(3)
            f_id = up1.file_uploader("وثيقة الهوية الشخصية", type=['pdf', 'jpg', 'png', 'jpeg'])
            f_con = up2.file_uploader("نسخة عقد الإيجار", type=['pdf', 'jpg', 'png', 'jpeg'])
            f_kum = up3.file_uploader("سند الكمبيالة الموقع", type=['pdf', 'jpg', 'png', 'jpeg'])
            
            submitted = st.form_submit_button("💾 حفظ وإدخال بيانات الطالبة الفورية", use_container_width=True)
            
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
                    st.error("⚠️ يرجى تعبئة كافة الحقول الإجبارية التي تحتوي على علامة (*)")

# ==========================================
# التبويب الثالث: إدارة الشقق
# ==========================================
with tab3:
    st.subheader("🏢 لوحة التحكم وبناء الشقق الإيجارية")
    
    with st.expander("➕ إضافة شقة سكنية جديدة إلى النظام", expanded=False):
        with st.form("add_apartment_form", clear_on_submit=True):
            new_apt_name = st.text_input("اسم أو رقم الشقة الجديدة (مثال: شقة 4 - الطابق الثاني) *")
            apt_submitted = st.form_submit_button("🔨 إنشاء وإضافة الشقة الآن", use_container_width=True)
            
            if apt_submitted:
                if new_apt_name.strip():
                    supabase.table("apartments").insert({"name": new_apt_name.strip(), "is_deleted": False}).execute()
                    st.success("✅ تم إضافة الشقة بنجاح إلى النظام!")
                    st.rerun()
                else:
                    st.error("⚠️ يرجى كتابة اسم الشقة بشكل صحيح.")
                    
    st.divider()
    st.write("📋 **سجل الشقق الفعالة الحالية في السكن:**")
    
    active_apts_list = [a for a in all_apartments if not a.get('is_deleted', False)]
    if not active_apts_list:
        st.info("لا توجد شقق مسجلة وفعالة حالياً.")
        
    for apt in active_apts_list:
        # حساب عدد الطالبات في كل شقة ديناميكياً
        count_stds = len([s for s in all_students if not s.get('is_deleted', False) and s.get('apartment_id') == apt['id']])
        
        st.markdown(f"""
            <div style="background:#F4F6F6; padding:14px 20px; border-radius:10px; margin-bottom:10px; display:flex; justify-content:space-between; align-items:center; border: 1px solid #e5e8e8;">
                <span style="font-size:16px; font-weight:700; color:#1F618D;">🏢 {apt['name']}</span>
                <span style="background:#E5E8E8; padding:4px 10px; border-radius:6px; font-size:13px; color:#5D6D7E; font-weight:600;">عدد الطالبات: {count_stds}</span>
            </div>
        """, unsafe_allow_html=True)
        
        if st.button(f"🗑️ إرسال ({apt['name']}) إلى سلة المحذوفات", key=f"del_apt_{apt['id']}", use_container_width=True):
            supabase.table("apartments").update({"is_deleted": True}).eq("id", apt['id']).execute()
            st.rerun()

# ==========================================
# التبويب الرابع: سلة المحذوفات المشتركة
# ==========================================
with tab4:
    st.subheader("🗑️ سلة المحذوفات وإدارة البيانات المسترجعة")
    
    st.write("### 👥 سجل الطالبات المحذوفات مؤقتاً")
    deleted_students = [s for s in all_students if s.get('is_deleted', True)]
    
    if not deleted_students:
        st.info("سلة محذوفات الطالبات فارغة تماماً.")
    else:
        for ds in deleted_students:
            dsid = ds['id']
            st.markdown(f"**👤 {ds['name']}** (رقم الهاتف: {ds['phone']})")
            rc1, rc2 = st.columns(2)
            if rc1.button("🔄 استعادة النظام والطالبة", key=f"res_std_{dsid}", use_container_width=True):
                supabase.table("students").update({"is_deleted": False}).eq("id", dsid).execute()
                st.rerun()
            if rc2.button("❌ حذف قطعي ونهائي", key=f"perm_std_{dsid}", type="primary", use_container_width=True):
                for f_key in ['file_id', 'file_contract', 'file_kumbiala']:
                    if ds.get(f_key): delete_file(ds[f_key])
                supabase.table("students").delete().eq("id", dsid).execute()
                st.rerun()
            st.divider()
            
    st.write("### 🏢 سجل الشقق المحذوفة مؤقتاً")
    deleted_apartments = [a for a in all_apartments if a.get('is_deleted', True)]
    
    if not deleted_apartments:
        st.info("سلة محذوفات الشقق فارغة تماماً.")
    else:
        for da in deleted_apartments:
            daid = da['id']
            st.markdown(f"**🏢 {da['name']}**")
            rac1, rac2 = st.columns(2)
            if rac1.button("🔄 إعادة تفعيل الشقة السكنية", key=f"res_apt_{daid}", use_container_width=True):
                supabase.table("apartments").update({"is_deleted": False}).eq("id", daid).execute()
                st.rerun()
            if rac2.button("❌ تدمير وإزالة نهائية", key=f"perm_apt_{daid}", type="primary", use_container_width=True):
                supabase.table("apartments").delete().eq("id", daid).execute()
                st.rerun()
            st.divider()

# --- 6. التوقيع السفلي للنظام الخاص بالمطور ---
st.markdown("""
    <div class="footer-signature">
        Developed and Designed with Clean Architecture • <strong>Made by Sofian</strong>
    </div>
    """, unsafe_allow_html=True)