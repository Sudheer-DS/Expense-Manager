import streamlit as st
import altair as alt
import pandas as pd
import numpy as np
from conf import BASE_URL
from datetime import datetime,date
from backend import server
from typing import Optional,Union
import base64


if "login" not in st.session_state:
    st.session_state.login = False
if "log_form" not in st.session_state:
    st.session_state.log_form = False
if "reg_form" not in st.session_state:
    st.session_state.reg_form = False
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "apply_filters" not in st.session_state:
    st.session_state.apply_filters = False
if "clear_filters" not in st.session_state:
    st.session_state.clear_filters = False
if "filterstab2" not in st.session_state:
    st.session_state.filterstab2 = False
if "save_flow" not in st.session_state:
    st.session_state.save_flow = False


def login_form():
    st.session_state.log_form = True
    st.session_state.reg_form = False

def register_form():
    st.session_state.log_form =False
    st.session_state.reg_form = True

def apply_filters():
    st.session_state.apply_filters = True
    st.session_state.clear_filters = False

def clear_filters():
    st.session_state.apply_filters = False
    st.session_state.clear_filters = True



def clear_btn2():
            st.session_state.defaulttab2 = True
            st.session_state.filterstab2 = False
            f_d2, f_c2 = (None, None), None
            

def apply_btn2():
            st.session_state.defaulttab2 = False
            st.session_state.filterstab2 = True
            

def logout():
    st.session_state.login = False
    st.session_state.user_id =None
    st.session_state.save_flow = False


    # --- Normalize start_date and end_date to datetime.date, guard against None ---
def normalize_date(val):
    if val is None:
        return date.today()  # fallback to today if missing
    if isinstance(val, str):
        try:
            return datetime.strptime(val, "%Y-%m-%d").date()
        except ValueError:
            return date.today()
    if isinstance(val, datetime):
        return val.date()

def get_df(user_id,f_d,f_c,clear_btn,apply_btn,default_end):
    # Default view (no filters)
    df = server.filter_date(st.session_state.user_id)

    if clear_btn:
        st.session_state["f_d"] = default_end
        st.session_state["f_c"] = []
        df = server.filter_date(user_id)
        st.write("filters cleared")
        
    elif apply_btn:
        if isinstance(f_d,tuple):
            start_date,end_date = f_d    # for tab2
        else: # single date case for tab1
            start_date,end_date = f_d,f_d
        categories_selected = bool(f_c)
        if categories_selected:
            df = server.filter_date(user_id,start_date,end_date)
            df = df[df["category"].str.lower().isin([c.lower() for c in f_c])]
            st.write("Date + category filters active")
        elif f_d != default_end: 
            df = server.filter_date(user_id, start_date, end_date)
            st.write("Date filter active")
        
        else:
            st.write("no filters active")

    return df


