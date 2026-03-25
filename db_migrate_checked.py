import sqlite3
conn = sqlite3.connect('todo.db')
c = conn.cursor()
try:
    c.execute("ALTER TABLE activity ADD COLUMN checked TEXT DEFAULT '[]';")
    print('Column added.')
except Exception as e:
    print('Error:', e)
conn.commit()
conn.close()
