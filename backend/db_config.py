import mysql.connector

def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="sanju21@",
        database="ai_tool_recommender"
    )