import os
import sqlite3
from IPython import embed
import pandas as pd
from datetime import datetime
from time import time
import settings
from intro import intro
from vseved import Vseved
from tqdm import tqdm
from time import sleep
import info


con = sqlite3.connect("sp.sqlite3")
cur = con.cursor()

dir_info = [d for d in dir(info) if d.startswith("get_")]

res_attr = []
for f_name in dir_info:
    attr = getattr(getattr(info, f_name), "attr")
    res_attr += attr

res_attr = list(set(res_attr))
print(res_attr)


cur.execute("DROP TABLE IF EXISTS letopis;")
cur.execute(f"CREATE TABLE letopis({', '.join(res_attr)});")

# INSERT INTO users (name, age, email)
# VALUES ('Иван', 28, 'ivan@example.com');

count = 0
start = time()


intro()
v = Vseved()
letopis = []

for f in tqdm(v.provedi(settings.DATADIR)):
    ext = f.split(".")[-1]
    func_name = f"get_{ext}".lower()

    info_dict = info.get_default(f)

    try:
        res = getattr(info, func_name)(f)
        info_dict.update(res)

    except AttributeError:
        info.get_unknown(f)

    letopis.append(info_dict)
    count += 1

df = pd.DataFrame(letopis)
print(df)


print(f"Итого обработано: {count} файлов.")
print(f"Время работы: {time()-start} секунд.")
embed()
