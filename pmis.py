import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime


DB_PATH = "pmis.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # 个人基本信息表
    c.execute('''
        CREATE TABLE IF NOT EXISTS person (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            gender TEXT,
            age INTEGER,
            major TEXT,
            created_at TEXT
        )
    ''')

    # 荣誉表
    c.execute('''
        CREATE TABLE IF NOT EXISTS honor (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER,
            title TEXT,
            level TEXT,
            date TEXT,
            FOREIGN KEY (person_id) REFERENCES person(id)
        )
    ''')

    # 日程表
    c.execute('''
        CREATE TABLE IF NOT EXISTS schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER,
            event TEXT,
            start_date TEXT,
            end_date TEXT,
            status TEXT,
            FOREIGN KEY (person_id) REFERENCES person(id)
        )
    ''')

    conn.commit()
    conn.close()

init_db()


def run_query(query, params=(), fetch=False):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(query, params)
    data = c.fetchall() if fetch else None
    conn.commit()
    conn.close()
    return data



st.set_page_config(page_title="个人信息管理系统", page_icon="🌱", layout="wide")

st.title("🌱 个人信息管理系统")
st.caption("基于 SQLite 与 Streamlit 的简易数据库信息系统")
menu = st.sidebar.radio("功能选择", ["个人信息", "荣誉信息", "日程信息", "人员综合信息"])


if menu == "个人信息":
    st.subheader("👤 个人基本信息管理")

    with st.form("add_person_form", clear_on_submit=True):
        name = st.text_input("姓名 *")
        gender = st.radio("性别", ["男", "女", "其他"], horizontal=True)
        age = st.number_input("年龄", min_value=0, max_value=120, step=1)
        major = st.text_input("专业")
        submitted = st.form_submit_button("添加")

        if submitted and name:
            created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            run_query(
                "INSERT INTO person (name, gender, age, major, created_at) VALUES (?, ?, ?, ?, ?)",
                (name, gender, age, major, created_at)
            )
            st.success(f"已添加：{name}")

    st.divider()
    st.subheader("当前记录")

    df = pd.read_sql_query("SELECT * FROM person", sqlite3.connect(DB_PATH))
    st.dataframe(df, use_container_width=True)

    if not df.empty:
        delete_id = st.number_input("输入要删除的 ID：", min_value=1, step=1)
        if st.button("删除记录"):
            run_query("DELETE FROM person WHERE id = ?", (delete_id,))
            st.warning(f"已删除 ID={delete_id} 的记录")

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("下载 CSV", data=csv, file_name="person_info.csv", mime="text/csv")


elif menu == "荣誉信息":
    st.subheader("🏅 荣誉记录管理")

    persons = run_query("SELECT id, name FROM person", fetch=True)
    person_dict = {f"{p[1]} (ID:{p[0]})": p[0] for p in persons} if persons else {}

    with st.form("add_honor_form", clear_on_submit=True):
        if not person_dict:
            st.warning("请先在『个人信息』中添加至少一名人员。")
        else:
            selected_person = st.selectbox("所属人员", list(person_dict.keys()))
            title = st.text_input("荣誉名称")
            level = st.selectbox("级别", ["校级", "市级", "省级", "国家级", "其他"])
            date = st.date_input("获奖日期")
            submitted = st.form_submit_button("添加")

            if submitted and title:
                run_query(
                    "INSERT INTO honor (person_id, title, level, date) VALUES (?, ?, ?, ?)",
                    (person_dict[selected_person], title, level, date.strftime("%Y-%m-%d"))
                )
                st.success(f"荣誉已添加：{title}")

    st.divider()
    st.subheader("荣誉总览")

    df = pd.read_sql_query("""
        SELECT h.id, p.name AS 姓名, h.title AS 荣誉名称, h.level AS 级别, h.date AS 获奖日期
        FROM honor h
        LEFT JOIN person p ON h.person_id = p.id
    """, sqlite3.connect(DB_PATH))

    st.dataframe(df, use_container_width=True)


elif menu == "日程信息":
    st.subheader("🗓️ 日程安排管理")

    persons = run_query("SELECT id, name FROM person", fetch=True)
    person_dict = {f"{p[1]} (ID:{p[0]})": p[0] for p in persons} if persons else {}

    with st.form("add_schedule_form", clear_on_submit=True):
        if not person_dict:
            st.warning("请先在『个人信息』中添加至少一名人员。")
        else:
            selected_person = st.selectbox("选择人员", list(person_dict.keys()))
            event = st.text_input("事件内容")
            start_date = st.date_input("开始日期")
            end_date = st.date_input("结束日期")
            status = st.selectbox("状态", ["未开始", "进行中", "已完成"])
            submitted = st.form_submit_button("添加")

            if submitted and event:
                run_query(
                    "INSERT INTO schedule (person_id, event, start_date, end_date, status) VALUES (?, ?, ?, ?, ?)",
                    (person_dict[selected_person], event, start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"), status)
                )
                st.success(f"日程已添加：{event}")

elif menu == "人员综合信息":
    st.subheader("📊 综合信息：个人 + 荣誉 + 日程")

    # 联表查询
    df = pd.read_sql_query("""
            SELECT p.id AS person_id, p.name AS 姓名, p.gender AS 性别, p.age AS 年龄, p.major AS 专业,
                   h.title AS 荣誉名称, h.level AS 荣誉等级, h.date AS 获奖日期,
                   s.event AS 日程事件, s.start_date AS 开始日期, s.end_date AS 结束日期, s.status AS 日程状态
            FROM person p
            LEFT JOIN honor h ON p.id = h.person_id
            LEFT JOIN schedule s ON p.id = s.person_id
            ORDER BY p.id
        """, sqlite3.connect(DB_PATH))

    if df.empty:
        st.info("暂无记录，请先在个人信息、荣誉或日程中添加数据")
    else:
        # 按人员筛选
        persons = df['姓名'].dropna().unique()
        selected_person = st.selectbox("选择人员", ["全部"] + list(persons))
        if selected_person != "全部":
            df = df[df['姓名'] == selected_person]

        st.dataframe(df, use_container_width=True)

        # CSV 导出
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button("下载综合信息 CSV", data=csv, file_name="personal_full_info.csv", mime="text/csv")

    st.divider()
    st.subheader("日程总览")

    df = pd.read_sql_query("""
        SELECT s.id, p.name AS 姓名, s.event AS 事件, s.start_date AS 开始, s.end_date AS 结束, s.status AS 状态
        FROM schedule s
        LEFT JOIN person p ON s.person_id = p.id
    """, sqlite3.connect(DB_PATH))

    st.dataframe(df, use_container_width=True)

