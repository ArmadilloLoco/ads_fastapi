# Домашнее задание к лекции «Создание REST API на FastApi» часть 1 и 2
- Создание: POST /advertisement
- Обновление: PATCH /advertisement/{advertisement_id}
- Удаление: DELETE /advertisement/{advertisement_id}
- Получение по id: GET  /advertisement/{advertisement_id}
- Поиск по полям: GET /advertisement?{query_string}

Права неавторизованного пользователя (клиент может токен не передавать):

- Создание пользователя POST /user
- Получение пользователя по id GET /user/{user_id}
- Получение объявления по id GET /advertisement/{advertisement_id}
- Поиск объявления по полям GET /advertisement?{query_string}

Права авторизованного пользователя с группой user:

- все права неавторизованного пользователя
- обновление своих данных PATCH /user/{user_id}
- удаление себя DELETE /user/{user_id}
- создание объявления POST /advertisement
- обновление своего объявления PATCH /advertisement/{advertisement_id}
- удаление своего объявления DELETE /advertisement/{advertisement_id}

Права авторизованного пользователя с группой admin:

- любые действия с любыми сущностям
