"""
📱 Phân Loại Số Đẹp + Phong Thủy KTC + Sim Kinh Dịch SKD
Streamlit Cloud version — merged from sim_classifier.py + app.py
"""
import streamlit as st
import pandas as pd
import os, csv, datetime, io

# ══════════════════════════════════════════════════════════════
# PHONG THỦY - BÁT CỰC LINH SỐ (KTC)
# ══════════════════════════════════════════════════════════════
CAT_TINH = {
    "Thiên Y":  {"13","31","68","86","49","94","27","72"},
    "Sinh Khí": {"14","41","76","67","39","93","28","82"},
    "Diên Niên":{"19","91","78","87","34","43","26","62"},
    "Phục Vị":  {"11","22","33","44","66","77","88","99"},
}
HUNG_TINH = {
    "Lục Sát":   {"16","61","47","74","38","83","29","92"},
    "Họa Hại":   {"17","71","89","98","46","64","23","32"},
    "Tuyệt Mệnh":{"12","21","69","96","37","73","48","84"},
    "Ngũ Quỷ":   {"18","81","79","97","36","63","24","42"},
}

def _lookup_pair(pair):
    for n, ps in CAT_TINH.items():
        if pair in ps: return (n, 'cat')
    for n, ps in HUNG_TINH.items():
        if pair in ps: return (n, 'hung')
    return None

def _find_csn(digits):
    results = []
    for i in range(len(digits)):
        if digits[i] == '5' and i > 0 and i < len(digits) - 1:
            pair = digits[i-1] + digits[i+1]
            info = _lookup_pair(pair)
            if info:
                results.append((i, pair, info[0], info[1], digits[i-1:i+2]))
    return results

def analyze_phongthuy(phone):
    digits = phone[1:]
    if '0' in digits: return None
    pairs = [digits[i:i+2] for i in range(len(digits)-1)]
    cat_found, hung_found = [], []
    for pair in pairs:
        for n, ps in CAT_TINH.items():
            if pair in ps: cat_found.append((pair, n))
        for n, ps in HUNG_TINH.items():
            if pair in ps: hung_found.append((pair, n))
    csn = _find_csn(digits)
    csn_cat = [(t,p,n) for _,p,n,st,t in csn if st=='cat']
    csn_hung = [(t,p,n) for _,p,n,st,t in csn if st=='hung']
    pair_types = []
    for pair in pairs:
        pt = None
        for ps in CAT_TINH.values():
            if pair in ps: pt='cat'; break
        if not pt:
            for ps in HUNG_TINH.values():
                if pair in ps: pt='hung'; break
        pair_types.append(pt)

    hlk, hlk_detail = False, []

    # ── Check HLK cặp thường liên tiếp ──
    for i in range(len(pair_types)-1):
        if pair_types[i]=='hung' and pair_types[i+1]=='hung':
            hlk = True; hlk_detail.append(f"{pairs[i]}-{pairs[i+1]}")

    # ── Check HLK giữa cặp thường và cụm CSN (số 5 cầu nối) ──
    # VD: 1853 → cặp 18(hung) kề CSN 853→83(hung) = HLK ✓
    # VD: 654↔458 dùng chung chữ số 4 → 648=fail, KHÔNG tính HLK
    for (ci, cp, cn, cs, ct) in csn:
        if cs != 'hung':
            continue
        # Cặp thường ngay TRƯỚC cụm CSN — kết thúc tại digits[ci-1]
        if ci >= 2:
            pre = digits[ci-2:ci]
            if '5' not in pre:          # bỏ qua nếu là CSN liền kề
                pre_info = _lookup_pair(pre)
                if pre_info and pre_info[1] == 'hung':
                    hlk = True
                    hlk_detail.append(f"{pre}-{ct}")
        # Cặp thường ngay SAU cụm CSN — bắt đầu tại digits[ci+1]
        if ci + 2 < len(digits):
            post = digits[ci+1:ci+3]
            if '5' not in post:         # bỏ qua nếu là CSN liền kề
                post_info = _lookup_pair(post)
                if post_info and post_info[1] == 'hung':
                    hlk = True
                    hlk_detail.append(f"{ct}-{post}")

    # Check đuôi hung: 2 số cuối không được là cặp hung tinh
    tail_pair = digits[-2:]
    duoi_hung = False
    for ps in HUNG_TINH.values():
        if tail_pair in ps: duoi_hung = True; break
    cc = len(cat_found)+len(csn_cat); hc = len(hung_found)+len(csn_hung)
    if cc==0 and hc==0: return None
    dt = "Thuần Cát" if hc==0 else "Thuần Hung" if cc==0 else "Cát > Hung" if cc>=hc else "Hung > Cát"
    mixed = cc>0 and hc>0
    ktc = "✅ OK" if (mixed and not hlk and not duoi_hung) else "❌ NOK"
    summary = f"{ktc} | {dt}"
    if hlk: summary += " ⛔HLK"
    if duoi_hung: summary += " ⛔ĐH"
    cs, hs = {}, {}
    for p,n in cat_found: cs.setdefault(n,[]).append(p)
    for p,n in hung_found: hs.setdefault(n,[]).append(p)
    csn_cs, csn_hs = {}, {}
    for t,p,n in csn_cat: csn_cs.setdefault(n,[]).append(f"{t}=x2({p})")
    for t,p,n in csn_hung: csn_hs.setdefault(n,[]).append(f"{t}=x2({p})")
    return {'cat_summary':cs,'hung_summary':hs,'csn_cat_summary':csn_cs,'csn_hung_summary':csn_hs,
            'cat_count':cc,'hung_count':hc,'summary':summary,'detail_type':dt,'ktc_rule':ktc,
            'hung_lien_ke':hlk,'hung_lien_ke_detail':hlk_detail,
            'duoi_hung':duoi_hung,'duoi_hung_pair':tail_pair if duoi_hung else None}

