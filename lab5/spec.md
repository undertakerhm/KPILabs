# Специфікація: архітектура системи (компонентна діаграма, бібліотека)

Домен, модель даних, вимоги, взаємодія і процес беруться із Завдань 1 - 4 (`lab1` - `lab4`). Назви сутностей і полів нижче збігаються з `lab1/er-model.mmd`, назви прецедентів, вимог і сценаріїв - з `lab2/spec.md`, назви операцій і учасників - із sequence-діаграмами `lab3`, а назви повідомлень - з activity-діаграмою `lab4`.

У `lab2` - `lab4` я розбирав один прецедент, UC6 "Видати книгу додому". Для архітектури цього замало: якщо намалювати тільки модулі, потрібні для видачі, межа системи вийде неповною, а з діаграми зникнуть читач, бронювання і штрафи. Тому компонентна модель охоплює всю систему, а UC6 залишається прикладом, за яким я перевіряю, що модулі справді зв'язані так, як у попередніх роботах.

## 1. Межа системи

Система - веб-застосунок "Облік бібліотеки" (NFR-10). Усе, що бібліотека розробляє і розгортає сама, лежить усередині межі: два інтерфейси, API, сім сервісів, шар доступу до даних і дві бази. Усе інше лежить поза межею.

| Елемент | Де | Чому |
|---|---|---|
| Актори Читач і Бібліотекар із `lab2` | поза межею | Це люди, а не модулі. Вони працюють із системою через браузер. |
| Абстрактний актор "Користувач каталогу" з `lab2` | не показано | Він існує лише на рівні вимог, у компонентах йому нічого не відповідає. |
| `LibrarianWebApp`, `ReaderWebApp`, `WebApi`, сервіси, Data Access, `LibraryDB`, `AuthDB` | усередині межі | Це частини системи, які бібліотека пише й розгортає сама. |
| `IdentityProvider`, `EmailSmsGateway`, `PaymentGateway` | поза межею | Це чужі системи з власними інтерфейсами, їх бібліотека не розробляє. |
| Резервне копіювання (NFR-09) | не компонент | Це налаштування середовища: щодня о 03:00 копіюються обидві бази. На діаграмі його немає. |

Якщо порівняти з `lab2`, там платіжний шлюз і email-сервіс не були акторами. Я не змінював це рішення: в архітектурі вони є зовнішніми системами, які викликає сама система, а не людьми чи ініціаторами сценаріїв.

## 2. Модулі

Модулі зведено в п'ять шарів: презентація, API, сервіси, доступ до даних і сховища. Окремо стоять зовнішні системи.