def diff_and_validate(original: pd.DataFrame, edited: pd.DataFrame):
    """
    Compare two DataFrames using index as the key.
    Return a unified DataFrame with [id, index, status, editable cols],
    plus validation errors and no_changes flag.
    """

    orig_ids = set(original.index)
    edit_ids = set(edited.index)

    added_ids   = edit_ids - orig_ids
    deleted_ids = orig_ids - edit_ids
    common_ids  = orig_ids & edit_ids

    editable_cols = ["expense_date", "amount", "category", "notes"]

    # Added rows
    added_rows = edited.loc[list(added_ids)].copy()
    if not added_rows.empty:
        added_rows["status"] = "New"
        added_rows["id"] = None
        added_rows["index"] = added_rows.index

    # Deleted rows
    deleted_rows = original.loc[list(deleted_ids)].copy()
    if not deleted_rows.empty:
        deleted_rows["status"] = "Deleted"
        deleted_rows["id"] = deleted_rows["id"]  # keep DB id
        deleted_rows["index"] = deleted_rows.index

    # Modified rows
    editable_cols = ["expense_date", "amount", "category", "notes"]

    modified_rows = []
    for rid in common_ids:
        # Normalize both rows: strip whitespace, unify types
        orig_row = original.loc[rid, editable_cols].astype(str).str.strip()
        edit_row = edited.loc[rid, editable_cols].astype(str).str.strip()

        # Convert to tuple for whole-row comparison
        orig_tuple = tuple(orig_row.replace("nan", pd.NA).tolist())
        edit_tuple = tuple(edit_row.replace("nan", pd.NA).tolist())

        if orig_tuple != edit_tuple:  # row differs if tuples differ
            # Find which columns changed
            changed_cols = [
                col for col, (o, e) in zip(editable_cols, zip(orig_tuple, edit_tuple))
                if o != e
            ]

            row = edited.loc[rid].to_dict()
            row["status"] = "Modified"
            row["id"] = original.loc[rid, "id"]
            row["index"] = rid
            row["changed_cols"] = changed_cols
            modified_rows.append(row)

    modified_rows = pd.DataFrame(modified_rows) if modified_rows else pd.DataFrame()
    # --- Combine all results ---
    combined = pd.concat([added_rows, deleted_rows, modified_rows], ignore_index=True)

    # --- Validation ---
    errors = []
    for idx, rec in combined.iterrows():
        # normalize category
        if pd.notna(rec.get("category")):
            combined.at[idx, "category"] = str(rec["category"]).strip().title()

        # business rule: amount must be > 0
        if rec.get("amount") is not None and rec["amount"] <= 0:
            errors.append(f"In Row {int(rec['index'])} : Amount must be greater than 0 → {rec['amount']}")

    # --- Duplicate detection ---
    dupe_mask = edited[editable_cols].duplicated(keep=False)
    if dupe_mask.any():
        dupes = edited.loc[dupe_mask]
        grouped = dupes.groupby(editable_cols)
        for _, group in grouped:
            row_nos = list(group.index)
            if len(row_nos) > 1:
                for i in range(len(row_nos)):
                    for j in range(i+1, len(row_nos)):
                        errors.append(f"Found duplicate row entries at row numbers: [{row_nos[i]}, {row_nos[j]}]")

    no_changes = combined.empty

    # Reorder preview columns: index first, then status, then editable cols
    preview_cols = ["index", "status"] + editable_cols
    if "id" in combined.columns:
        preview_cols = ["id"] + preview_cols
    combined = combined[preview_cols]
    combined["expense_date"] = combined["expense_date"].astype(str)
    return errors, combined, no_changes

def pre_login():
    
    col1,col2,col3 = st.columns([2,1,1])
        
    with col2:
        st.button("register",on_click=register_form)
            

    with col3:
        st.button("login/sing up",on_click=login_form)
            

    if st.session_state.log_form:
        with st.form("login_form", clear_on_submit=True):
            user_name = st.text_input("username")
            pwd = st.text_input("password",type="password")
            sub = st.form_submit_button("login")
            if sub:
                e, u_id = server.valid_user(user_name,pwd)
                st.session_state.log_form= False
                if e:
                    st.session_state.login = True
                    st.session_state.user_id = u_id
                    
                    st.rerun()    
                else:
                    st.error("invalid username or password")
                    
    if st.session_state.reg_form:
        with st.form("registration form", clear_on_submit=True):
            user_name = st.text_input("username")
            pwd = st.text_input("password",type="password")
            sub = st.form_submit_button("register")
            if sub:
                msg = server.new_users(user_name,pwd)
                if msg =="success":
                    st.success("registration successful")
                    st.write("please login to continue")
                        
                elif msg =="exists":
                    st.error("username already exists")
                else:
                    st.error("registration failed")
                    
                

