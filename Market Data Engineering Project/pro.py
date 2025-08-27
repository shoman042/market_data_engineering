import os
import pandas as pd
import random
import json
import glob
from datetime import date, timedelta
from sqlalchemy import create_engine,text
from faker import Faker

# مسارات المجلدات
base_dir = r"D:\my project"
transactions_dir = os.path.join(base_dir, "transactions")

if not os.path.exists(base_dir):
    os.makedirs(base_dir)
if not os.path.exists(transactions_dir):
    os.makedirs(transactions_dir)



# اتصال sql
engine = create_engine("mssql+pyodbc://@localhost/pro?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes")

fake = Faker()




# الجدول بتاع العملاء
customers_path = os.path.join(base_dir, "customers.csv")
if not os.path.isfile(customers_path):
    data = []
    for i in range(1, 2001):
        fname = fake.first_name()
        lname = fake.last_name()
        addr = fake.address().replace("\n", ", ")
        data.append([i, fname, lname, addr])
    customers_df = pd.DataFrame(data, columns=["id", "first_name", "last_name", "address"])
    customers_df.to_csv(customers_path, index=False)
else:
    customers_df = pd.read_csv(customers_path)

customers_df.to_sql("customers", con=engine, if_exists="replace", index=False)




# الجدول بتاع المنتجات
products_path = os.path.join(base_dir, "products.json")
if not os.path.exists(products_path):
    products = []
    for i in range(1, 1001):
        products.append({
            "id": i,
            "name": fake.word().capitalize(),
            "price": round(random.uniform(10, 500), 2)
        })
    with open(products_path, "w") as f:
        json.dump(products, f)

products_df = pd.read_json(products_path)
products_df.to_sql("products", con=engine, if_exists="append", index=False)



#هنعمل 4 ايام كل يوم نعمل فيه 3 اجزاء فنكون عملنا ال 12 ملف


# transactions
base_dates = [date.today() - timedelta(days=d) for d in [3, 2, 1, 0]]     #كدا ال 4 ايام 
trx_id = 1
for day_idx, d in enumerate(base_dates, 1):
    for part in range(1, 4):
        rows = []
        for i in range(1000):
            rows.append([
                trx_id + i,                         #transaction_id
                random.randint(1, 2000),            #customer_id
                random.randint(1, 1000),            #product_id
                random.randint(1, 7),               #quantity
                d,                                  #branch
                random.choice(['cairo', 'alex', 'tanta'])
            ])
        df = pd.DataFrame(rows, columns=["transaction_id", "customer_id", "product_id", "quantity", "transaction_date", "branch"]) #ناخد بالترتيب بالي فوق 
        filename = f"transactions_day{day_idx}_part{part}.csv"
        df.to_csv(os.path.join(transactions_dir, filename), index=False)
        trx_id += 1000
#------------------------------------------------------------------------------------------------------------------------------------------------------
#  نقرا ال transactions  
all_files = glob.glob(os.path.join(transactions_dir, "transactions_day*_part*.csv"))
transactions_df = pd.concat([pd.read_csv(f) for f in all_files], ignore_index=True)





# order's table
orders_tmp = transactions_df.merge(products_df, left_on="product_id", right_on="id", how="inner")
orders_tmp = orders_tmp.merge(customers_df[["id", "first_name", "last_name"]],
                              left_on="customer_id", right_on="id", how="inner", suffixes=("", "_cust"))

orders_tmp["amount"] = orders_tmp["quantity"] * orders_tmp["price"]
orders_tmp["customer_full_name"] = orders_tmp["first_name"] + " " + orders_tmp["last_name"]

orders_df = orders_tmp[["transaction_id", "name", "amount", "customer_full_name", "transaction_date", "branch"]] \
    .rename(columns={"name": "product_name"})

orders_df.to_sql("orders", con=engine, if_exists="replace", index=False)



# تعديل الملف الأخير  وإضافة 500 ريكورد
last_file = sorted(all_files)[-1]  # آخر ملف 
df_last = pd.read_csv(last_file)
last_id = df_last["transaction_id"].max()

new_rows = []
for i in range(1, 501):
    new_rows.append([
        last_id + i,                     #نفس ترتيبه الي فوق والي موجوده فال line 128
        random.randint(1, 2000),
        random.randint(1, 1000),
        random.randint(1, 7),
        date.today(),
        random.choice(['cairo', 'alex', 'tanta'])
    ])

df_new = pd.DataFrame(new_rows, columns=["transaction_id", "customer_id", "product_id", "quantity", "transaction_date", "branch"])
df_last_updated = pd.concat([df_last, df_new], ignore_index=True)
df_last_updated.to_csv(last_file, index=False)

