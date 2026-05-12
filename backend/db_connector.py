
from datetime import datetime
from mysql.connector import pooling
import mysql.connector
from contextlib import contextmanager
#from py_models import Expense
from typing import Optional, Union
from decimal import Decimal

##--initiating the connection to the database--##
dbconfig = {
    "host": "localhost",
    "user": "root",
    "password": "root",
    "database": "expense_manager"
}

pool = pooling.MySQLConnectionPool(pool_name="mypool", pool_size=5, **dbconfig)

@contextmanager
def db_connect(commit=False):
    try:
        conn = pool.get_connection()
    except mysql.connector.Error as err:
        print(f"Connection acquisition failed:{err} ")

    try:
        yield conn
        if commit:
            conn.commit()
    except Exception:
        if commit:
            conn.rollback()
        raise
    finally:
        conn.close()

def validate_user(username:str,password:str):
    with db_connect() as conn:
        cursor = conn.cursor()
        cursor.execute(f"SELECT id, username FROM users WHERE username = %s AND password = %s",(username, password))
        results = cursor.fetchone()
        if results:
            return True,results[0]
        else: 
            return False,None

def new_user(username:str,password:str):
    old,_ = validate_user(username,password)
    if old: 
        return {"message": "exists"}
    with db_connect(c=True) as conn:
        with conn.cursor() as cursor:
            cursor.execute(f"insert into users(username,password) values (%s,%s)",(username,password))
    return {"message":"success"}

def delete_account(user_id:int):
    with db_connect(c = True) as conn:
        with conn.cursor() as cursor:
            try:
                cursor.execute(f"delete from users where id = %s",(user_id,))
                return {"message":"success"}
            except:
                return {"message":"failed"}

##                CRUD Operations

def  total_summary(user_id):
    with db_connect() as conn:
        with conn.cursor() as cursor:
            cursor.execute(""" SELECT COUNT(*) 
                            FROM expenses
                            WHERE user_id = %s
                            """, (user_id,))
            row_count = cursor.fetchone()[0]

            cursor.execute("""select sum(amount) as total_amount,
                            min(expense_date) as start_date,
                            max(expense_date) as end_date                            
                            from expenses where user_id = %s""",(user_id,))
            result = cursor.fetchone()

            cursor.execute("""select distinct category from expenses where user_id = %s""",(user_id,))
            categories = [row[0] for row in cursor.fetchall()]
            return {
                "row_count": Decimal(row_count or 0),
                "total_amount": Decimal(result[0] or 0),   # precise money
                "since_date": str(result[1] ),
                "till_date": str(result[2] ),
                "unique_categories": categories
            }
    



def fetch_all_expenses(user_id):
    with db_connect() as conn: 
        with conn.cursor() as cursor:
            cursor.execute(f"SELECT id,expense_date,amount,category,notes  FROM expenses where user_id=%s order by expense_date asc",(user_id,))    
            records = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]
    return records,columns
    
def fetch_expenses(user_id: int, start_date: Optional[str] = None, end_date: Optional[str] = None):
    with db_connect() as conn:
        with conn.cursor() as cursor:
            query = "SELECT id, expense_date, amount, category, notes FROM expenses WHERE user_id=%s"
            params = [user_id]

            if start_date and end_date:
                query += " AND expense_date BETWEEN %s AND %s"
                params.extend([start_date, end_date])
            elif start_date:
                query += " AND expense_date=%s"
                params.append(start_date)
            else:
                query += " AND expense_date=(SELECT MAX(expense_date) FROM expenses WHERE user_id=%s)"
                params.append(user_id)

            cursor.execute(query, params)
            records = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]

    return records, columns




def fetch_expenses_by_category(user_id,category:Optional[Union[str,list[str]]]= None):
    with db_connect() as conn:
        with conn.cursor() as cursor:
            if category is None:
                cursor.execute("SELECT id,expense_date,amount,category,notes FROM expenses WHERE user_id=%s ", (user_id,))
            elif isinstance(category,list):
                category=[c.lower() for c in category ]
                placeholders = ",".join(["%s"]*len(category))
                query = f"select id,expense_date,amount,category,notes from expenses where user_id =%s and lower(category) in ({placeholders})"
                params = [user_id]+category
                cursor.execute(query,params)
            else:
                category= category.lower()
                cursor.execute("SELECT id,expense_date,amount,category,notes FROM expenses WHERE user_id=%s and lower(category) = %s", (user_id,category))
            
            record = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]
            if len(record) == 0:
                print(f"No expenses found for category: {category}")
            else:
                return record,columns


def insert_expenses(user_id:int,data: list[dict]):
    with db_connect(commit=True) as conn:
        cursor = conn.cursor(dictionary=True)
        sql = """INSERT INTO expenses (expense_date, amount, category, notes,user_id) VALUES (%s, %s, %s, %s,%s)"""
        values= [(
            d["expense_date"],
            d["amount"],
            d["category"],
            d["notes"],
            user_id
        ) 
        for d in data]
        cursor.executemany(sql,values)
        return {"inserted row_count":cursor.rowcount}

def update_expenses(user_id: int, data: list[dict]):
    with db_connect(commit=True) as conn:
        cursor = conn.cursor(dictionary=True)
        sql = """UPDATE expenses
                SET expense_date=%s, amount=%s, category=%s, notes=%s
                WHERE id=%s and user_id = %s"""
        values = [(
            d["expense_date"],
            d["amount"],
            d["category"],
            d["notes"],
            d["id"],
            user_id
        ) for d in data]
        cursor.executemany(sql,values )
        return {"updated_rows_count":cursor.rowcount}

