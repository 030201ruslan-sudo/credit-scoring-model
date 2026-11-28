import logging
import os

import requests
import streamlit as st

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger("credit-scoring-frontend")
logger.setLevel(logging.INFO)

if "logging_initialized" not in st.session_state:
    logger.info("Frontend application initialized")
    st.session_state["logging_initialized"] = True


# Адрес backend и ключ авторизации
API_URL = os.getenv("API_URL", "http://127.0.0.1:8001")
API_KEY = os.getenv("API_KEY", "")

st.set_page_config(
    page_title="Credit Scoring System",
    layout="wide"
)

st.title("Система кредитного скоринга")
st.write("Введите данные клиента для оценки вероятности дефолта.")

with st.form("client_form"):

    st.subheader("Основные данные клиента")

    col1, col2, col3 = st.columns(3)

    with col1:
        limit_bal = st.number_input(
            "Кредитный лимит", min_value=1.0, value=160000.0
        )
        age = st.number_input(
            "Возраст", min_value=18, max_value=100, value=35
        )

    with col2:
        sex = st.selectbox("Пол (1 - мужской, 2 - женский)", [1, 2])
        education = st.selectbox("Образование", [1, 2, 3, 4])

    with col3:
        marriage = st.selectbox("Семейное положение", [1, 2, 3])

    data = {
        "LIMIT_BAL": limit_bal,
        "SEX": sex,
        "EDUCATION": education,
        "MARRIAGE": marriage,
        "AGE": age
    }

    st.subheader("История платежей")

    pay_columns = [
        "PAY_0", "PAY_2", "PAY_3",
        "PAY_4", "PAY_5", "PAY_6"
    ]

    for column in pay_columns:
        data[column] = st.number_input(
            column, min_value=-2, max_value=9, value=0
        )

    st.subheader("Суммы задолженности")

    col1, col2 = st.columns(2)

    with col1:
        for i in range(1, 7):
            column = f"BILL_AMT{i}"
            data[column] = st.number_input(column, value=0.0)

    with col2:
        for i in range(1, 7):
            column = f"PAY_AMT{i}"
            data[column] = st.number_input(
                column, min_value=0.0, value=0.0
            )

    submitted = st.form_submit_button("Рассчитать вероятность дефолта")

# Отправляем запрос в backend
if submitted:
    logger.info("Prediction request started")

    try:
        response = requests.post(
            API_URL + "/predict",
            json=data,
            headers={"X-API-Key": API_KEY},
            timeout=10
        )

        if response.status_code == 200:
            result = response.json()

            probability = result["default_probability"]
            prediction = result["default_prediction"]

            logger.info("Prediction request completed")

            st.subheader("Результат прогнозирования")

            col1, col2 = st.columns(2)

            with col1:
                st.metric("Вероятность дефолта", f"{probability:.2%}")

            with col2:
                st.metric("Предсказанный класс", prediction)

            st.progress(probability)

            if prediction == 1:
                st.warning("Модель прогнозирует дефолт клиента.")
            else:
                st.success("Модель не прогнозирует дефолт клиента.")

        else:
            if response.status_code >= 500:
                logger.error(
                    "Backend request failed: HTTP %s",
                    response.status_code
                )
            else:
                logger.warning(
                    "Prediction request rejected: HTTP %s",
                    response.status_code
                )

            st.error(f"Ошибка API: {response.status_code}")

    except requests.exceptions.RequestException:
        logger.error("Backend request failed")
        st.error("Не удалось подключиться к backend.")

st.caption("Учебный проект. Прогноз не является решением о выдаче кредита.")