# ══════════════════════════════════════════════════════════════
# SIM KINH DỊCH (SKD)
# ══════════════════════════════════════════════════════════════
SKD_TABLE = {
    1:("Đại triển hồng đồ, khả được thành công","Cát"),
    2:("Thăng trầm không số, về già vô công","Bình thường"),
    3:("Ngày ngày tiến tới, vạn sự thuận toàn","Đại cát"),
    4:("Tiền đồ gai gốc, dầu khổ theo đuổi","Hung"),
    5:("Làm ăn phát đạt, lợi danh đều có","Đại cát"),
    6:("Trời cho số phận có thể thành công","Cát"),
    7:("Ôn hòa êm dịu nhất phải thành công","Cát"),
    8:("Qua giai đoạn gian nan, có ngày thành công","Cát"),
    9:("Tự làm có sức thật bại khó lường","Hung"),
    10:("Tâm sức làm không, không được đến bờ","Đại hung"),
    11:("Vững đi từng bước, được người trọng vọng","Cát"),
    12:("Gầy gò yếu đuối, mọi việc khó thành","Hung"),
    13:("Trời cho cát vận, được người kính trọng","Cát"),
    14:("Nửa được nửa bại, dựa vào nghị lực","Bình thường"),
    15:("Đại sự thành tựu, nhất định hưng vượng","Cát"),
    16:("Thành tựu to lớn, tên tuổi lừng danh","Đại cát"),
    17:("Quý nhân trợ giúp, sẽ được thành công","Cát"),
    18:("Thuận lợi xương thịnh, trăm việc trôi chảy","Đại cát"),
    19:("Nội ngoại bất hòa, khó khăn muôn phát","Hung"),
    20:("Vượt mọi gian nan, lo xa nghĩ hoài","Hung"),
    21:("Chuyên tâm kinh doanh hay dung trí","Cát"),
    22:("Có tài không vận, việc không gặp may","Hung"),
    23:("Tên tuổi 4 phương, sẽ thành đại nghiệp","Đại cát"),
    24:("Phải dựa tự lập sẽ thành đại nghiệp","Cát"),
    25:("Thiên thời địa lợi vì được nhân cách","Cát"),
    26:("Bão táp phong ba qua được hiểm nguy","Hung"),
    27:("Lúc thắng lúc thua giữ được thành công","Cát"),
    28:("Tiến mãi không lùi trí tuệ được dung","Đại cát"),
    29:("Cát hung chia đỗ, được thua mỗi nửa","Hung"),
    30:("Danh lợi được mùa đại sự thành công","Đại cát"),
    31:("Con rồng trong nước thành công sẽ đến","Đại cát"),
    32:("Dùng trí lâu dài, sẽ được thịnh vượng","Cát"),
    33:("Rủi ro không ngừng khó có thành công","Hung"),
    34:("Số phận trung cát tiến lùi bảo thủ","Bình thường"),
    35:("Trời nổi bập bùng thường hay gặp nạn","Hung"),
    36:("Tránh được điểm ác, thuận buồm xuôi gió","Cát"),
    37:("Danh thì được tiếng lợi thì bằng không","Bình thường"),
    38:("Đường rộng thênh thang nhìn thấy tương lai","Đại cát"),
    39:("Lúc thịnh lúc suy chìm nổi vô định","Bình thường"),
    40:("Thiên ý cát vận tiền đồ sang sửa","Đại cát"),
    41:("Sự nghiệp không chuyên hầu như không thành","Hung"),
    42:("Nhẫn nhịn chịu đựng, xấu sẽ thành tốt","Cát"),
    43:("Cây xanh trổ lá đột nhiên thành công","Cát"),
    44:("Ngược với ý mình tham công lỡ việc","Hung"),
    45:("Quanh co khúy khỵu khó khăn kéo dài","Hung"),
    46:("Quý nhân giúp đỡ thành công đại sự","Đại cát"),
    47:("Danh lợi đều có thành công tốt đẹp","Đại cát"),
    48:("Cặp cát được cát gặp hung thì hung","Bình thường"),
    49:("Hung cát cùng có, một thành một bại","Bình thường"),
    50:("Một thịnh một suy bập bùn sóng gió","Bình thường"),
    51:("Trời quang mây tạnh nay được thành công","Cát"),
    52:("Sướng thịnh nửa số cát trước hung sau","Hung"),
    53:("Nỗ lực hết mình thành công ích ơi","Bình thường"),
    54:("Bề ngoài tươi sang ẩn họa sẽ tới","Hung"),
    55:("Ngược lại ý mình, có có thành công","Đại hung"),
    56:("Nỗ lực phấn đấu phận tốt quay về","Cát"),
    57:("Bập bênh nhiều chuyến hung trước tốt sau","Bình thường"),
    58:("Gặp việc do dự khó có thành công","Hung"),
    59:("Mơ mơ hồ hồ khó có định phương hướng","Bình thường"),
    60:("Mây che nửa trăng dấu hiệu phong ba","Hung"),
    61:("Lo nghĩ nhiều điều mọi việc không thành","Hung"),
    62:("Biết hướng nỗ lực con đường phồn vinh","Cát"),
    63:("Mười việc chín không mất công mất sức","Hung"),
    64:("Cát vận tự đến, có được thành công","Cát"),
    65:("Nội ngoại bất hòa thiếu thốn tin nhiệm","Bình thường"),
    66:("Mọi việc như ý phú quý tự đến","Đại cát"),
    67:("Nắm được thời cơ, thành công sẽ đến","Cát"),
    68:("Lo trước nghĩ sau thường hay gặp nạn","Hung"),
    69:("Bập bên khó tránh vất vả","Hung"),
    70:("Cát hung đều có chỉ dư chí khí","Bình thường"),
    71:("Được rồi lại mất khó có bình yên","Hung"),
    72:("An lạc tự đến tự nhiên cát tường","Cát"),
    73:("Như là vô mưu khó được thành đạt","Bình thường"),
    74:("Trong lành có hung tiến không bằng lùi","Bình thường"),
    75:("Nhiều điều đại hung, hiện tượng phân tán","Đại hung"),
    76:("Khổ trước sướng sau, không bị thất bại","Cát"),
    77:("Nửa được nửa mất sang mà không thực","Bình thường"),
    78:("Tiền đồ tươi sang trăm đầy hy vọng","Đại cát"),
    79:("Được rồi lại mất lo cũng bằng không","Hung"),
    80:("Số phận cao nhất, sẽ được thành công","Đại cát"),
}
SKD_OK = {k for k,v in SKD_TABLE.items() if v[1] in ("Đại cát","Cát","Bình thường")}

