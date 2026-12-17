import mysql.connector
from getpass import getpass

connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password=getpass("Enter MySQL password: "),
    database="smart_inventory"
)

if connection.is_connected():
    print("Database connected successfully!")

    cursor = connection.cursor()
    cursor.execute("SELECT COUNT(*) FROM products")

    print("Total products:", cursor.fetchone()[0])

    cursor.close()
    connection.close()