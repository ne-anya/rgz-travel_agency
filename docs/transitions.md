
# Таблица переходов состояний заявки на тур

Вариант 21 — Турагентство.

| Текущее состояние | Действие | Роль | Условие перехода | Новое состояние |
|---|---|---|---|---|
| — | createApplication | client | Корректный формат данных | draft |
| draft | updateApplication | client | Переданы изменяемые данные | draft |
| draft | submitApplication | client | Обязательные поля заполнены | on_review |
| on_review | validateApplication | manager | Данные заявки корректны | on_assessment |
| on_review | validateApplication | manager | Данные заявки некорректны | draft |
| on_assessment | checkAvailability | manager | availability_checked = false | on_assessment |
| on_assessment | calculatePrice | accountant | price_calculated = false, total_price > 0 | on_assessment |
| on_assessment | processAssessment | system | Обе проверки завершены, tour_available = true, total_price <= budget | awaiting_approval |
| on_assessment | processAssessment | system | Обе проверки завершены, tour_available = false или total_price > budget | rejected |
| awaiting_approval | acceptOffer | client | Клиент согласовал предложение | awaiting_payment |
| awaiting_approval | cancelApplication | client | Клиент отказался от предложения | cancelled |
| awaiting_payment | confirmPayment | accountant | paid_amount >= total_price | paid |
| awaiting_payment | cancelApplication | client | Оплата не подтверждена | cancelled |
| awaiting_payment | expirePayment | system | Оплата не подтверждена | expired |
| paid | confirmBooking | manager | Получен номер бронирования | booked |
| booked | issueDocuments | manager | Документы оформлены и переданы клиенту | completed |