def calc_skd(phone):
    digits = phone.replace(".","").replace("-","").replace(" ","")
    tail4 = int(digits[-4:])
    f4 = (tail4/80) - int(tail4/80); que4 = round(f4*80)
    if que4==0: que4=80
    tail6 = int(digits[-6:])
    f6 = (tail6/80) - int(tail6/80); que6 = round(f6*80)
    if que6==0: que6=80
    i4 = SKD_TABLE.get(que4,("?","?")); i6 = SKD_TABLE.get(que6,("?","?"))
    ok4 = que4 in SKD_OK; ok6 = que6 in SKD_OK
    return {'que4':que4,'luan4':i4[0],'rating4':i4[1],'ok4':ok4,
            'que6':que6,'luan6':i6[0],'rating6':i6[1],'ok6':ok6,
            'skd_summary':"✅ OK" if (ok4 and ok6) else "❌ NOK"}

# ══════════════════════════════════════════════════════════════
# SỐ ĐẸP + HELPERS
# ══════════════════════════════════════════════════════════════
def normalize_phone(raw):
    s = str(raw).strip().replace(" ","").replace(".","").replace("-","").replace("(","").replace(")","")
    if s.endswith(".0"): s = s[:-2]
    s = ''.join(c for c in s if c.isdigit())
    if len(s)==9 and s[0]!='0': s='0'+s
    if s.startswith('84') and len(s) in (11,12): s='0'+s[2:]
    if s.startswith('084') and len(s) in (12,13): s='0'+s[3:]
    if 10<=len(s)<=11 and s.startswith('0'): return s
    return None