| Компонент | Шар | Що робить | Звідки взято |
|---|---|---|---|
| `LibrarianWebApp` | UI | Інтерфейс бібліотекаря для стаціонарного комп'ютера (від 1280 px): пошук книги, оформлення видачі на екрані `LoanScreen`, прийом повернення, реєстрація читача, прийом сплати штрафу. | NFR-01, актор Бібліотекар; `LoanScreen` з `lab3` і `lab4` |
| `ReaderWebApp` | UI | Інтерфейс читача для смартфона, планшета або комп'ютера (від 360 px): пошук книги, бронювання, скасування, перегляд своїх видач і штрафів. | NFR-01, актор Читач, UC2 - UC4 |
| `WebApi` | API | Єдина точка входу за HTTPS. Питає в `AuthService`, чи є сеанс і права, передає запит потрібному сервісу, чекає відповіді не довше 10 с і перетворює відмови на повідомлення українською. | NFR-05, NFR-06, NFR-07; таймаути з `lab4` |
| `AuthService` | Сервіс | Вхід бібліотекаря за логіном і паролем, вхід читача через `IdentityProvider`, сеанси, блокування після невдалих спроб, перевірка прав доступу. | NFR-05, NFR-06 |
| `CatalogService` | Сервіс | Пошук книги за `title`, `isbn`, прізвищем автора або назвою жанру. | UC1, FR-01; `CatalogService` з `lab3` |
| `LoanService` | Сервіс | Перевірка можливості видачі (FR-02 - FR-09), оформлення видачі, виконання бронювання, прийом повернення. Керує транзакцією. | UC6, UC7, FR-02 - FR-13; `LoanService` з `lab3` і `lab4` |
| `ReservationService` | Сервіс | Створення і скасування бронювання. | UC2, UC3 |
| `FineService` | Сервіс | Нарахування штрафу при поверненні із запізненням, прийом сплати, оплата карткою через шлюз. | UC7, UC8; `Fine` з `lab1` |
| `ReaderService` | Сервіс | Реєстрація читача, список видач і штрафів читача. | UC4, UC5 |
| `NotificationService` | Сервіс | Повідомлення читачу про створене бронювання і про нарахований штраф. | `Reader.email`, `Reader.phone` з `lab1` |
| `BookRepository` | Data Access | Читання `BOOK`, `AUTHOR`, `GENRE`, `PUBLISHER`, пошук книг. | `lab1`, FR-01 |
| `BookCopyRepository` | Data Access | Читання `BOOK_COPY` і `BRANCH`, пошук вільних примірників. | `lab1`, `BookCopy` з `lab3` |
| `LoanRepository` | Data Access | Запис і читання `LOAN`, перевірка, що в примірника немає відкритої видачі. | `lab1`, `Loan` з `lab3`, NFR-04 |
| `ReservationRepository` | Data Access | Запис і читання `RESERVATION`. | `lab1`, `Reservation` з `lab3` |
| `FineRepository` | Data Access | Запис і читання `FINE`. | `lab1`, `Fine` з `lab3` |
| `ReaderRepository` | Data Access | Запис і читання `READER`, пошук читача за `email`. | `lab1`, `Reader` з `lab3` |
| `LibrarianRepository` | Data Access | Читання `LIBRARIAN` і філії, у якій він працює. | `lab1`, зв'язок `BRANCH` - `LIBRARIAN` |
| `AccountRepository` | Data Access | Облікові записи бібліотекарів: хеш пароля, лічильник невдалих спроб, блокування. | NFR-05, NFR-06 |
| `TransactionManager` | Data Access | Початок, підтвердження і відкат транзакції. | `beginTransaction()` і `commit()` з `lab3`, `rollback()` з `lab4` |
| `LibraryDB` | Сховище | Реляційна база з 11 сутностей `lab1`. | NFR-10 |
| `AuthDB` | Сховище | Окрема реляційна база облікових записів бібліотекарів. | NFR-05, NFR-06, див. розбіжність 1 в розділі 8 |
| `IdentityProvider` | Зовнішня | Університетський вхід за стандартами OAuth 2.0 і OpenID Connect. | NFR-06 |
| `EmailSmsGateway` | Зовнішня | Шлюз для листів і SMS. | `Reader.email`, `Reader.phone` |
| `PaymentGateway` | Зовнішня | Платіжний шлюз для оплати штрафу карткою. | UC8, `Fine.payment_date` |

Усього 24 компоненти: 2 в UI, 1 в API, 7 сервісів, 9 у Data Access, 2 бази і 3 зовнішні системи.

### Облікові записи

У `lab1` у `LIBRARIAN` немає ні логіна, ні пароля, а NFR-05 і NFR-06 вимагають хеш із сіллю, лічильник невдалих спроб і блокування на 15 хвилин після п'яти спроб поспіль. Зберігати ці поля в `LibraryDB` я не став, бо модель із `lab1` вже здана і відповідає критеріям K1 - K9. Тому в `AuthDB` лежить окрема таблиця облікових записів: `login`, `password_hash`, `salt`, `failed_attempts`, `locked_until` і `librarian_id` для зв'язку з `LIBRARIAN`. Паролів читачів у системі немає, читач входить через `IdentityProvider`.

## 3. Інтерфейси

Кожен інтерфейс має одного постачальника (provided) і хоча б одного споживача (required). Операції, які вже є в `lab3` або `lab4`, взято під тими самими іменами. Операції, яких у попередніх роботах немає, я позначив словом "нова".

