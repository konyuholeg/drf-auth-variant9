# Bookstore API — автентифікація і захист

> Цей файл — **шаблон вашого звіту**. Заповніть розділи нижче і закомітьте разом із кодом.
> Умова завдання — у Moodle.

## Варіант

- Номер варіанта: **9**
- Схема: Token
- Право: P1
- Throttle: 14 запитів/год для аноніма · 280 запитів/добу для користувача
- Інтеграція: I4 (так у `bookstore/tests/variants.py`; у таблиці умови для рядка 9 вказано I1)

## Запуск

```bash
python3 -m venv venv              # Windows: py -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed             # автори, 30 книг, користувачі й групи
python manage.py runserver
python manage.py test
```

Тестові користувачі (`python manage.py seed`), пароль `pass12345`:

| Користувач | Пошта | Акаунт | Група / роль |
|---|---|---|---|
| alice | alice@kpi.edu.ua | 30 днів | Editors, власниця третини книг |
| bob | bob@lnu.edu.ua | 30 днів | Editors |
| carol | carol@gmail.com | 30 днів | — |
| newbie | newbie@kpi.edu.ua | щойно | Editors |
| moder | moder@gmail.com | 30 днів | Moderators |
| staff | staff@gmail.com | 30 днів | `is_staff` |
| admin | admin@example.com | — | суперкористувач, пароль `admin` |

## Результат тестів

```
Ran 59 tests in 12.058s

OK (skipped=37)
```

## Журнал `curl -i`

Наведено статус і важливі заголовки. `$A` — токен alice (`@kpi.edu.ua`), `$C` — токен carol (`@gmail.com`).
Windows PowerShell: замість `curl` пишіть `curl.exe`.

```bash
B=http://127.0.0.1:8000/api/v1
```

### 1. Вхід і вихід

```
$ curl -i -X POST $B/auth/token/ -d "username=alice&password=pass12345"
HTTP/1.1 200 OK
{"token":"b52d1f682abc74ede65e09f095f2ccdcc76cd360"}

$ curl -i -X POST $B/auth/token/logout/ -H "Authorization: Token $A"
HTTP/1.1 204 No Content

$ curl -i $B/books/ -H "Authorization: Token $A"      # той самий ключ після виходу
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Token
{"detail":"Недійсний токен."}
```

### 2. Право доступу: дозволено і заборонено

```
$ curl -i -X POST $B/books/ -d "title=X&price=1&author=1"
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Token

$ curl -i -X POST $B/books/ -H "Authorization: Token $C" -d "title=X&price=1&author=1"
HTTP/1.1 403 Forbidden
{"detail":"Змінювати каталог можуть лише користувачі з поштою в домені .edu.ua."}

$ curl -i -X POST $B/books/ -H "Authorization: Token $A" -d "title=Нова&price=100&author=1"
HTTP/1.1 201 Created
{"id":31,"title":"Нова","author":1,"price":"100.00","cover":null,"owner":2}

$ curl -i -X POST $B/books/ -H "Authorization: Bearer $A" -d "title=X&price=1&author=1"
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Token
```

### 3. Throttling: останній дозволений запит і `429`

Перед кожним блоком `runserver` перезапущено, щоб обнулити лічильники.

```
$ curl -i $B/authors/        # анонім, 14-й запит
HTTP/1.1 200 OK

$ curl -i $B/authors/        # анонім, 15-й запит
HTTP/1.1 429 Too Many Requests
Retry-After: 3600

$ curl -i $B/books/ -H "Authorization: Token $A"      # alice, 280-й запит
HTTP/1.1 200 OK

$ curl -i $B/books/ -H "Authorization: Token $A"      # alice, 281-й запит
HTTP/1.1 429 Too Many Requests
Retry-After: 86398
```

Вхід має окремий ліміт 5 спроб за хвилину:

```
$ curl -i -X POST $B/auth/token/ -d "username=alice&password=bad"     # 6-та спроба
HTTP/1.1 429 Too Many Requests
Retry-After: 59
```