def detect_categories(phone, year_min, year_max):
    digits = phone[1:]; tail = digits; tail6 = digits[-6:] if len(digits)>=6 else ""; cats = []
    if len(tail)>=6 and len(set(tail[-6:]))==1: cats.append("Lục quý")
    elif len(tail)>=5 and len(set(tail[-5:]))==1: cats.append("Ngũ quý")
    elif len(tail)>=4 and len(set(tail[-4:]))==1: cats.append("Tứ quý")
    elif len(tail)>=3 and len(set(tail[-3:]))==1: cats.append("Tam hoa")
    if len(tail6)==6:
        a,b=tail6[0],tail6[1]
        if a!=b and tail6==a+b+a+b+a+b: cats.append("Taxi")
    if len(tail)>=4 and "Taxi" not in cats:
        t4=tail[-4:]; a,b=t4[0],t4[1]
        if a!=b and t4==a+b+a+b: cats.append("Gánh")
    for l in range(min(len(tail),10),3,-1):
        sub=tail[-l:]
        if all(int(sub[i])==int(sub[i-1])+1 for i in range(1,len(sub))): cats.append("Tiến"); break
    for l in range(min(len(tail),10),3,-1):
        sub=tail[-l:]
        if all(int(sub[i])==int(sub[i-1])-1 for i in range(1,len(sub))): cats.append("Lùi"); break
    if len(set(digits))==3: cats.append("3 phím")
    if len(tail6)==6:
        try:
            dd,mm,yy=int(tail6[0:2]),int(tail6[2:4]),int(tail6[4:6])
            if 1<=dd<=31 and 1<=mm<=12:
                for y in [1900+yy,2000+yy]:
                    if year_min<=y<=year_max:
                        try: datetime.date(y,mm,dd); cats.append("Ngày sinh"); break
                        except: pass
        except: pass
    return cats

def format_phone(p):
    if len(p)==10: return f"{p[:4]}.{p[4:7]}.{p[7:]}"
    return p