| Інтерфейс | Provided | Required | Операції | Звідки |
|---|---|---|---|---|
| `IWebApi` | `WebApi` | `LibrarianWebApp`, `ReaderWebApp` | HTTPS-запити REST у форматі JSON: вхід, пошук, перевірка і оформлення видачі, повернення, бронювання, штрафи, реєстрація читача | NFR-06, NFR-10 |
| `IAuthentication` | `AuthService` | `WebApi` | loginLibrarian(login, password), loginReader(idToken), validateSession(token), logout(token) - усі нові | NFR-05, NFR-06 |
| `IAuthorization` | `AuthService` | `WebApi` | checkAccess(session, resource) - нова | NFR-05, NFR-06 |
| `ICatalogSearch` | `CatalogService` | `WebApi` | findBooks(query) | `lab3`, FR-01, UC1 |
| `ILoanEligibility` | `LoanService` | `WebApi` | checkLoanEligibility(bookId, readerId, branchId) | `lab3`, FR-02 - FR-09 |
| `ILoanOperations` | `LoanService` | `WebApi` | issueLoan(bookId, copyId, readerId, librarianId); returnLoan(copyId, librarianId) - нова | `lab3`, FR-10 - FR-13, UC7 |
| `IReservationManagement` | `ReservationService` | `WebApi` | createReservation(readerId, bookId), cancelReservation(reservationId) - обидві нові | UC2, UC3 |
| `IFineManagement` | `FineService` | `WebApi`, `LoanService` | assessFine(loanId), acceptPayment(fineId, method) - обидві нові | UC7, UC8 |
| `IReaderManagement` | `ReaderService` | `WebApi` | registerReader(firstName, lastName, email, phone), getReaderLoansAndFines(readerId) - обидві нові | UC4, UC5 |
| `INotification` | `NotificationService` | `ReservationService`, `FineService` | notifyReader(readerId, template) - нова | `Reader.email`, `Reader.phone` |
| `IBookData` | `BookRepository` | `CatalogService`, `ReservationService` | searchBooks(query), getBookById(bookId) - обидві нові | FR-01 |
| `IBookCopyData` | `BookCopyRepository` | `LoanService` | findFreeByBookAndBranch(bookId, branchId), countFreeByBook(bookId) | `lab3`, FR-05, FR-06, FR-09 |
| `ILoanData` | `LoanRepository` | `LoanService`, `FineService`, `ReaderService` | findOverdueByReader(readerId, today), countOpenByReader(readerId), create(readerId, copyId, librarianId, loanDate, dueDate); hasOpenLoan(copyId), closeLoan(loanId, returnDate), findByReader(readerId) - нові | `lab3`, `lab4`, FR-03, FR-04, FR-10, NFR-04 |
| `IReservationData` | `ReservationRepository` | `LoanService`, `ReservationService` | findActiveByReaderAndBook(readerId, bookId, today), countActiveByBookExcludingReader(bookId, readerId, today), markFulfilled(reservationId); create(readerId, bookId, expiryDate), cancel(reservationId) - нові | `lab3`, FR-06, FR-12 |
| `IFineData` | `FineRepository` | `LoanService`, `FineService`, `ReaderService` | findUnpaidByReader(readerId); create(loanId, amount, assessmentDate), markPaid(fineId, paymentDate), findByReader(readerId) - нові | `lab3`, FR-02, UC8 |
| `IReaderData` | `ReaderRepository` | `AuthService`, `LoanService`, `ReservationService`, `ReaderService`, `NotificationService` | getById(readerId); findByEmail(email), createReader(data) - нові | `lab3`, FR-02 - FR-04 |
| `ILibrarianData` | `LibrarianRepository` | `AuthService` | getBranchOfLibrarian(librarianId) - нова | `lab1`, `branchId` із `lab3` |
| `IAccountData` | `AccountRepository` | `AuthService` | findByLogin(login), recordFailedAttempt(accountId), lockAccount(accountId, until), resetAttempts(accountId) - усі нові | NFR-05, NFR-06 |
| `ITransaction` | `TransactionManager` | `LoanService` | beginTransaction(), commit(), rollback() | `lab3`, `lab4`, FR-13, NFR-04 |
| `ISqlLibrary` | `LibraryDB` | `BookRepository`, `BookCopyRepository`, `LoanRepository`, `ReservationRepository`, `FineRepository`, `ReaderRepository`, `LibrarianRepository`, `TransactionManager` | SQL-запити і транзакції до реляційної бази | NFR-10 |
| `ISqlAuth` | `AuthDB` | `AccountRepository` | SQL-запити до облікових записів | NFR-05, NFR-06 |
| `IIdentityProvider` | `IdentityProvider` | `AuthService` | authorize, token, userinfo (OAuth 2.0, OpenID Connect) | NFR-06 |
| `IMessageGateway` | `EmailSmsGateway` | `NotificationService` | sendEmail(address, subject, text), sendSms(phone, text) | `Reader.email`, `Reader.phone` |
| `IPaymentApi` | `PaymentGateway` | `FineService` | createPayment(amount), getPaymentStatus(paymentId) | UC8 |