def post_login():
    

    st.title("Expenses Management")        
    # Load expenses summary
    row_count, total_amount, s_date, e_date, categories = server.expenses_summary(
        st.session_state.user_id,
        slot=st.session_state.get("cache_slot", "single")
    )
    start_date = normalize_date(s_date)
    end_date   = normalize_date(e_date)

    if "thresholds" not in st.session_state:
        st.session_state.thresholds = {cat: 5000 for cat in categories}
    tab1, tab2, tab3 = st.tabs(["View Expenses", "Dashboard", "Settings"])
    
    # ---------------- Tab 1: View Expenses ----------------
    with tab1:
        if row_count >= 30:
            with st.expander("Filters", expanded=False):
                single_date = st.date_input("Choose date", value=(start_date,end_date),
                                            min_value=start_date, max_value=end_date, key="f_d_tab1")
                f_d =single_date #(single_date, single_date)
                f_c = st.multiselect("Choose categories", options=categories, key="f_c_tab1")

                def clear_filters_tab1():
                    st.session_state.f_d_tab1 = end_date
                    st.session_state.f_c_tab1 = []
                clear_btn = st.button("Clear filters", on_click=clear_filters_tab1, key="clear_btn_tab1")
                apply_btn = st.button("Apply filters", on_click=apply_filters, key="apply_btn_tab1")

            df = get_df(st.session_state.user_id, f_d, f_c, clear_btn, apply_btn, end_date)
        else:
            df = server.get_expenses(st.session_state.user_id,slot="single")
        df1 = df.drop(columns=["id"]) if not df.empty else pd.DataFrame(columns=["expense_date","amount","category","notes"])
        if not df1.empty:
            df1["expense_date"] = pd.to_datetime(df1["expense_date"]).dt.date

        edits = st.data_editor(
            df1,
            num_rows="dynamic",
            
            hide_index=False,
            column_config={
                "expense_date": st.column_config.DateColumn("expense_date", format="YYYY-MM-DD"),
                "amount": st.column_config.NumberColumn("Amount", format="%.2f", step=10),
                "category": st.column_config.TextColumn(
                    "Category",
                    help="Choose existing or type a new category"
                    
                ),
                "notes": st.column_config.TextColumn("Notes")
            }
        )

        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 Save"):
                st.session_state.save_flow = True
        with col2:

            if st.button("🗑️ Discard Changes"):
                st.session_state.save_flow = False
                st.info("Changes discarded. Showing original data.")

        if st.session_state.save_flow:
            errors, changes, no_change = diff_and_validate(df, edits)
            if no_change:
                st.info("No new changes to save")
            elif errors:
                st.error("❌ Validation failed. Please fix the following issues:")
                for e in errors:
                    st.write("-", e)
            else:
                st.warning("⚠️ You are about to save changes to the database. Please confirm.")
                st.dataframe(changes.drop(columns=["id"]), hide_index=True)

                col3, col4 = st.columns(2)
                with col3:
                    if st.button("✅ Confirm Save"):
                        try:
                            success = server.save_changes(
                                st.session_state.user_id,
                                changes
                                )
                            
                            if success:
                                st.success("Changes saved successfully!")
                                st.session_state.save_flow = False
                                st.session_state.cache_slot = f"refresh_{st.session_state.user_id}"
                        except Exception as e:
                            st.error(f"Save failed: {e}")
                            st.session_state.save_flow = False
                with col4:
                    if st.button("❌ Cancel"):
                        st.info("Save cancelled. You can continue editing.")
                        st.session_state.save_flow = False

        

    # ---------------- Tab 2: Dashboard ----------------
    with tab2:
        #st.title("Expense Dashboard")
        
        with st.expander("Filters", expanded=False):
                f_d2= st.date_input(
                "Choose date range",
                value=(start_date, end_date),
                min_value=start_date,
                max_value=end_date,
                key="f_d_tab2"
                )
                f_c2= st.multiselect("Filter by category", categories,key="f_c2")
                def clear_filters_tab2():
                    st.session_state.f_d_tab2 = (start_date, end_date)
                    st.session_state.f_c_tab2 = []
                    st.session_state.filterstab2 = False   # reset the flag
                col_c,col_a = st.columns(2)
                with col_c:
                    clear_btn = st.button("Clear filters", on_click=clear_filters_tab2, key="clear_btn_tab2")
                with col_a:
                    apply_btn = st.button("Apply filters", on_click=apply_btn2, key="apply_btn_tab2")
        
        # data fetching for selected filters 
        if st.session_state.get("filterstab2",False):
            dashboard_data = server.get_dashboard(
                st.session_state.user_id,
                f_d2[0] if f_d2[0] else None,
                f_d2[1] if f_d2[1] else None,
                f_c2 if f_c2 else None,
                slot=st.session_state.get("cache_slot", "single")
            )
        else:
            dashboard_data = server.get_dashboard(st.session_state.user_id, None, None, None,
                                    slot=st.session_state.get("cache_slot", "single"))
        col1, col2, col3 = st.columns(3)
        col1.metric("Grand Total Expenses", f"Rs. {total_amount:,.0f}")

        if st.session_state.filterstab2 and f_d2[0] and f_d2[1]:
            filtered_total = dashboard_data.get("metric2_amount", 0)
            
            pct_of_total = (filtered_total / total_amount * 100) if total_amount else 0
            col2.metric("Filtered Total", f"Rs. {filtered_total:,.0f}")
            col3.metric("% of Total", f"{pct_of_total:.1f}%")

        new_hash = hash(str(dashboard_data["comparison_data"]))
        if st.session_state.get("last_data_hash") != new_hash:
            st.session_state.ignore_warnings = False
            st.session_state.last_data_hash = new_hash
        breaches = []
        comp_df = pd.DataFrame(
                dashboard_data["comparison_data"],
                columns=["category", "last_month", "this_month"]
            )
        for _, row in comp_df.iterrows():
            cat = row["category"]
            amount = row["this_month"]
            threshold = st.session_state.thresholds.get(cat, 5000)
            if amount > threshold:
                breaches.append(cat)
                if not st.session_state.get("ignore_warnings", False):
                    st.warning(f"⚠️ Your {cat} spending has exceeded your limit of RS.{threshold} by RS.{amount-threshold}")
        if breaches and st.session_state.get("ignore_warnings", False):
            st.session_state.ignore_warnings = False
        if breaches:
            if st.button("Ignore Warnings"):
                st.session_state.ignore_warnings = True
                st.rerun()

        # Pie chart
        st.subheader("Category Distribution")
        if dashboard_data["pie_data"]:
            cat_df = pd.DataFrame(dashboard_data["pie_data"], columns=["category", "amount"])
            cat_df["percent"] = cat_df["amount"] / cat_df["amount"].sum() * 100
    
            
            pie_chart = alt.Chart(cat_df).mark_arc(innerRadius=50).encode(
            theta="amount:Q",
            color="category:N",
            tooltip=["category", "amount", alt.Tooltip("percent:Q", format=".1f")]
        )
            st.altair_chart(pie_chart , use_container_width=True)
        else:
            st.info("You dont have any expenses for selected period")
        #line chart 
        
        if dashboard_data["line_data"] is None:
            st.subheader("Monthly Trends by Category")
            st.info("You dont have any expenses for selected period")
            st.write("")
            st.subheader("Monthly Total Expenses")
            st.info("You dont have any expenses for selected period")
        else:
            line_df = pd.DataFrame(
                    dashboard_data["line_data"],
                    columns=["month", "category", "amount"]
                        )
            line_df["month"] = pd.to_datetime(line_df["month"], format="%Y-%m")
            max_amount = line_df["amount"].max()
            st.write(max_amount)
            line_chart = alt.Chart(line_df).mark_line(point=True).encode(
            x=alt.X(
                "month:T",
                title="Month",
                axis=alt.Axis(format="%Y-%m"),
                scale=alt.Scale(nice="month", padding=20)
            ),
            y=alt.Y(
                "amount:Q",
                title="Amount",
                scale=alt.Scale(domain=[0, max_amount * 1.1])
            ),
            color="category:N",
            tooltip=[
        alt.Tooltip("category:N"),
        alt.Tooltip("amount:Q", format=".2f"),
        alt.Tooltip("month:T", format="%Y-%m")
    ]
        ).interactive()

            st.altair_chart(line_chart, use_container_width=True)
            #bar chart
            st.subheader("Monthly Total Expenses")
            monthly_totals = (
                    line_df.groupby("month")["amount"]
                    .sum()
                    .reset_index()
                        )
            monthly_totals["month_str"] = monthly_totals["month"].dt.strftime("%Y-%m")
            monthly_totals=monthly_totals.sort_values("month")
        
            st.write(monthly_totals)
        
            bar_chart = alt.Chart(monthly_totals).mark_bar(size=40).encode(
            x=alt.X(
                "month_str:N",
                title="Month",
                axis=alt.Axis(labelAngle=0),
                sort=list(monthly_totals["month_str"])
            ),
            y=alt.Y(
                "amount:Q",
                title="Total Amount",
                scale=alt.Scale(domain=[0, monthly_totals["amount"].max() * 1.15])
            ),
            tooltip=[
                alt.Tooltip("month:T", format="%Y-%m"),
                alt.Tooltip("amount:Q", format=".2f")
            ]
        )
            text = bar_chart.mark_text(
        align="center",
        baseline="bottom",
        dy=-5,
        color="white",
        ).encode(
        text=alt.Text("amount:Q", format=".0f")
            )

            st.altair_chart(bar_chart + text, use_container_width=True)
       
        #comp_df["percent"] = comp_df.apply(
        #    lambda row: (row["this_month"] / row["last_month"] * 100) if row["last_month"] else 0,
        #    axis=1
        #)
        #comp_df = comp_df.sort_values(by="percent", ascending=False)
        ## Round all numeric columns
        #for col in comp_df.select_dtypes(include="number").columns:
        #    comp_df[col] = comp_df[col].round(1)
        #def highlight_pct(val):
            
        #    if val > 100:
        #        return "color: red"
        #    elif val >= 90:
        #        return "color: lightred"
        #    elif val > 70:
        #        return "color: lightgreen"
        #    elif val >= 50:
        #        return "color: green" 
        #    else:
        #        return "color: white"
        #st.subheader("Comparison Table (This vs Last Month)")
        #styled = comp_df.style.apply(lambda col: [highlight_pct(v) for v in col], subset=["percent"])\
        #            .format({"percent":"{:.1f}%",
        #                    **{col: "{:.1f}" for col in comp_df.select_dtypes(include="number").columns if col !="percent"}})
        #st.dataframe(styled, hide_index=True)
    # ---------------- Tab 3: Settings ----------------
    with tab3:
        
        with st.expander("Set category limits", expanded=False):
           
            for cat in categories:
                new_val=st.number_input(
                    f"{cat} limit (RS)",
                    min_value=0,
                    max_value=100000,
                    value=st.session_state.thresholds[cat],
                    step=500,
                    key=f"threshold_{cat}"
                )
                st.session_state.thresholds[cat] = new_val
            col_s, col_r = st.columns(2)
            with col_s:
                if st.button("set limits"):
                   
                    st.rerun()
            with col_r:
                if st.button("Reset to defaults"):
                    st.session_state.thresholds = {cat: 5000 for cat in categories}
                    
                    st.rerun()
        if st.button("Refresh app"):
            st.cache_data.clear()
        # Logout and Delete Account
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Logout",on_click=logout):
                st.session_state.cache_slot = f"logout_{st.session_state.user_id}"
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.success("You have been logged out.")
        with col2:
            if st.button("Delete Account"):
                try:
                    results = server.delete_user(st.session_state.user_id)
                    st.session_state.cache_slot = f"deleted_{st.session_state.user_id}"
                    for key in list(st.session_state.keys()):
                        del st.session_state[key]
                    st.success(f"Account deleted and data cleared for {st.session_state.user_id}.")
                except Exception as e:
                    st.error(f"Failed to delete account: {e}")

            





def main():
    if not st.session_state.login:
        pre_login()
        
        # Load video file from project folder
        video_file = open("assets/expense_manager_Project.mp4", "rb")
        video_bytes = video_file.read()
        with st.container():
            st.subheader("App's preview")
            # Embed with HTML for looping
            st.markdown(
                f"""
                <video autoplay loop muted playsinline width="700">
                <source src="data:video/mp4;base64,{base64.b64encode(video_bytes).decode()}" type="video/mp4">
                </video>
                """,
                unsafe_allow_html=True
            )

    if st.session_state.login:
        post_login()
        
        

main()       