def delete_expenses(user_id:int,ids: list[int]):
    with db_connect(commit=True) as conn:
        cursor = conn.cursor(dictionary=True)
        sql = "DELETE FROM expenses WHERE id=%s and user_id = %s"
        values = [(i,user_id) for i in ids]
        cursor.executemany(sql, values)
        return {"deleted_rows": cursor.rowcount}

#----------------tab2: dashboard queries
def get_dashboard_summary(user_id, start_date=None, end_date=None, category=None):
    with db_connect() as conn:
        with conn.cursor() as cursor:

            # --- Metric 2  date-range only ---
            filtered_amount = 0
            if start_date and end_date:
                metric_query ="""SELECT coalesce(SUM(amount),0) as filtered_amount
                                FROM expenses
                                WHERE user_id = %s
                                AND expense_date BETWEEN %s AND %s"""
                params = [user_id, start_date, end_date]
                if category:
                    if isinstance(category, (list, tuple)):
                        plc =','.join(['%s']*len(category))
                        metric_query += f" AND category IN ({plc})"
                        params.extend(tuple(category))
                    else:
                        metric_query += " AND category = %s"
                        params.append(category)
                cursor.execute(metric_query,params)
                row= cursor.fetchone()
                filtered_amount = row[0] if row else 0

            # --- Month comparison based on max_date ---
            cursor.execute("""SELECT MAX(expense_date) FROM expenses WHERE user_id = %s""", (user_id,))
            max_date = cursor.fetchone()[0]

            current_total, previous_total, percent_change = None, None, None
            if max_date:
                start_current = max_date.replace(day=1)
                if start_current.month == 1:
                    start_last = start_current.replace(year=start_current.year - 1, month=12)
                else:
                    start_last = start_current.replace(month=start_current.month - 1)

                # First day of next month (safe rollover)
                if start_current.month == 12:
                    next_month_start = start_current.replace(year=start_current.year + 1, month=1, day=1)
                else:
                    next_month_start = start_current.replace(month=start_current.month + 1, day=1)

                # Current month total
                cursor.execute("""SELECT SUM(amount)
                                FROM expenses
                                WHERE user_id = %s
                                AND expense_date >= %s
                                AND expense_date < %s""",
                                (user_id, start_current, next_month_start))
                current_total = cursor.fetchone()[0] or 0

                # Previous month total
                cursor.execute("""SELECT SUM(amount)
                                FROM expenses
                                WHERE user_id = %s
                                AND expense_date >= %s
                                AND expense_date < %s""",
                                (user_id, start_last, start_current))
                previous_total = cursor.fetchone()[0] or 0

                # Percent change (previous as base)
                if previous_total:
                    percent_change = ((current_total - previous_total) / previous_total) * 100

            # --- Normalize category filter (single or list) ---
            category_filter = None
            if category:
                if isinstance(category, list):
                    category_filter = tuple(category)
                else:
                    category_filter = (category,)

                # --- Pie chart query (date + category filters) ---
            pie_query = """
                SELECT category, SUM(amount) AS total_amount
                FROM expenses
                WHERE user_id = %s
            """
            params = [user_id]

            if start_date and end_date:
                pie_query += " AND expense_date BETWEEN %s AND %s"
                params.extend([start_date, end_date])

            if category_filter:
                placeholders = ','.join(['%s'] * len(category_filter))
                pie_query += f" AND category IN ({placeholders})"
                params.extend(category_filter)

            pie_query += " GROUP BY category"
            cursor.execute(pie_query, tuple(params))
            pie_data = cursor.fetchall()


# --- Line chart query (date + category filters) ---
            line_query = """
                SELECT DATE_FORMAT(expense_date, '%Y-%m') AS month,
                    category,
                    SUM(amount) AS total_amount
                FROM expenses
                WHERE user_id = %s
            """
            params = [user_id]

            if start_date and end_date:
                line_query += " AND expense_date BETWEEN %s AND %s"
                params.extend([start_date, end_date])

            if category_filter:
                placeholders = ','.join(['%s'] * len(category_filter))
                line_query += f" AND category IN ({placeholders})"
                params.extend(category_filter)

            line_query += " GROUP BY month, category ORDER BY month"
            cursor.execute(line_query, tuple(params))
            line_data = cursor.fetchall()


# --- Comparison table (respect category only) ---
            comparison_query = """SELECT category, 
                    COALESCE(SUM(CASE WHEN expense_date >= %s AND expense_date < %s THEN amount END),0) AS last_month,
                    COALESCE(SUM(CASE WHEN expense_date >= %s AND expense_date < %s THEN amount END),0) AS this_month
                    FROM expenses
                    WHERE user_id = %s"""
            params = [start_last,start_current,start_current,next_month_start,user_id]

            if category_filter:
                placeholders = ','.join(['%s'] * len(category_filter))
                comparison_query += f" AND category IN ({placeholders})"
                params.extend(category_filter)

            comparison_query += " GROUP BY category"
            cursor.execute(comparison_query, tuple(params))
            comparison_data = cursor.fetchall()

            


            return {
                "metric2_amount": Decimal(filtered_amount or 0) ,
                
                "current_month_total": Decimal(current_total or 0) ,
                "previous_month_total": Decimal(previous_total or 0),
                "percent_change": abs(round(percent_change, 2)) if percent_change is not None else 0,
                "pie_data": pie_data or None,
                "line_data":line_data or None,
                "comparison_data": comparison_data or None,
                
            }
        


if __name__ == "__main__":
    #d = delete_expenses(user_id=5,ids=[0,1])
    d = get_dashboard_summary(1,"2024-7-1","2024-07-30")
    
    print(d["comparison_data"])
    
