from fastapi import FastAPI,Body,Query
from backend import db_connector
from backend.py_models import Expense
from typing import List,Optional,Union
import datetime
from datetime import date

##-- initiating the fastapi app--##
app = FastAPI()


                    ## user validation  ##

@app.get("/user")
def get_user(username:str,password:str):
    try:
        user_exists, user_id = db_connector.validate_user(username,password)
        return {"user_exists":user_exists,"user_id":user_id}
    except Exception as e:
        return {"user_exists":False,"user_id":None,"error": str(e)}

@app.post("/reg")
def post_users(username:str = Body(...),password:str=Body(...)):
    msg =db_connector.new_user(username,password)
    return msg

@app.delete("/user/delete/{user_id}")
def delete_user(user_id :int):
    msg = db_connector.delete_account(user_id)
    return msg



##-------------------------- CRUD operations ----------------------------- ##

## total expenses summary retrieval
@app.get("/{user_id}/expenses-summary")
def expense_summary(user_id):
    summary = db_connector.total_summary(user_id)
    return summary


## retrieval of expenses
@app.get("/{user_id}/expenses")
def get_expenses(user_id: int):
    rows,columns = db_connector.fetch_all_expenses(user_id)
    return{"rows" :rows,"columns" :columns}

@app.get("/{user_id}/expenses/date")
def get_date(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    parsed_start, parsed_end = None, None

    if start_date:
        parsed_start = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
    if end_date:
        parsed_end = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()

    # If only start_date is provided, treat it as single date
    if parsed_start and not parsed_end:
        parsed_end = parsed_start

    rows, columns = db_connector.fetch_expenses(
        user_id=user_id,
        start_date=parsed_start,
        end_date=parsed_end
    )
    return {"rows": rows, "columns": columns}

@app.get("/{user_id}/expenses/category")
def get_categories(user_id,category:Optional[list[str]]=Query(None)):
    if category:
        category = [c.lower() for c in category]
    rows, columns = db_connector.fetch_expenses_by_category(user_id,category)
    return {"rows":rows,"columns":columns}


@app.post("/{user_id}/expenses/insert")
def bulk_insert(user_id: int, expenses: List[dict] = Body(...)):
    return db_connector.insert_expenses(user_id, expenses)

@app.put("/{user_id}/expenses/update")
def bulk_update(user_id: int, expenses: List[dict] = Body(...)):
    return db_connector.update_expenses(user_id, expenses)

@app.delete("/{user_id}/expenses/delete")
def bulk_delete(user_id: int, ids: List[int] = Body(...)):
    return db_connector.delete_expenses(user_id, ids)


# ------------------------- tab2 : dashboard ------------------------


@app.get("/{user_id}/expenses/dashboard")
def dashboard(
    user_id: int,
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    category: Optional[List[str]] = Query(None)
):
    """
    Dashboard endpoint:
    - user_id: required
    - start_date, end_date: optional date filters
    - category: optional single or multiple category filters
    """
    data =db_connector.get_dashboard_summary(user_id, start_date, end_date, category)
    return data




