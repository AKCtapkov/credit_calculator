# импорт необходимых библиотек
import streamlit as st
import pandas as pd
from datetime import date, timedelta

# функция добавления месяцев к дате
def add_months(source_date: date, months: int) -> date:
    month = source_date.month - 1 + months
    year = source_date.year + month // 12
    month = month % 12 + 1
    import calendar
    max_day = calendar.monthrange(year, month)[1]
    day = min(source_date.day, max_day)
    return date(year, month, day)

# формула расчёта платежей
def annuity_payment(principal: float, annual_rate: float, months: int) -> float:
    monthly_rate = annual_rate / 12 / 100
    if monthly_rate == 0:
        return principal / months
    k = (monthly_rate * (1 + monthly_rate) ** months) / ((1 + monthly_rate) ** months - 1)
    return principal * k

# создание графика платежей
def generate_schedule(principal: float, annual_rate: float, months: int,
                      payment_type: str, start_date: date = None):
    schedule = []
    balance = principal
    monthly_rate = annual_rate / 12 / 100
# аннуитетный платеж
    if payment_type == "Аннуитетный":
        payment = annuity_payment(principal, annual_rate, months)
        for i in range(1, months + 1):
            interest = balance * monthly_rate
            principal_part = payment - interest
            if i == months:
                principal_part = balance
                payment = balance + interest
            else:
                balance -= principal_part
            end_balance = balance if i < months else 0.0
            record = {
                "Месяц": i,
                "Платёж": round(payment, 2),
                "Проценты": round(interest, 2),
                "Основной долг": round(principal_part, 2),
                "Остаток": round(end_balance, 2),
            }
            if start_date:
                record["Дата платежа"] = add_months(start_date, i)
            schedule.append(record)
# дифференцированный платеж
    else:   
        principal_part = principal / months
        for i in range(1, months + 1):
            interest = balance * monthly_rate
            payment = principal_part + interest
            balance -= principal_part
            record = {
                "Месяц": i,
                "Платёж": round(payment, 2),
                "Проценты": round(interest, 2),
                "Основной долг": round(principal_part, 2),
                "Остаток": round(balance, 2),
            }
            if start_date:
                record["Дата платежа"] = add_months(start_date, i)
            schedule.append(record)

    return schedule

# отображение интерфейса приложения
st.set_page_config(page_title="Кредитный калькулятор", layout="wide")
st.title("Кредитный калькулятор")
st.markdown("Рассчитайте ежемесячные платежи и получите подробный график погашения.")

# блок ввода данных
with st.form("credit_form"):
    col1, col2 = st.columns(2)
    with col1:
        amount = st.number_input("Сумма кредита (₽)", min_value=1.0, value=1_000_000.0, step=1000.0)
        rate = st.number_input("Годовая ставка (%)", min_value=0.0, max_value=100.0, value=10.0, step=0.1)
    with col2:
        term_years = st.number_input("Срок кредита (лет)", min_value=1, value=5, step=1)
        term_months = term_years * 12

    payment_type = st.radio("Тип платежа", ["Аннуитетный", "Дифференцированный"])

# дополнительно: дата первого платежа
    include_dates = st.checkbox("Указать дату первого платежа")
    first_payment_date = None
    if include_dates:
        first_payment_date = st.date_input("Дата первого платежа", value=date.today())

    submitted = st.form_submit_button("Рассчитать")

# валидация и расчёт
if not submitted:
    st.stop()

# дополнительно: проверки на неправильный ввод данных
errors = []
if amount <= 0:
    errors.append("Сумма кредита должна быть положительной.")
if rate < 0 or rate > 100:
    errors.append("Процентная ставка должна быть от 0 до 100%.")
if term_years < 1:
    errors.append("Срок должен быть хотя бы 1 год.")
if first_payment_date and not isinstance(first_payment_date, date):
    errors.append("Некорректная дата первого платежа.")

if errors:
    for e in errors:
        st.error(e)
    st.stop()

# расчёт графика
schedule = generate_schedule(
    principal=amount,
    annual_rate=rate,
    months=term_months,
    payment_type=payment_type,
    start_date=first_payment_date if include_dates else None
)

# вывод результатов
st.subheader("Результаты расчёта")
if payment_type == "Аннуитетный":
    monthly = schedule[0]["Платёж"]
    total = monthly * term_months
    st.metric("Ежемесячный платёж", f"{monthly:,.2f} ₽")
    st.metric("Общая сумма выплат", f"{total:,.2f} ₽")
else:
    first_p = schedule[0]["Платёж"]
    last_p = schedule[-1]["Платёж"]
    total = sum(p["Платёж"] for p in schedule)
    st.metric("Платёж в первый месяц", f"{first_p:,.2f} ₽")
    st.metric("Платёж в последний месяц", f"{last_p:,.2f} ₽")
    st.metric("Общая сумма выплат", f"{total:,.2f} ₽")

# график платежей (таблица)
st.subheader("График платежей")
df = pd.DataFrame(schedule)
# форматирование дат
if "Дата платежа" in df.columns:
    df["Дата платежа"] = df["Дата платежа"].apply(lambda d: d.strftime("%d.%m.%Y"))
st.dataframe(df, use_container_width=True)

# дополнительно: раскрывающийся блок с деталями для общей информации
with st.expander("Детали расчёта"):
    st.write(f"Сумма кредита: {amount:,.2f} ₽")
    st.write(f"Процентная ставка: {rate}% годовых")
    st.write(f"Срок: {term_years} лет ({term_months} месяцев)")
    st.write(f"Тип платежа: {payment_type}")
    overpayment = total - amount
    st.write(f"Переплата: {overpayment:,.2f} ₽")