def read_phones_from_upload(uploaded_file):
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    rows = []
    if ext in ('.xlsx', '.xls'):
        # Thử openpyxl trước (nhanh, nhẹ)
        try:
            import openpyxl
            wb = openpyxl.load_workbook(uploaded_file, read_only=True, data_only=True)
            ws = wb[wb.sheetnames[0]]
            for row in ws.iter_rows(values_only=True): rows.append(list(row))
            wb.close()
        except Exception:
            # Fallback pandas — hỗ trợ .xls cũ và file bị lỗi nhẹ
            try:
                import pandas as pd
                uploaded_file.seek(0)
                engine = 'openpyxl' if ext == '.xlsx' else 'xlrd'
                df = pd.read_excel(uploaded_file, header=None, dtype=str, engine=engine)
                rows = df.fillna('').values.tolist()
            except Exception as e:
                st.error(
                    f"❌ Không đọc được file Excel.\n\n"
                    f"**Nguyên nhân thường gặp:** file `.xls` (Excel 97-2003) hoặc file bị hỏng.\n\n"
                    f"**Cách khắc phục:** Mở file → Lưu lại dạng **.xlsx** → Upload lại.\n\n"
                    f"`{e}`"
                )
                return []
    elif ext == '.csv':
        content = uploaded_file.read().decode('utf-8-sig')
        for row in csv.reader(content.splitlines()): rows.append(row)
    else:
        st.error("❌ Chỉ chấp nhận file .xlsx, .xls, hoặc .csv")
        return []
    if not rows: return []
    cc = {}
    for row in rows:
        for ci,cell in enumerate(row):
            if cell is not None and normalize_phone(cell): cc[ci]=cc.get(ci,0)+1
    if not cc: return []
    bc = max(cc, key=cc.get); phones, seen = [], set()
    for row in rows:
        if bc<len(row):
            p=normalize_phone(row[bc])
            if p and p not in seen: seen.add(p); phones.append(p)
    return phones

def export_to_excel(sheets_dict):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine='openpyxl') as w:
        for name, df_sheet in sheets_dict.items():
            if not df_sheet.empty: df_sheet.to_excel(w, sheet_name=name[:31], index=False)
    buf.seek(0); return buf

# ══════════════════════════════════════════════════════════════
# PROCESS
# ══════════════════════════════════════════════════════════════
@st.cache_data
def process_phones(phones_tuple, year_min, year_max):
    results = []
    for p in phones_tuple:
        cats = detect_categories(p, year_min, year_max)
        pt = analyze_phongthuy(p)
        skd = calc_skd(p)
        row = {'phone':p, 'phone_fmt':format_phone(p),
               'categories':", ".join(cats) if cats else "", 'has_beauty':len(cats)>0,
               'ktc_rule':pt['ktc_rule'] if pt else "N/A", 'ktc_detail':pt['detail_type'] if pt else "",
               'ktc_summary':pt['summary'] if pt else "N/A (có số 0)",
               'ktc_cc':pt['cat_count'] if pt else 0, 'ktc_hc':pt['hung_count'] if pt else 0,
               'ktc_cat_str':"", 'ktc_hung_str':"",
               'ktc_hlk':pt.get('hung_lien_ke',False) if pt else False,
               'ktc_hlk_str':", ".join(pt['hung_lien_ke_detail']) if pt and pt.get('hung_lien_ke') else "",
               'ktc_duoi_hung':pt.get('duoi_hung',False) if pt else False,
               'ktc_duoi_hung_pair':pt.get('duoi_hung_pair','') if pt else "",
               'has_pt':pt is not None,
               'skd_summary':skd['skd_summary'],
               'skd_q4':skd['que4'],'skd_r4':skd['rating4'],'skd_l4':skd['luan4'],
               'skd_q6':skd['que6'],'skd_r6':skd['rating6'],'skd_l6':skd['luan6']}
        if pt:
            cs=[f"{n}({','.join(ps)})" for n,ps in pt['cat_summary'].items()]
            for n,ps in pt.get('csn_cat_summary',{}).items(): cs.append(f"x2{n}({','.join(ps)})")
            hs=[f"{n}({','.join(ps)})" for n,ps in pt['hung_summary'].items()]
            for n,ps in pt.get('csn_hung_summary',{}).items(): hs.append(f"x2{n}({','.join(ps)})")
            row['ktc_cat_str']=", ".join(cs); row['ktc_hung_str']=", ".join(hs)
        results.append(row)
    return pd.DataFrame(results)