Разом 24 інтерфейси, 24 provided-зв'язки і 44 required-зв'язки.

## 4. Правила залежностей

1. `LibrarianWebApp` і `ReaderWebApp` залежать тільки від `IWebApi`. До сервісів і баз вони не звертаються.
2. `WebApi` залежить тільки від восьми інтерфейсів сервісів. До Data Access вона не звертається.
3. Сервіси залежать від інтерфейсів Data Access. Між сервісами є лише три залежності: `LoanService` використовує `IFineManagement` (прострочена видача при поверненні породжує штраф), а `ReservationService` і `FineService` використовують `INotification`. Цикл неможливий: `FineService` читає видачі через `ILoanData`, а не через `ILoanOperations`.
4. Data Access залежить тільки від SQL-інтерфейсу своєї бази. Кожна сутність `lab1` належить рівно одному репозиторію.
5. До зовнішніх систем звертаються лише `AuthService`, `NotificationService` і `FineService`. Решта сервісів їх не бачить.
6. Бази не мають required-інтерфейсів.
7. Жодна залежність не йде вгору по шарах.

Ці правила перевіряє скрипт `check_architecture.py`.

## 5. Зовнішні інтеграції

| Система | Інтерфейс | Хто викликає | Навіщо | Якщо недоступна |
|---|---|---|---|---|
| `IdentityProvider` | `IIdentityProvider` | `AuthService` | Вхід читача університетським обліковим записом. З відповіді береться `email`, за ним `ReaderRepository` знаходить `READER`. Якщо такого читача немає, вхід відхиляється: читачів реєструє бібліотекар (UC5). | Читач не може увійти. Бібліотекар входить локально (NFR-05) і працює без обмежень. |
| `EmailSmsGateway` | `IMessageGateway` | `NotificationService` | Лист або SMS читачу про створене бронювання (`expiry_date`) і про нарахований штраф (`amount`). Адреса і телефон читаються на сервері й не потрапляють в інтерфейс читача (NFR-06). | Помилку записано в журнал. Бронювання або повернення не скасовується, бо сповіщення не є частиною видачі. |
| `PaymentGateway` | `IPaymentApi` | `FineService` | Оплата штрафу карткою при стійці: бібліотекар на екрані вибирає картку, `FineService` створює платіж і після підтвердження ставить `Fine.payment_date`. | Бібліотекар приймає оплату іншим способом, і `FineService` записує `payment_date` без шлюзу. Саме так працює UC8 у `lab2`. |

Онлайн-оплата штрафу самим читачем у `lab2` винесена за межі обсягу, тому читач через `PaymentGateway` не платить.

## 6. Діаграма

![Компонентна діаграма](component-diagram.png)