### 4. Інтеграційна вимога (I4)

```
$ curl -i $B/books/
HTTP/1.1 200 OK
count = 31, у results 5 книг

$ curl -i $B/books/ -H "Authorization: Token $A"
HTTP/1.1 200 OK
count = 31, у results 20 книг
```

## Журнал помилок

| Що побачили (текст помилки або код) | Причина | Що змінили |
|---|---|---|
| `BOOKSTORE_VARIANT = 0. Впишіть номер свого варіанта`, 59 падінь | Не вказано варіант | `BOOKSTORE_VARIANT = 9` |
| `AssertionError: 10 != 5` і `10 != 20` у тестах I4 | Діяв стандартний `PageNumberPagination` з `PAGE_SIZE = 10` | Клас `RoleBasedPageNumberPagination` з `get_page_size()` |
| `UnorderedObjectListWarning` для `Author` | Пагінація по queryset без визначеного порядку | `Author.objects.order_by("id")` |

## Дослідницькі питання

**1. Де зберігаються токени і що буде, якщо видалити рядок?**
У базі даних, у таблиці `authtoken_token`: ключ із 40 символів є первинним ключем, а з користувачем токен пов'язаний `OneToOneField` (`rest_framework/authtoken/models.py`, рядки 8–14). Ключ лежить відкритим текстом. Я видалив(ла) рядок через `Token.objects.filter(user=u).delete()`: той самий ключ, який щойно давав 200, одразу дав 401 `Недійсний токен`. Так відбувається, бо `authenticate_credentials()` щоразу шукає ключ у базі (`rest_framework/authentication.py`, клас `TokenAuthentication`). Наступний вхід створює новий ключ. Через зв'язок один-до-одного вихід відключає користувача на всіх пристроях.

**2. Які `throttle_classes` в `ObtainAuthToken`?**
Порожні: `throttle_classes = ()` (`rest_framework/authtoken/views.py`, рядок 9). Це перекриває глобальні `DEFAULT_THROTTLE_CLASSES`, тож стандартний `/auth/token/` дозволяє перебирати паролі без обмежень. Виправлення: `LoginView(ObtainAuthToken)` зі своїм `LoginRateThrottle` (5/хв на IP). `AnonRateThrottle` тут не підходить, бо він не рахує запити з чинним токеном.

**3. Чому для токена не потрібен CSRF-захист?**
CSRF працює тому, що браузер сам додає cookie до запиту, навіть якщо його ініціював чужий сайт. Заголовок `Authorization: Token ...` браузер сам не додає: його має явно поставити код, який знає токен, а чужий сайт його не знає. Тому DRF звільняє свої в'ю від CSRF-middleware (`rest_framework/views.py`, `as_view()` повертає `csrf_exempt(view)`), а перевірку CSRF вмикає лише `SessionAuthentication.enforce_csrf()` (`authentication.py`). Від XSS це не захищає: якщо скрипт прочитає токен, він зможе ним користуватися.

**4. У якому порядку DRF перевіряє автентифікацію, права і ліміти?**
`APIView.initial()` (`rest_framework/views.py`, рядки 419–421): `perform_authentication` → `check_permissions` → `check_throttles`. Відмова в праві кидає виняток (`permission_denied()`: без успішної автентифікації це `NotAuthenticated`, тобто 401), тому до `check_throttles` виконання не доходить і ліміт не витрачається. У моєму варіанті: 20 анонімних `POST /books/` дали 401, і після них усе ще пройшли всі 14 анонімних `GET /authors/`, а 429 отримав лише 15-й.

## Якщо користувались ШІ

Користувався(лась) Claude: попросив(ла) виконати завдання за стартовим проєктом. Claude написав код, зібрав журнал `curl` і чернетку відповідей.
Що не збіглося: в умові для варіанта 9 вказано I1, а в `variants.py` — I4; зроблено I4.