# ══════════════════════════════════════════════════════════════
# STREAMLIT UI
# ══════════════════════════════════════════════════════════════
st.set_page_config(page_title="Phân Loại Số Đẹp", page_icon="📱", layout="wide")
st.markdown("<h2 style='text-align:center'>📱 Phân Loại Số Đẹp + Phong Thủy + SKD</h2>", unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ Cài đặt")
    uploaded = st.file_uploader("📂 Upload Excel / CSV", type=["xlsx","xls","csv"])
    c1,c2 = st.columns(2)
    with c1: ym = st.number_input("Năm sinh từ", value=1970, min_value=1900, max_value=2025)
    with c2: yx = st.number_input("đến", value=2010, min_value=1900, max_value=2025)
    search = st.text_input("🔍 Tìm số")

if uploaded:
    phones = read_phones_from_upload(uploaded)
    if not phones: st.error("Không tìm thấy SĐT hợp lệ."); st.stop()
    df = process_phones(tuple(phones), ym, yx)
    total=len(df); beauty=int(df['has_beauty'].sum()); ptv=int(df['has_pt'].sum())
    ktc_ok=int((df['ktc_rule']=="✅ OK").sum()); skd_ok=int((df['skd_summary']=="✅ OK").sum())
    m1,m2,m3,m4,m5=st.columns(5)
    m1.metric("Tổng",f"{total:,}"); m2.metric("Số đẹp",f"{beauty:,}"); m3.metric("PT hợp lệ",f"{ptv:,}")
    m4.metric("OK KTC",f"{ktc_ok:,}"); m5.metric("OK SKD",f"{skd_ok:,}")
    if search:
        sq=search.replace(" ","").replace(".","").replace("-","")
        msk=df['phone'].str.contains(sq,na=False)
    else: msk=pd.Series([True]*len(df))

    tab1,tab2,tab3,tab4 = st.tabs(["✨ Số Đẹp","☯ Phong Thủy KTC","🔮 Sim Kinh Dịch","🎯 Tổng Hợp"])

    # ──── TAB 1: SỐ ĐẸP ────
    with tab1:
        dfb=df[msk & df['has_beauty']]
        bcats=["Tam hoa","Tứ quý","Ngũ quý","Lục quý","Taxi","Gánh","Tiến","Lùi","3 phím","Ngày sinh"]
        bcc={c:int(dfb['categories'].str.contains(c,na=False).sum()) for c in bcats}
        sel=st.radio("Loại:",["Tất cả"]+bcats,horizontal=True,key="b_r",
                     format_func=lambda x: f"{x} ({bcc[x]})" if x in bcc else f"Tất cả ({len(dfb)})")
        dfs=dfb[dfb['categories'].str.contains(sel,na=False)] if sel!="Tất cả" else dfb
        st.dataframe(dfs[['phone_fmt','categories']].rename(columns={'phone_fmt':'SĐT','categories':'Phân loại'}).reset_index(drop=True),
                     use_container_width=True, height=500)
        if not dfs.empty:
            sh={}
            for c in bcats:
                s=dfs[dfs['categories'].str.contains(c,na=False)][['phone_fmt','categories']]; s.columns=['SĐT','Phân loại']
                if not s.empty: sh[c]=s
            if sh: st.download_button("⬇️ Xuất Excel",export_to_excel(sh),"so-dep.xlsx",
                                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    # ──── TAB 2: PHONG THỦY KTC ────
    with tab2:
        dfp=df[msk & df['has_pt']]
        po=["Tất cả","✅ OK KTC","❌ NOK KTC","Thuần Cát","Thuần Hung","Cát > Hung","Hung > Cát","⛔ Hung LK","⛔ Đuôi Hung"]
        pc2={"Tất cả":len(dfp),"✅ OK KTC":int((dfp['ktc_rule']=="✅ OK").sum()),
             "❌ NOK KTC":int((dfp['ktc_rule']=="❌ NOK").sum()),
             "Thuần Cát":int((dfp['ktc_detail']=="Thuần Cát").sum()),
             "Thuần Hung":int((dfp['ktc_detail']=="Thuần Hung").sum()),
             "Cát > Hung":int((dfp['ktc_detail']=="Cát > Hung").sum()),
             "Hung > Cát":int((dfp['ktc_detail']=="Hung > Cát").sum()),
             "⛔ Hung LK":int(dfp['ktc_hlk'].sum()),
             "⛔ Đuôi Hung":int(dfp['ktc_duoi_hung'].sum())}
        sp=st.radio("Lọc:",po,horizontal=True,key="p_r",format_func=lambda x: f"{x} ({pc2.get(x,0)})")
        if sp=="✅ OK KTC": dpp=dfp[dfp['ktc_rule']=="✅ OK"]
        elif sp=="❌ NOK KTC": dpp=dfp[dfp['ktc_rule']=="❌ NOK"]
        elif sp=="⛔ Hung LK": dpp=dfp[dfp['ktc_hlk']==True]
        elif sp=="⛔ Đuôi Hung": dpp=dfp[dfp['ktc_duoi_hung']==True]
        elif sp in ("Thuần Cát","Thuần Hung","Cát > Hung","Hung > Cát"): dpp=dfp[dfp['ktc_detail']==sp]
        else: dpp=dfp
        st.dataframe(dpp[['phone_fmt','ktc_summary','ktc_cat_str','ktc_hung_str','ktc_hlk_str','ktc_duoi_hung_pair']].rename(
            columns={'phone_fmt':'SĐT','ktc_summary':'Tổng quan','ktc_cat_str':'Cát tinh','ktc_hung_str':'Hung tinh',
                     'ktc_hlk_str':'Hung LK','ktc_duoi_hung_pair':'Đuôi Hung'}
        ).reset_index(drop=True), use_container_width=True, height=500)
        if not dpp.empty:
            sh={}
            for lb,ft in [("OK KTC",dpp['ktc_rule']=="✅ OK"),("NOK KTC",dpp['ktc_rule']=="❌ NOK")]:
                s=dpp[ft][['phone_fmt','ktc_summary','ktc_cat_str','ktc_hung_str','ktc_hlk_str','ktc_duoi_hung_pair']]
                s.columns=['SĐT','Tổng quan','Cát tinh','Hung tinh','Hung LK','Đuôi Hung']
                if not s.empty: sh[f"PT-{lb}"]=s
            if sh: st.download_button("⬇️ Xuất Excel",export_to_excel(sh),"phong-thuy.xlsx",
                                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    # ──── TAB 3: SIM KINH DỊCH ────
    with tab3:
        dsk=df[msk]
        so=["Tất cả","✅ OK SKD","❌ NOK SKD","Đại cát","Cát","Bình thường","Hung","Đại hung"]
        sc2={"Tất cả":len(dsk),"✅ OK SKD":int((dsk['skd_summary']=="✅ OK").sum()),
             "❌ NOK SKD":int((dsk['skd_summary']=="❌ NOK").sum())}
        for r in ["Đại cát","Cát","Bình thường","Hung","Đại hung"]: sc2[r]=int((dsk['skd_r4']==r).sum())
        ss=st.radio("Lọc:",so,horizontal=True,key="s_r",format_func=lambda x: f"{x} ({sc2.get(x,0)})")
        if ss=="✅ OK SKD": dss=dsk[dsk['skd_summary']=="✅ OK"]
        elif ss=="❌ NOK SKD": dss=dsk[dsk['skd_summary']=="❌ NOK"]
        elif ss=="Đại cát": dss=dsk[(dsk['skd_r4']=="Đại cát")|(dsk['skd_r6']=="Đại cát")]
        elif ss in ("Cát","Bình thường","Hung","Đại hung"): dss=dsk[dsk['skd_r4']==ss]
        else: dss=dsk
        dc={'phone_fmt':'SĐT','skd_summary':'KQ','skd_q4':'Quẻ4','skd_r4':'ĐG4','skd_l4':'Luận4',
            'skd_q6':'Quẻ6','skd_r6':'ĐG6','skd_l6':'Luận6'}
        st.dataframe(dss[list(dc.keys())].rename(columns=dc).reset_index(drop=True),
                     use_container_width=True, height=500)
        if not dss.empty:
            sh={}
            for lb,ft in [("OK SKD",dss['skd_summary']=="✅ OK"),("NOK SKD",dss['skd_summary']=="❌ NOK"),
                          ("Đại cát",(dss['skd_r4']=="Đại cát")|(dss['skd_r6']=="Đại cát"))]:
                s=dss[ft][list(dc.keys())]; s.columns=list(dc.values())
                if not s.empty: sh[f"SKD-{lb}"]=s
            if sh: st.download_button("⬇️ Xuất Excel",export_to_excel(sh),"skd.xlsx",
                                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    # ──── TAB 4: TỔNG HỢP ────
    with tab4:
        st.markdown("**Tick chọn điều kiện — chỉ giữ số thỏa TẤT CẢ điều kiện đã tick:**")
        ca,cb,cc2 = st.columns(3)
        with ca:
            st.markdown("**🎨 Số đẹp**")
            ck_b = st.checkbox("Có số đẹp", False, key="cb")
        with cb:
            st.markdown("**☯ KTC**")
            ck_ko = st.checkbox("✅ OK KTC", True, key="cko")
            ck_nh = st.checkbox("Không Hung liền kề", True, key="cnh")
            ck_ndh = st.checkbox("Không đuôi hung", True, key="cndh")
        with cc2:
            st.markdown("**🔮 SKD**")
            ck_so = st.checkbox("✅ OK SKD", True, key="cso")
        dfc=df[msk].copy()
        if ck_b: dfc=dfc[dfc['has_beauty']==True]
        if ck_ko: dfc=dfc[dfc['ktc_rule']=="✅ OK"]
        if ck_nh: dfc=dfc[dfc['ktc_hlk']==False]
        if ck_ndh: dfc=dfc[dfc['ktc_duoi_hung']==False]
        if ck_so: dfc=dfc[dfc['skd_summary']=="✅ OK"]
        st.success(f"**{len(dfc):,}** số thỏa tất cả điều kiện / {total:,} tổng")
        st.dataframe(dfc[['phone_fmt','ktc_summary','skd_summary','skd_r4','skd_r6','categories']].rename(
            columns={'phone_fmt':'SĐT','ktc_summary':'KTC','skd_summary':'SKD','skd_r4':'SKD 4sc','skd_r6':'SKD 6sc','categories':'Số đẹp'}
        ).reset_index(drop=True), use_container_width=True, height=500)
        if not dfc.empty:
            sh={}
            main=dfc[['phone_fmt','ktc_summary','ktc_cat_str','ktc_hung_str','skd_summary','skd_r4','skd_l4','skd_r6','skd_l6','categories']].copy()
            main.columns=['SĐT','KTC','Cát tinh','Hung tinh','SKD','SKD 4sc','Luận 4sc','SKD 6sc','Luận 6sc','Số đẹp']
            sh['Tổng hợp']=main
            for c in ["Tam hoa","Tứ quý","Ngũ quý","Lục quý","Taxi","Gánh","Tiến","Lùi","3 phím","Ngày sinh"]:
                s=dfc[dfc['categories'].str.contains(c,na=False)][['phone_fmt','categories','ktc_summary','skd_summary']]
                s.columns=['SĐT','Loại','KTC','SKD']
                if not s.empty: sh[c]=s
            st.download_button("⬇️ Xuất Excel Tổng Hợp",export_to_excel(sh),"tong-hop.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
else:
    st.info("👈 Upload file Excel / CSV ở sidebar bên trái để bắt đầu.")