Вихідний код лежить у файлі `component-diagram.puml` (PlantUML). PNG отримано з нього без ручних правок. Кулька на лінії від компонента - provided-інтерфейс, півколо біля кульки - required.

## 7. Трасування

### 7.1. Дані (`lab1`)

| Репозиторій | Сутності з `lab1` | Інтерфейс | База |
|---|---|---|---|
| `BookRepository` | `BOOK`, `AUTHOR`, `GENRE`, `PUBLISHER` | `IBookData` | `LibraryDB` |
| `BookCopyRepository` | `BOOK_COPY`, `BRANCH` | `IBookCopyData` | `LibraryDB` |
| `LoanRepository` | `LOAN` | `ILoanData` | `LibraryDB` |
| `ReservationRepository` | `RESERVATION` | `IReservationData` | `LibraryDB` |
| `FineRepository` | `FINE` | `IFineData` | `LibraryDB` |
| `ReaderRepository` | `READER` | `IReaderData` | `LibraryDB` |
| `LibrarianRepository` | `LIBRARIAN` | `ILibrarianData` | `LibraryDB` |

Усі 11 сутностей мають власника, і жодна не належить двом репозиторіям. `BRANCH` лише читається: керування філіями не входить в обсяг. Вільний примірник і активне бронювання, як у `lab1` і `lab3`, не зберігаються, а обчислюються запитами `findFreeByBookAndBranch()` і `findActiveByReaderAndBook()`. `AuthDB` у моделі `lab1` не описана, див. розбіжність 1.

### 7.2. Вимоги (`lab2`)

| Вимога | Де в архітектурі |
|---|---|
| FR-01 | `CatalogService`, `ICatalogSearch.findBooks()`, `BookRepository` шукає за `title`, `isbn`, автором і жанром |
| FR-02 | `LoanService` викликає `IFineData.findUnpaidByReader()` |
| FR-03 | `LoanService` викликає `ILoanData.findOverdueByReader()` |
| FR-04 | `LoanService` викликає `ILoanData.countOpenByReader()` |
| FR-05 | `LoanService` викликає `IBookCopyData.findFreeByBookAndBranch()` |
| FR-06 | `IBookCopyData.countFreeByBook()`, `IReservationData.findActiveByReaderAndBook()` і `countActiveByBookExcludingReader()` |
| FR-07 | Логіка всередині `LoanService`: накопичення причин (`collectReasons()`, `addReason()`). Окремого інтерфейсу не потребує. |
| FR-08 | `LoanService` повертає `canReserve` в `ILoanEligibility`, `LibrarianWebApp` пропонує бронювання, саме створення - `IReservationManagement.createReservation()` |
| FR-09 | `inventory_number` і `condition` вільних примірників повертаються з `IBookCopyData` у відповіді `ILoanEligibility` |
| FR-10 | `ILoanOperations.issueLoan()`, `ILoanData.create()`, транзакція через `ITransaction` |
| FR-11 | Відповідь `loanCreated` з `due_date` проходить від `LoanService` через `WebApi` до `LibrarianWebApp` |
| FR-12 | `IReservationData.markFulfilled()` у тій самій транзакції, що й `create()` |
| FR-13 | До успішної перевірки `LoanService` нічого не записує, при конфлікті викликає `ITransaction.rollback()` |

