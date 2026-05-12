import requests
import streamlit as st
from conf import BASE_URL
import pandas as pd 
from typing import Optional,Union

def valid_user(username,password):
    resp = requests.get(f"{BASE_URL}/user",params = {"username":username,"password":password})
    try:
        resp.raise_for_status()  # raises HTTPError if not 200
        data = resp.json()       # safe only if body is valid JSON
        return data.get("user_exists", False), data.get("user_id", None)
    except (requests.exceptions.HTTPError, ValueError):
        # ValueError covers JSONDecodeError
        return False, None

def new_users(username,password):
    resp = requests.post(f"{BASE_URL}/reg",json= {"username": username,"password":password})
    if resp.status_code ==200:
        data = resp.json()
        return data["message"]
    else:
        return "failed"

def delete_user(user_id):
    try:
        resp = requests.delete(f"{BASE_URL}/user/delete/{user_id}")
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.RequestException as e:
        return {"message": f"Error: {e}"}

@st.cache_data
def expenses_summary(user_id, slot = "single"):
    resp = requests.get(f"{BASE_URL}/{user_id}/expenses-summary")
    if resp.status_code ==200:
        data = resp.json()
        row_count = data.get("row_count","0")
        total_amount = data.get("total_amount", "0")
        start_date = data.get("since_date")
        end_date = data.get("till_date")
        categories = data.get("unique_categories", [])
        return row_count,total_amount,start_date,end_date,categories



@st.cache_data
def get_expenses(user_id,slot = "single"):
    try:
        resp = requests.get(f"{BASE_URL}/{user_id}/expenses")
        resp.raise_for_status()
        data = resp.json()
        rows = data.get("rows",[])
        columns = data.get("columns",[])
        # Defensive: if rows/columns missing, return empty DataFrame
        if not rows :
            return pd.DataFrame(columns= columns)

        return pd.DataFrame(rows, columns=columns)

    except (requests.exceptions.RequestException,ValueError) as e:
        
        return pd.DataFrame(columns = ["no_data_found"])

@st.cache_data
def filter_date(user_id: int,
                start_date: Optional[str] = None,
                end_date: Optional[str] = None,slot = "single") -> pd.DataFrame:
    try:
        params = {}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date

        resp = requests.get(f"{BASE_URL}/{user_id}/expenses/date", params=params)
        resp.raise_for_status()
        data = resp.json()

        rows = data.get("rows", [])
        columns = data.get("columns", [])

        # Defensive: if rows missing, return empty DataFrame
        if not rows:
            return pd.DataFrame(columns=columns)

        return pd.DataFrame(rows, columns=columns)

    except (requests.exceptions.RequestException, ValueError) as e:
        # Return DataFrame with error info in column header
        return pd.DataFrame(columns=[str(e)])

@st.cache_data 
def filter_categories(user_id,category:Optional[Union[str,list]]=None, slot = "single"):
    try:
        params = {}
        if category:
            if isinstance(category,list):
                params= [("category",c) for c in category]
            else:
                params["category"]= category
        resp = requests.get(f"{BASE_URL}/{user_id}/expenses/category",params= params)
        resp.raise_for_status()
        data = resp.json()
        rows = data.get("rows",[])
        columns = data.get("columns",[])
        # Defensive: if rows/columns missing, return empty DataFrame
        if not rows :
            return pd.DataFrame(columns= columns)

        return pd.DataFrame(rows, columns=columns)

    except (requests.exceptions.RequestException,ValueError) as e:
        
        return pd.DataFrame(columns = ["no_data_found"])



def save_changes(user_id, combined_df):
    # Group rows by status
    new_rows = combined_df[combined_df["status"] == "New"].to_dict(orient="records")
    modified_rows = combined_df[combined_df["status"] == "Modified"].to_dict(orient="records")
    deleted_ids = combined_df.loc[combined_df["status"] == "Deleted", "id"].tolist()

    try:
        if new_rows:
            resp = requests.post(f"{BASE_URL}/{user_id}/expenses/insert", json=new_rows)
            if resp.status_code != 200:
                st.error(f"Bulk insert failed: {resp.text}")
                return False

        if modified_rows:
            resp = requests.put(f"{BASE_URL}/{user_id}/expenses/update", json=modified_rows)
            if resp.status_code != 200:
                st.error(f"Bulk update failed: {resp.text}")
                return False

        if deleted_ids:
            resp = requests.delete(f"{BASE_URL}/{user_id}/expenses/delete", json=deleted_ids)
            if resp.status_code != 200:
                st.error(f"Bulk delete failed: {resp.text}")
                return False

    except Exception as e:
        st.error(f"Save failed: {e}")
        return False

    return True

#------------------------tab2: DashBoard -------------------------

@st.cache_data
def get_dashboard(user_id:int, start_date=None, end_date=None, category=None,slot ="single"):
    params = {"user_id": user_id}
    if start_date: params["start_date"] = str(start_date)
    if end_date: params["end_date"] = str(end_date)
    if category:
        for cat in category if isinstance(category, list) else [category]:
            params.setdefault("category", []).append(cat)

    response = requests.get(f"{BASE_URL}/{user_id}/expenses/dashboard", params=params)
    return response.json()