# دمج الـ 500 سجل الجديد مع المنتجات والعملاء
orders_tmp_new = df_new.merge(products_df, left_on="product_id", right_on="id", how="inner")
orders_tmp_new = orders_tmp_new.merge(customers_df[["id", "first_name", "last_name"]],
                                      left_on="customer_id", right_on="id", how="inner", suffixes=("", "_cust"))

orders_tmp_new["amount"] = orders_tmp_new["quantity"] * orders_tmp_new["price"]
orders_tmp_new["customer_full_name"] = orders_tmp_new["first_name"] + " " + orders_tmp_new["last_name"]

orders_df_new = orders_tmp_new[["transaction_id", "name", "amount", "customer_full_name", "transaction_date", "branch"]] \
    .rename(columns={"name": "product_name"})




# إدخال السجلات الجديدة كلها بعد التعديل في جدول orders
orders_df_new.to_sql("orders", con=engine, if_exists="append", index=False)
#---------------------------------------------------------------------------------------------

#update 

#  تحديث سعر المنتج في 
products_df.loc[products_df["id"] == 10, "price"] = 99

#  دمج transactions
orders_tmp_new = transactions_df.merge(products_df, left_on="product_id", right_on="id", how="inner")

#  دمج مع العملاءة ---
orders_tmp_new = orders_tmp_new.merge(customers_df[["id", "first_name", "last_name"]],
                                      left_on="customer_id", right_on="id", how="inner", suffixes=("", "_cust"))

#  احسب السعر الجديد
orders_tmp_new["amount"] = orders_tmp_new["quantity"] * orders_tmp_new["price"]
orders_tmp_new["customer_full_name"] = orders_tmp_new["first_name"] + " " + orders_tmp_new["last_name"]

# خظبط sql
orders_df_new = orders_tmp_new[["transaction_id", "name", "amount", "customer_full_name", "transaction_date", "branch"]] \
    .rename(columns={"name": "product_name"})

# ربط مع sql
with engine.begin() as conn:
    orders_df_new.to_sql("#orders_temp1", con=conn)

    
    conn.execute(text("""
        UPDATE orders
        SET orders.amount = t.amount,
            orders.product_name = t.product_name
        FROM #orders_temp1 t
        WHERE t.transaction_id = orders.transaction_id
    """))
#--------------------------------------------------------------------------------

# توليد 1000 ريكورد (500 update + 500 insert)
existing_ids = transactions_df["transaction_id"].sample(500, random_state=42).tolist()
last_id = transactions_df["transaction_id"].max()

new_records = []

# ال 500 الي متكررين 
for trx_id in existing_ids:
    new_records.append([
        trx_id,                          #id  متكرر
        random.randint(1, 2000),
        random.randint(1, 1000),
        random.randint(1, 7),
        date.today(),
        random.choice(['cairo', 'alex', 'tanta'])
    ])

# إل500 الجداد
for i in range(1, 501):
    new_records.append([
        last_id + i,                                 # نبدا من اخر حاجه عشان منكررش id
        random.randint(1, 2000),
        random.randint(1, 1000),
        random.randint(1, 7),
        date.today(),
        random.choice(['cairo', 'alex', 'tanta'])
    ])



# نعمل save  للملف 
upsert_file = os.path.join(transactions_dir, "transactions_upsert.csv")
df_upsert = pd.DataFrame(new_records, columns=["transaction_id", "customer_id", "product_id", "quantity", "transaction_date", "branch"])
df_upsert.to_csv(upsert_file, index=False)
print( {upsert_file})

#حصل مشكله بسبب انه مش لاقي الtable فهعمل الجدول احتياطي
with engine.begin() as conn:
    conn.execute(text("""
        IF OBJECT_ID('dbo.transactions', 'U') IS NULL
        BEGIN
            CREATE TABLE dbo.transactions (
                transaction_id INT PRIMARY KEY,
                customer_id INT,
                product_id INT,
                quantity INT,
                transaction_date DATE,
                branch NVARCHAR(50)
            );
        END
    """))


# upsert(update+insert)

with engine.begin() as conn:
    df_upsert.to_sql("transactions_stage", con=conn, if_exists="replace", index=False)

    conn.execute(text("""
        MERGE INTO transactions AS target
        USING transactions_stage AS source
        ON target.transaction_id = source.transaction_id

        WHEN MATCHED THEN
            UPDATE SET
                target.customer_id      = source.customer_id,
                target.product_id       = source.product_id,
                target.quantity         = source.quantity,
                target.transaction_date = source.transaction_date,
                target.branch           = source.branch

        WHEN NOT MATCHED BY TARGET THEN
            INSERT (transaction_id, customer_id, product_id, quantity, transaction_date, branch)
            VALUES (source.transaction_id, source.customer_id, source.product_id, source.quantity, source.transaction_date, source.branch);
    """))






print("فل")
