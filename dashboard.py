import os,time,requests,pandas as pd,streamlit as st
from dotenv import load_dotenv
load_dotenv()
API=os.getenv("API_BASE_URL","http://127.0.0.1:8000").rstrip("/")
st.set_page_config(page_title="MarginForge",page_icon="◈",layout="wide",initial_sidebar_state="expanded")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{background:linear-gradient(140deg,#07111f 0%,#0b1727 55%,#101e31 100%);color:#eaf1fb}
[data-testid="stSidebar"]{background:#0b1625;border-right:1px solid #1c3048}
[data-testid="stSidebar"] *{color:#dce8f7}
h1,h2,h3{font-family:'Space Grotesk',sans-serif!important;color:#f4f8ff!important}
.block-container{padding-top:1.7rem;max-width:1450px}
.mf-hero{padding:25px 28px;border:1px solid #25435a;border-radius:20px;background:radial-gradient(circle at 88% 15%,#1a5661 0,transparent 34%),linear-gradient(120deg,#12283d,#0e1b2b);margin-bottom:20px}
.mf-eyebrow{color:#54e1c1;font-size:12px;letter-spacing:2px;font-weight:700}
.mf-hero h1{font-size:34px;margin:8px 0 5px}.mf-hero p{color:#9eb3c9;margin:0}
.metric{background:linear-gradient(145deg,#13263b,#101e2f);border:1px solid #213950;border-radius:16px;padding:18px 20px}
.metric .label{color:#90a9c3;font-size:12px;text-transform:uppercase;letter-spacing:1px}.metric .value{font-size:27px;font-weight:700;color:#f3f8ff;margin-top:5px}.metric .sub{color:#54e1c1;font-size:12px;margin-top:3px}
.stButton>button{border-radius:10px;border:1px solid #2e596a;background:linear-gradient(90deg,#16a995,#0e8b91);color:white;font-weight:700;min-height:42px}
.stTextInput input,.stNumberInput input,.stSelectbox div[data-baseweb="select"]{background:#0d1b2a!important;color:#edf5ff!important;border-color:#2a4058!important;border-radius:10px!important}
[data-testid="stDataFrame"]{border:1px solid #22394e;border-radius:12px;overflow:hidden}
section[data-testid="stForm"]{background:#101f30;border:1px solid #243b52;padding:18px;border-radius:15px}
small,.stCaption{color:#8fa6bf!important}
</style>""",unsafe_allow_html=True)
def call(method,path,token=None,**kwargs):
    headers={"Authorization":f"Bearer {token}"} if token else {}
    try:
        r=requests.request(method,API+path,headers=headers,timeout=12,**kwargs)
        if r.status_code>=400:
            try:
                detail=r.json().get("detail",r.text)
                if isinstance(detail,list):
                    detail="; ".join(str(err.get("msg",err)) for err in detail)
            except Exception: detail=r.text
            st.error(str(detail)); return None
        return r.json()
    except requests.RequestException as e:
        st.error(f"API connection failed: {e}. Start the FastAPI server first."); return None
if "token" not in st.session_state: st.session_state.token=None
if "last_activity" not in st.session_state: st.session_state.last_activity=time.time()
if st.session_state.token and time.time()-st.session_state.last_activity>300:
    st.session_state.token=None; st.warning("Session ended after 5 minutes of inactivity.")
if not st.session_state.token:
    _,center,_=st.columns([1,1.15,1])
    with center:
        st.markdown('<div class="mf-hero"><div class="mf-eyebrow">DYNAMIC PRICING & MARGIN INTELLIGENCE</div><h1>Margin<span style="color:#54e1c1">Forge</span></h1><p>Make every price a smarter business decision.</p></div>',unsafe_allow_html=True)
        url_reset_token=st.query_params.get("reset_token","")
        if url_reset_token:
            with st.form("reset_from_link"):
                st.subheader("Set a new password")
                st.caption("Reset link detected. Choose a new password for your account.")
                lnk_new_pw=st.text_input("New password",type="password",placeholder="Minimum 8 characters",key="link_new_password")
                lnk_confirm_pw=st.text_input("Confirm new password",type="password",placeholder="Re-enter your new password",key="link_confirm_password")
                lnk_submit=st.form_submit_button("Reset password",use_container_width=True)
            if lnk_submit:
                if len(lnk_new_pw)<8:
                    st.warning("Password must be at least 8 characters.")
                elif lnk_new_pw!=lnk_confirm_pw:
                    st.warning("Passwords do not match.")
                else:
                    res=call("POST","/auth/reset-password",json={"method":"link","code_or_token":url_reset_token,"new_password":lnk_new_pw})
                    if res:
                        st.query_params.pop("reset_token",None)
                        st.session_state.pop("forgot_preview",None)
                        st.success(res["message"])
            if st.button("Back to sign in",use_container_width=True,key="cancel_link_reset"):
                st.query_params.pop("reset_token",None); st.rerun()
            st.stop()
        sign_in_tab,sign_up_tab,forgot_tab=st.tabs(["Sign in","Create account","Forgot password"])
        with sign_in_tab:
            with st.form("login"):
                st.subheader("Welcome back")
                username=st.text_input("Username",placeholder="Your username",key="login_username")
                password=st.text_input("Password",type="password",placeholder="Your password",key="login_password")
                submitted=st.form_submit_button("Sign in securely",use_container_width=True)
            if submitted:
                result=call("POST","/auth/login",params={"username":username,"password":password})
                if result:
                    st.session_state.token=result["access_token"]; st.session_state.username=result["username"]; st.session_state.role=result.get("role","user"); st.session_state.last_activity=time.time(); st.rerun()
            st.caption("Demo admin is created on first API startup. Change credentials in .env before real use.")
        with sign_up_tab:
            with st.form("register"):
                st.subheader("Create your account")
                new_username=st.text_input("Username",placeholder="Choose a username (3+ characters)",key="register_username")
                new_email=st.text_input("Email",placeholder="you@example.com",key="register_email")
                new_password=st.text_input("Password",type="password",placeholder="Minimum 8 characters",key="register_password")
                confirm_password=st.text_input("Confirm password",type="password",placeholder="Re-enter your password",key="register_confirm_password")
                registered=st.form_submit_button("Create account",use_container_width=True)
            if registered:
                u=new_username.strip(); e=new_email.strip()
                if not u or not e or not new_password:
                    st.warning("Username, email, and password are required.")
                elif len(u)<3:
                    st.warning("Username must be at least 3 characters.")
                elif "@" not in e or "." not in e.split("@")[-1]:
                    st.warning("Please enter a valid email address.")
                elif len(new_password)<8:
                    st.warning("Password must be at least 8 characters.")
                elif new_password!=confirm_password:
                    st.warning("Passwords do not match.")
                else:
                    result=call("POST","/auth/register",json={"username":u,"email":e,"password":new_password})
                    if result:
                        st.session_state.token=result["access_token"]; st.session_state.username=result["username"]; st.session_state.role=result.get("role","user"); st.session_state.last_activity=time.time(); st.rerun()
            st.caption("New accounts are created with standard user access and Argon2 password hashing.")
        with forgot_tab:
            with st.form("forgot_request"):
                st.subheader("Forgot your password?")
                reset_ident=st.text_input("Registered email or username",placeholder="you@example.com or username",key="forgot_identifier")
                method_choice=st.radio("How would you like to reset?",["Send 6-digit OTP","Send reset link"],horizontal=True,key="forgot_method")
                req_submit=st.form_submit_button("Send reset instructions",use_container_width=True)
            if req_submit:
                ident_val=reset_ident.strip()
                method_val="otp" if "OTP" in method_choice else "link"
                if len(ident_val)<3:
                    st.warning("Please enter your registered email or username.")
                else:
                    res=call("POST","/auth/forgot-password",json={"identifier":ident_val,"method":method_val})
                    if res:
                        st.session_state.forgot_state={"identifier":ident_val,"method":method_val,"message":res["message"],"delivery":res.get("delivery"),"dev_preview":res.get("dev_preview"),"email_error":res.get("email_error")}
            fstate=st.session_state.get("forgot_state")
            if fstate:
                st.success(fstate["message"])
                preview=fstate.get("dev_preview")
                if fstate.get("delivery")=="dev_preview" and preview:
                    if fstate.get("email_error"):
                        st.warning(f"Email delivery failed ({fstate['email_error']}). Local dev preview shown below.")
                    else:
                        st.info("Local dev mode (SMTP not configured in .env): use the reset credential below.")
                    if "otp" in preview:
                        st.code(f"OTP: {preview['otp']}",language=None)
                    elif "reset_link" in preview:
                        st.markdown(f"[Open reset link]({preview['reset_link']})")
                        st.code(preview["reset_link"],language=None)
            st.divider()
            st.markdown("#### Reset password")
            default_idx=0 if not fstate or fstate.get("method")=="otp" else 1
            verify_method_label=st.radio("Reset method",["6-digit OTP","Reset link / token"],index=default_idx,horizontal=True,key="reset_verify_method")
            verify_method="otp" if "OTP" in verify_method_label else "link"
            with st.form("forgot_confirm"):
                verify_ident=st.text_input("Registered email or username (required for OTP)",value=(fstate["identifier"] if fstate else ""),placeholder="you@example.com or username",key="reset_identifier")
                code_label="6-digit OTP code" if verify_method=="otp" else "Reset link or token"
                code_placeholder="Enter 6-digit OTP" if verify_method=="otp" else "Paste reset link or token"
                code_or_token=st.text_input(code_label,placeholder=code_placeholder,key="reset_code_or_token")
                rst_new_pw=st.text_input("New password",type="password",placeholder="Minimum 8 characters",key="reset_new_password")
                rst_confirm_pw=st.text_input("Confirm new password",type="password",placeholder="Re-enter your new password",key="reset_confirm_password")
                rst_submit=st.form_submit_button("Update password",use_container_width=True)
            if rst_submit:
                code_val=code_or_token.strip()
                ident_val=verify_ident.strip()
                if verify_method=="otp" and len(ident_val)<3:
                    st.warning("Enter your registered email or username for OTP verification.")
                elif len(code_val)<4:
                    st.warning("Enter a valid OTP or reset token.")
                elif len(rst_new_pw)<8:
                    st.warning("New password must be at least 8 characters.")
                elif rst_new_pw!=rst_confirm_pw:
                    st.warning("Passwords do not match.")
                else:
                    payload={"method":verify_method,"code_or_token":code_val,"new_password":rst_new_pw}
                    if verify_method=="otp": payload["identifier"]=ident_val
                    res=call("POST","/auth/reset-password",json=payload)
                    if res:
                        st.session_state.pop("forgot_state",None)
                        st.success(res["message"])
            st.caption("Configure SMTP_HOST and SMTP_FROM in .env and set DEV_SHOW_RESET_CODE=false for real email delivery.")
    st.stop()
token=st.session_state.token; st.session_state.last_activity=time.time()
with st.sidebar:
    st.markdown("## ◈ MarginForge")
    st.caption("ADAPTIVE PRICING INTELLIGENCE")
    page=st.radio("Workspace",["Overview","Products & Pricing","Price History","Add Product","Settings"],label_visibility="collapsed")
    st.divider(); st.caption(f"Signed in as {st.session_state.get('username','admin')} ({st.session_state.get('role','user')})")
    if st.button("Sign out",use_container_width=True): st.session_state.token=None; st.rerun()
st.markdown('<div class="mf-hero"><div class="mf-eyebrow">LIVE PRICING WORKSPACE</div><h1>Smarter pricing.<br><span style="color:#54e1c1">Stronger margins.</span></h1><p>Demand signals, inventory context and competitor benchmarks in one decision space.</p></div>',unsafe_allow_html=True)
summary=call("GET","/api/summary",token)
if page=="Overview":
    if summary:
        metrics=[("PRODUCTS",summary["products"],"Catalogue coverage"),("UNITS IN STOCK",f'{summary["stock"]:,}',"Inventory snapshot"),("AVERAGE PRICE",f'₹{summary["avg_price"]:,.0f}',"Current catalogue average"),("PRICE UPDATES TODAY",summary["price_updates_today"],"Recorded changes")]
        cols=st.columns(4)
        for col,(label,value,sub) in zip(cols,metrics): col.markdown(f'<div class="metric"><div class="label">{label}</div><div class="value">{value}</div><div class="sub">{sub}</div></div>',unsafe_allow_html=True)
    st.markdown("### Market pulse")
    products=call("GET","/api/products",token,params={"limit":500})
    if products:
        df=pd.DataFrame(products); a,b=st.columns([1.5,1])
        with a:
            st.markdown("#### Catalogue snapshot")
            st.dataframe(df[["sku","name","category","current_price","competitor_price","stock"]],use_container_width=True,hide_index=True)
        with b:
            st.markdown("#### Stock by category")
            chart=df.groupby("category")["stock"].sum().sort_values(ascending=False)
            st.bar_chart(chart)
        st.caption("Recommendations are decision-support scenarios. Validate them before applying to live storefront prices.")
elif page=="Products & Pricing":
    st.markdown("### Product pricing lab")
    q=st.text_input("Search SKU or product",placeholder="Search catalogue...")
    products=call("GET","/api/products",token,params={"q":q,"limit":500})
    if products:
        df=pd.DataFrame(products); st.dataframe(df[["sku","name","category","cost","current_price","competitor_price","stock"]],use_container_width=True,hide_index=True)
        sku=st.selectbox("Select product SKU",df.sku.tolist(),format_func=lambda x:f"{x} — {df.loc[df.sku==x,'name'].iloc[0]}")
        p=df[df.sku==sku].iloc[0]
        with st.form("recommend"):
            x,y,z=st.columns(3)
            demand=x.slider("Demand multiplier",.2,5.0,1.0,.1)
            elasticity=y.slider("Price elasticity",-4.0,-.1,-1.25,.05)
            comp_val=0.0 if pd.isna(p.competitor_price) else float(p.competitor_price)
            competitor=z.number_input("Competitor price override (0 = saved)",min_value=0.0,value=comp_val,step=10.0)
            stock=st.number_input("Inventory override (-1 = saved)",min_value=-1,value=-1,step=1)
            go=st.form_submit_button("Calculate recommendation",use_container_width=True)
        if go:
            apply_params={"demand_multiplier":demand,"elasticity":elasticity,"competitor_price_override":competitor or None,"inventory_override":None if stock<0 else int(stock)}
            payload={"sku":sku,**apply_params}
            rec=call("POST","/api/pricing/recommend",token,json=payload)
            if rec:
                st.session_state.last_rec={"sku":sku,"rec":rec,"params":apply_params}
        last=st.session_state.get("last_rec")
        if last and last["sku"]==sku:
            rec=last["rec"]
            l,r=st.columns(2)
            l.metric("Suggested price",f'₹{rec["recommended_price"]:,.2f}',f'{rec["change_percent"]:+.2f}%')
            r.metric("Scenario revenue",f'₹{rec["estimated_revenue"]:,.2f}',f'Expected units {rec["estimated_units"]:,.1f}')
            st.info(rec["reason"]); st.caption(f'Model: {rec["model"]} • Scenario profit estimate: ₹{rec["estimated_profit"]:,.2f}')
            if st.button("Apply price and record audit event",key=f"apply_{sku}"):
                result=call("POST",f'/api/pricing/apply/{sku}',token,json=last["params"])
                if result:
                    st.session_state.pop("last_rec",None)
                    st.success(f'Applied price ₹{result["new_price"]:,.2f}')
    else:
        st.info("No matching products found.")
elif page=="Price History":
    st.markdown("### Price change audit trail")
    events=call("GET","/api/events",token,params={"limit":300})
    if events: st.dataframe(pd.DataFrame(events),use_container_width=True,hide_index=True)
    else: st.info("No price updates have been applied yet.")
elif page=="Add Product":
    st.markdown("### Add product to catalogue")
    with st.form("add_product"):
        a,b=st.columns(2); sku=a.text_input("SKU"); name=b.text_input("Product name")
        c,d=st.columns(2); category=c.text_input("Category",value="General"); cost=d.number_input("Unit cost (₹)",min_value=0.0,step=10.0)
        e,f=st.columns(2); price=e.number_input("Current price (₹)",min_value=.01,value=100.0,step=10.0); comp=f.number_input("Competitor price (₹, 0 if unknown)",min_value=0.0,step=10.0)
        stock=st.number_input("Stock quantity",min_value=0,step=1)
        submit=st.form_submit_button("Save product",use_container_width=True)
    if submit:
        if not sku.strip() or not name.strip(): st.warning("SKU and product name are required.")
        else:
            res=call("POST","/api/products",token,json={"sku":sku.strip(),"name":name.strip(),"category":category,"cost":cost,"current_price":price,"competitor_price":comp or None,"stock":int(stock)})
            if res: st.success("Product saved to PostgreSQL.")
elif page=="Settings":
    st.markdown("### Workspace settings")
    st.write("Backend API:",API); st.write("Database: PostgreSQL"); st.write("Session idle timeout: 5 minutes (dashboard session)")
    st.warning("Change the initial admin password and SECRET_KEY in .env before exposing this application beyond localhost. Use HTTPS and a production identity provider for deployment.")
st.markdown("<div style='margin-top:35px;border-top:1px solid #20364c;padding-top:14px;color:#6f89a5;font-size:12px'>MARGINFORGE · ADAPTIVE DYNAMIC PRICING · DECISION SUPPORT, NOT AUTOMATED GUARANTEED OPTIMAL PRICING</div>",unsafe_allow_html=True)