| Нефункціональна вимога | Яке рішення її забезпечує |
|---|---|
| NFR-01 | Два окремих UI: `LibrarianWebApp` (від 1280 px) і `ReaderWebApp` (від 360 px) |
| NFR-02 | Один розгортуваний застосунок і одна `LibraryDB`. Навантаження (5 філій, 20 бібліотекарів, до 1000 видач на добу) не вимагає розподілу, див. ADR у `DEFENSE.md`. |
| NFR-03 | Три незалежні читання при перевірці видачі виконуються паралельно (`par` з `lab3`), `WebApi` чекає сервіси не довше 10 с |
| NFR-04 | `TransactionManager` і `LoanRepository.hasOpenLoan()`, а на рівні `LibraryDB` - обмеження "не більше однієї відкритої видачі на примірник" |
| NFR-05 | `AuthService`: пароль від 10 символів, блокування на 15 хвилин після 5 невдалих спроб, завершення сеансу після 15 хвилин без дій, `IAuthorization` для функцій видачі |
| NFR-06 | `IWebApi` лише за HTTPS (TLS 1.2 і вище), `AuthDB` зберігає тільки хеш із сіллю, `IAuthorization` не дає читачу чужих даних, а `email` і `phone` віддає лише бібліотекарю |
| NFR-07 | Інтерфейси українською, `WebApi` повертає причини відмови не довше 200 символів |
| NFR-08 | Збій зовнішніх систем (розділ 5) не зупиняє видачу, бо видача від них не залежить |
| NFR-09 | Щоденна резервна копія `LibraryDB` і `AuthDB` о 03:00, не є компонентом |
| NFR-10 | Веб-застосунок без встановлення програм, реляційні бази, структура `LibraryDB` відповідає ER-моделі з `lab1` |
| NFR-11 | Екран `LoanScreen` в `LibrarianWebApp` проводить бібліотекаря через видачу не більше ніж за 6 дій |

| Прецедент | Компоненти |
|---|---|
| UC1 Знайти книгу в каталозі | `LibrarianWebApp` або `ReaderWebApp`, `WebApi`, `CatalogService`, `BookRepository` |
| UC2 Забронювати книгу | `ReaderWebApp` і `LibrarianWebApp`, `ReservationService`, `ReservationRepository`, `NotificationService` |
| UC3 Скасувати бронювання | `ReaderWebApp`, `ReservationService`, `ReservationRepository` |
| UC4 Переглянути свої видачі та штрафи | `ReaderWebApp`, `ReaderService`, `LoanRepository`, `FineRepository` |
| UC5 Зареєструвати читача | `LibrarianWebApp`, `ReaderService`, `ReaderRepository` |
| UC6 Видати книгу додому | `LibrarianWebApp`, `WebApi`, `CatalogService`, `LoanService`, репозиторії `BookCopy`, `Loan`, `Reservation`, `Fine`, `Reader`, `TransactionManager` |
| UC7 Прийняти повернену книгу | `LibrarianWebApp`, `LoanService`, `FineService`, `LoanRepository`, `FineRepository` |
| UC8 Прийняти сплату штрафу | `LibrarianWebApp`, `FineService`, `FineRepository`, `PaymentGateway` |

### 7.3. Взаємодія (`lab3`)

У `lab3` було дев'ять учасників. У `lab5` кожен має компонент:

| Учасник `lab3` | Компонент `lab5` | Коментар |
|---|---|---|
| Бібліотекар | актор Бібліотекар | Поза межею системи. |
| `LoanScreen` | `LibrarianWebApp` | `LoanScreen` - екран усередині інтерфейсу бібліотекаря. |
| `CatalogService` | `CatalogService` | Та сама назва, пошук ведеться через `BookRepository`. |
| `LoanService` | `LoanService` | Та сама назва, транзакцію веде через `TransactionManager`. |
| `Reader` | `ReaderRepository` | У `lab3` учасник означав операції над даними сутності, тепер це репозиторій. |
| `Fine` | `FineRepository` | Те саме. |
| `Loan` | `LoanRepository` | Те саме. |
| `BookCopy` | `BookCopyRepository` | Те саме, філія береться як `branchId`. |
| `Reservation` | `ReservationRepository` | Те саме. |

Усі п'ятнадцять операцій з `lab3`, які використовує UC6, є в таблиці інтерфейсів розділу 3 під тими самими іменами.

### 7.4. Процес (`lab4`)

Чотири смуги `lab4` відповідають компонентам: Бібліотекар - актор, Екран видачі - `LibrarianWebApp`, Сервіс каталогу - `CatalogService`, Сервіс видачі - `LoanService`. Паралельні читання з fork зберігаються як три незалежні виклики `IFineData`, `ILoanData` і `IBookCopyData`.

