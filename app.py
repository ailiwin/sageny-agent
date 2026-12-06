import os
import sqlite3
import pandas as pd
import streamlit as st

DB_NAME = "/content/sageny_agent.db"

st.set_page_config(
    page_title="Sageny Agent — Панель менеджера",
    page_icon="👨‍💼",
    layout="wide"
)

st.title("👨‍💼 Панель менеджера Sageny Agent")
st.caption("Управление заявками клиентов")

if not os.path.exists(DB_NAME):
    st.error("База данных sageny_agent.db не найдена.")
    st.stop()

def get_data(query, params=()):
    conn = sqlite3.connect(DB_NAME)
    try:
        return pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()

def execute(query, params=()):
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute(query, params)
        conn.commit()
    finally:
        conn.close()

applications = get_data(
    "SELECT * FROM applications ORDER BY id DESC"
)

messages = get_data(
    "SELECT * FROM messages ORDER BY id DESC"
)

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Всего заявок", len(applications))

with col2:
    if "status" in applications.columns:
        new_count = applications["status"].astype(str).str.contains(
            "Новая", case=False
        ).sum()
    else:
        new_count = 0
    st.metric("Новые заявки", int(new_count))

with col3:
    st.metric("Сообщений", len(messages))

st.divider()

st.subheader("📋 Заявки клиентов")

if applications.empty:
    st.info("Пока заявок нет. Напиши боту в Telegram и оставь заявку.")
else:
    st.dataframe(
        applications,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Изменить статус заявки")

    ids = applications["id"].tolist()
    selected_id = st.selectbox("Номер заявки", ids)

    statuses = [
        "Новая заявка",
        "Требуется проверка менеджером",
        "В работе",
        "Завершена"
    ]

    selected_status = st.selectbox("Новый статус", statuses)

    if st.button("💾 Сохранить статус"):
        execute(
            "UPDATE applications SET status = ? WHERE id = ?",
            (selected_status, selected_id)
        )
        st.success("Статус обновлён!")
        st.rerun()

st.divider()

st.subheader("💬 История сообщений")

if messages.empty:
    st.info("История сообщений пока пустая.")
else:
    st.dataframe(
        messages,
        use_container_width=True,
        hide_index=True
    )

st.divider()

st.subheader("📄 Коммерческое предложение")

if not applications.empty:
    proposal_id = st.selectbox(
        "Для какой заявки подготовить предложение?",
        applications["id"].tolist(),
        key="proposal_id"
    )

    if st.button("✨ Сгенерировать предложение"):
        row = applications[
            applications["id"] == proposal_id
        ].iloc[0]

        prompt = f"""
        Подготовь профессиональное коммерческое предложение
        для клиента на основе заявки.

        Имя: {row.get('name', 'Не указано')}
        Задача: {row.get('task', 'Не указано')}
        Бюджет: {row.get('budget', 'Не указан')}
        Срок: {row.get('deadline', 'Не указан')}

        Укажи решение, этапы работы, сроки и ориентировочную стоимость.
        Не придумывай неподтверждённые факты.
        """

        try:
            from google import genai
            from google.colab import userdata

            api_key = os.environ.get("GEMINI_API_KEY")

            if not api_key:
                api_key = userdata.get("GEMINI_API_KEY")

            client = genai.Client(api_key=api_key)

            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt
            )

            st.markdown(response.text)

            st.download_button(
                "📥 Скачать предложение",
                response.text,
                file_name=f"KP_Sageny_{proposal_id}.txt"
            )

        except Exception as e:
            st.error(f"Ошибка генерации: {e}")

st.divider()

if st.button("🔄 Обновить данные"):
    st.rerun()