| Повідомлення `lab4` | Де в архітектурі |
|---|---|
| `searchBook` | Дія бібліотекаря в `LibrarianWebApp`, між компонентами не передається. |
| `findBooks` | `LibrarianWebApp`, далі `IWebApi`, `WebApi` і `ICatalogSearch.findBooks()`. |
| `books` | Відповідь на `findBooks` у зворотному напрямку. |
| `selectBook` | Дія бібліотекаря в `LibrarianWebApp`. |
| `selectReader` | Дія бібліотекаря в `LibrarianWebApp`. |
| `checkLoanEligibility` | `IWebApi`, далі `ILoanEligibility.checkLoanEligibility()`. |
| `eligibilityResult` | Відповідь на `checkLoanEligibility`. |
| `confirmLoan` | Дія бібліотекаря в `LibrarianWebApp`. |
| `issueLoan` | `IWebApi`, далі `ILoanOperations.issueLoan()`. |
| `loanCreated` | Відповідь на `issueLoan` з `due_date`. |
| `loanRejected` | Відповідь на `issueLoan` при конфлікті: `LoanService` викликав `ITransaction.rollback()`. |
| `offerReservation` | Показ пропозиції в `LibrarianWebApp` за ознакою `canReserve`, саме створення - `IReservationManagement.createReservation()`. |

Таймаут 10 с із `lab4` тепер виконує `WebApi`: вона перша бачить, що сервіс не відповів. Завершення сеансу після 15 хвилин без дій виконує `AuthService` (NFR-05).

## 8. Аудит

### 8.1. Межа системи

| Перевірка | Результат |
|---|---|
| Усі 21 власні компоненти і бази лежать усередині межі | Так |
| Три зовнішні системи і їхні інтерфейси лежать поза межею | Так |
| Актори лежать поза межею | Так |
| Кожен власний інтерфейс лежить усередині межі | Так |
| Кожен власний компонент стоїть у шарі | Так |

### 8.2. Інтерфейси і залежності

Скрипт `check_architecture.py` перевіряє діаграму як граф і повідомляє про помилку, якщо виконується одна з умов: інтерфейс не має постачальника або має двох, інтерфейс нікому не потрібен, компонент не бере участі в жодному інтерфейсі, залежність веде вгору чи пропускає шар, між сервісами з'явилася залежність, якої немає в розділі 4, зовнішню систему викликає не той сервіс, виник цикл. Для поточної діаграми: 24 компоненти (21 усередині межі і 3 зовнішні), 24 інтерфейси, 24 provided-зв'язки, 44 required-зв'язки, 3 залежності між сервісами, 3 виклики зовнішніх систем.

Перевірено і на навмисно зламаних копіях діаграми: прибраний постачальник інтерфейсу, `LibrarianWebApp`, що звертається до `ILoanData`, платіжний шлюз усередині межі, зайва залежність `FineService` від `ILoanOperations` (створює цикл), кулька без споживача. У кожному випадку скрипт знаходить помилку.

### 8.3. Звірка з попередніми моделями

| Модель | Що звірено | Результат |
|---|---|---|
| `lab1` | 11 сутностей з `er-model.mmd` розподілені між сімома репозиторіями | Збігається, власник кожної рівно один |
| `lab2` | FR-01 - FR-13, NFR-01 - NFR-11, UC1 - UC8 мають відповідник у розділі 7.2 | Збігається, але UC2 - UC5, UC7, UC8 не мають FR (розбіжність 3) |
| `lab3` | 15 операцій UC6 знайдено в `.mmd` і в таблиці інтерфейсів | Збігається |
| `lab4` | 12 повідомлень, 4 смуги, fork, таймаути | Збігається, `LoanScreen` тепер працює через `WebApi` (спостереження 1) |

### 8.4. Топ-3 розбіжності

1. **У моделі даних немає облікових даних.** NFR-05 і NFR-06 вимагають хеш пароля із сіллю, лічильник спроб і блокування, а в `LIBRARIAN` з `lab1` є лише ім'я, посада і дата прийому. У `READER` немає поля для зв'язку з зовнішнім входом. Рішення: модель `lab1` не змінювати, а облікові записи винести в окрему `AuthDB` з `AccountRepository`. Читача впізнає `AuthService` за `email` із відповіді `IdentityProvider`. Для наступної версії `lab1` варто додати сутність облікового запису.
2. **Зовнішні інтеграції немає у вимогах.** У `lab2` розсилка листів і онлайн-оплата винесені за межі обсягу, а автентифікація читача взагалі не описана: NFR-05 говорить лише про бібліотекаря, тоді як NFR-06 вимагає, щоб читач бачив тільки власні дані. Без входу читача цю вимогу не виконати. Рішення: показати `IdentityProvider`, `EmailSmsGateway` і `PaymentGateway` як зовнішні системи, обмежити їхню роль (вхід читача, два типи сповіщень, оплата карткою при стійці) і описати, що відбувається при їхній недоступності. Для `lab2` пропоную додати FR про вхід читача і сповіщення.
3. **Три сервіси не мають ні сценаріїв, ні вимог.** `ReservationService`, `FineService` і `ReaderService` відповідають прецедентам UC2 - UC5, UC7 і UC8. У `lab2` їх показано лише на діаграмі, у `lab3` для них немає sequence-діаграм, а в EARS немає жодної вимоги. Тому їхні операції я вивів із назв прецедентів і атрибутів `lab1` (позначені "нова" в розділі 3). Рішення: залишити мінімальні операції і прямо позначити їх як нові, а все інше (продовження видачі, тариф штрафу, черга бронювань) винести в розділ 9. Для наступного кроку було б правильно розписати хоча б UC7, бо від нього залежать `LoanService` і `FineService`.

### 8.5. Дрібніші спостереження

1. У `lab3` і `lab4` `LoanScreen` звертається до `LoanService` і `CatalogService` напряму. В архітектурі між ними з'явилася `WebApi`, бо вхід, права і таймаут мають перевірятися в одному місці. Послідовність повідомлень не змінилася, змінилося лише те, що кожне з них проходить через `WebApi`.
2. NFR-04 вимагає, щоб примірник мав не більше однієї відкритої видачі. У `lab1` такого обмеження немає. В архітектурі його гарантують `TransactionManager` і перевірка `hasOpenLoan()`, а на рівні `LibraryDB` воно має бути записане як обмеження унікальності. Це треба додати до моделі даних у наступній версії.
3. 10 секунд для таймаутів `WebApi` - це припущення з `lab4`, у `lab2` цього значення досі немає.
4. У `lab3` файли діаграм лежать у папці `lab3/`, а `spec.md` і скрипт посилаються на `lab3/diagrams/`. У цій роботі я `lab3` не змінював, скрипт шукає `.mmd` в обох місцях.

## 9. Поза обсягом

| Що не робиться | Чому |
|---|---|
| Діаграма розгортання (сервери, контейнери, мережа) | Завдання вимагає логічну компонентну модель. Фізичне розміщення не описується. |
| Конкретні технології (мова, фреймворк, СУБД) | У `lab2` вказано лише веб-застосунок і реляційну СУБД. Далі це рішення реалізації. |
| Керування каталогом (додавання книг, авторів, видавництв, філій) | У `lab2` для цього потрібен окремий актор, якого немає. Через це немає й зовнішнього сервісу з даними про книги за ISBN. |
| Продовження строку видачі, тариф штрафу, черга бронювань | У `lab1` і `lab2` для цього немає ні полів, ні вимог. |
| Онлайн-оплата штрафу читачем | Винесено за межі обсягу в `lab2`. |
| Електронні книги, оплата членства, журнали, програма лояльності | Виключені ще в `lab1`. |
| Резервне копіювання і моніторинг | Це налаштування середовища, а не компоненти (NFR-09). |
| Журналювання і аудит дій | У вимогах немає. Помилки сповіщень пишуться в журнал, але окремого компонента для цього я не вводив. |
