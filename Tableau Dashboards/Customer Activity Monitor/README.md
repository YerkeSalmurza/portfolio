# 🏦 Customer Activity Monitor

Одностраничный дашборд для мониторинга базы активных клиентов банка (SME / Corporate): сколько клиентов активно, за счёт чего база растёт или сокращается, и какие продукты они используют.

> Датасет синтетический, сгенерирован для портфолио. Логика расчёта повторяет боевой банковский отчёт.

📊 **[Live Dashboard (Tableau Public) →](https://public.tableau.com/app/profile/yerke.salmurza/viz/CustomerActivityMonitor/CustomerActivityMonitor)**

**Стек:** `Tableau` `LOD Expressions` `Table Calculations` `Parameters` `Excel`

---

## 📋 Общая структура

**Размер:** 1366×768, одна страница.

**Шапка:**
- Переключатель **day / month**: параметр `P | WF Period` (Daily / Monthly). Переключает все графики между дневным и месячным режимом.
- Выбор месяца: параметр `P | Month`
- Фильтры: **Region**, **Business Block**, **Segment**
- Иконка ⓘ: всплывающая подсказка с определением активного клиента и категорий движения

**Блоки:**
1. **KPI-карточки:** Active Clients, Inflow, Net Change, Outflow. В каждой сравнение с предыдущим рабочим днём и с прошлым месяцем.
2. **Active clients:** динамика базы (по дням или по концам месяцев)
3. **Net change:** чистое изменение базы за период
4. **Client movement:** waterfall: база на начало → категории движения → база на конец
5. **Inflow & outflow:** приток и отток по периодам
6. **Monthly client movement:** матрица категорий движения по месяцам
7. **Product penetration:** доля активных клиентов с каждым продуктом

**Категории движения клиентов:**
| Категория | Тип | Определение |
|---|---|---|
| New Active | Inflow | Онбординг за последние 90 дней, впервые стал активным |
| Reactivated | Inflow | Действующий клиент снова стал активным |
| Returned | Inflow | Клиент ушёл из базы и вернулся активным |
| Went Dormant | Outflow | Остаётся клиентом, но перестал быть активным |
| Churned | Outflow | Активный клиент ушёл из клиентской базы |

> Клиент активен на дату, если выполняет хотя бы один критерий активности: значимый остаток на счёте, действующий кредит, пакет услуг, регулярные транзакции, торговое финансирование / FX / гарантии.

---

## 📸 Скриншоты

**Режим day:** последний рабочий день выбранного месяца против предыдущего рабочего дня

![Daily view](screenshots/01_daily_view.png)

**Режим month:** конец выбранного месяца против конца предыдущего месяца

![Monthly view](screenshots/02_monthly_view.png)

---

## 🗂️ Источник данных

Excel-файл `Active Clients Portfolio Data.xlsx` → лист `Data` → Tableau Extract (.hyper).

Одна плоская таблица, где разные блоки дашборда хранятся в разрезе поля `BLOCK_NAME`:

| Поле | Описание |
|---|---|
| `REPORT_DATE`, `IS_MONTH_END` | Дата среза и флаг конца месяца |
| `REGION`, `BUSINESS_BLOCK`, `SEGMENT` | Измерения для фильтров |
| `ACT1` | Активные клиенты на дату |
| `BRAND_NEW`, `AWOKE`, `REANIM` | Притоки: New Active, Reactivated, Returned |
| `ASLEEP`, `GONE` | Оттоки: Went Dormant, Churned |
| `DELTA` | Чистое изменение |
| `METRIC`, `VAL` | Метрика / значение (продукты, категории движения) |
| `WF_PERIOD`, `WF_D0`, `WF_D1`, `WF_ORDER`, `WF_VAL` | Waterfall: период (DAY / MON), даты начала и конца, порядок шага, значение |
| `LOAD_DTTM` | Время загрузки данных |

---

## 📐 Вычисляемые поля

Поля сгруппированы по префиксам: `DT` — даты, `KPI` — карточки, `WFS` — waterfall, `MOV` — движение, `PR` — продукты.

### Якорные даты (DT)

Все расчёты строятся от выбранного месяца в параметре `P | Month`. Через FIXED LOD находятся последний день месяца, предыдущий рабочий день и конец прошлого месяца.

```sql
// DT | MaxDate — последний доступный день выбранного месяца
{ FIXED : MAX(IF DATE(DATETRUNC('month', [REPORT_DATE])) = [P | Month] THEN [REPORT_DATE] END) }
```
```sql
// DT | PrevDate — предыдущий рабочий день
{ FIXED : MAX(IF [REPORT_DATE] < [DT | MaxDate] THEN [REPORT_DATE] END) }
```
```sql
// DT | PrevMonthEnd — последний день прошлого месяца
{ FIXED : MAX(IF [REPORT_DATE] < DATETRUNC('month', [DT | MaxDate]) THEN [REPORT_DATE] END) }
```
```sql
// DT | WF Month — месячная строка waterfall для выбранного месяца
{ FIXED : MAX(IF [WF_PERIOD] = 'MON' AND DATETRUNC('month', [WF_D1]) = DATETRUNC('month', [DT | MaxDate]) THEN [WF_D1] END) }
```

---

### KPI-карточки

**Active Clients**
```sql
// KPI | AC
SUM(IF [REPORT_DATE] = [DT | MaxDate] THEN [ACT1] END)

// KPI | AC PD — предыдущий день
SUM(IF [REPORT_DATE] = [DT | PrevDate] THEN [ACT1] END)

// KPI | AC DoD / AC DoD %
ZN([KPI | AC]) - ZN([KPI | AC PD])
([KPI | AC] - [KPI | AC PD]) / [KPI | AC PD]

// KPI | AC PM / AC MoM / AC MoM %
SUM(IF [REPORT_DATE] = [DT | PrevMonthEnd] THEN [ACT1] END)
[KPI | AC] - [KPI | AC PM]
([KPI | AC] - [KPI | AC PM]) / [KPI | AC PM]
```

**Inflow:** за день считается по полям притока, за месяц берётся из waterfall (MTD)
```sql
// KPI | IN
SUM(IF [REPORT_DATE] = [DT | MaxDate]
    THEN ZN([BRAND_NEW]) + ZN([AWOKE]) + ZN([REANIM]) END)

// KPI | IN DoD %
IF ZN([KPI | IN PD]) <> 0 THEN [KPI | IN DoD] / [KPI | IN PD] END

// KPI | IN MTD
SUM(IF [BLOCK_NAME] = 'Waterfall' AND [WF_PERIOD] = 'MON' AND [WF_D1] = [DT | WF Month]
       AND [MOV | Group M] = 'Inflow' THEN [WF_VAL] END)

// KPI | IN MoM %
[KPI | IN MoM] / [KPI | IN PMon]
```

**Outflow:** знаменатель берётся по модулю, потому что отток хранится с минусом
```sql
// KPI | OUT
SUM(IF [REPORT_DATE] = [DT | MaxDate] THEN ZN([ASLEEP]) + ZN([GONE]) END)

// KPI | OUT DoD %
IF ZN([KPI | OUT PD]) <> 0 THEN [KPI | OUT DoD] / ABS([KPI | OUT PD]) END

// KPI | OUT MoM %
[KPI | OUT MoM] / ABS([KPI | OUT PMon])
```

**Net Change**
```sql
// KPI | NET
ZN([KPI | IN]) + ZN([KPI | OUT])

// KPI | NET MTD
ZN([KPI | IN MTD]) + ZN([KPI | OUT MTD])
```

Стрелки ▲/▼ сделаны отдельными полями, чтобы покрасить их в разные цвета:
```sql
// KPI | AC DoD Arrow Up
IF [KPI | AC DoD] > 0 THEN "▲" END

// KPI | AC DoD Arrow Down
IF [KPI | AC DoD] < 0 THEN "▼" END
```

---

### Переключатель day / month

Кнопка-переключатель собрана из отдельного листа `Toggle | Period`: активная половина подсвечивается.
```sql
// Mode | Label
IF [WF_PERIOD] = 'DAY' THEN 'Daily' ELSEIF [WF_PERIOD] = 'MON' THEN 'Monthly' END

// Mode | Active — цвет кнопки
IF [Mode | Label] = [P | WF Period] THEN 'On' ELSE 'Off' END

// Mode | Text On / Text Off — подпись (белая на активной, тёмная на неактивной)
IF [Mode | Label] = [P | WF Period] THEN
    IF [Mode | Label] = 'Daily' THEN 'day' ELSE 'month' END
END
```

Дневная и месячная версии графиков лежат в одном контейнере. Видимость каждой задаётся булевым полем (dynamic zone visibility):
```sql
// AC | Show Daily
[P | WF Period] = 'Daily'

// AC | Show Monthly
[P | WF Period] = 'Monthly'
```

---

### Active clients / Net change

```sql
// MON | AC — база на конец месяца
SUM(IF [IS_MONTH_END] = 1 THEN [ACT1] END)

// MON | Color — выбранный месяц выделяется синим
IF LAST() = 0 THEN "Cur" ELSE "Prev" END

// AC | Up Down — цвет точки на дневной линии (рост / падение к предыдущему дню)
IF SUM([ACT1]) - LOOKUP(SUM([ACT1]), -1) < 0 THEN 'Down'
ELSEIF SUM([ACT1]) - LOOKUP(SUM([ACT1]), -1) >= 0 THEN 'Up'
END

// DYN | Delta Sign
IF SUM([DELTA]) < 0 THEN "Neg" ELSE "Pos" END

// DELTA | M — месячное изменение: конец периода минус начало
IF [WF_PERIOD] = 'MON' AND [WF_ORDER] = 9 THEN [WF_VAL]
ELSEIF [WF_PERIOD] = 'MON' AND [WF_ORDER] = 1 THEN -[WF_VAL] END
```

---

### Client movement — waterfall на табличных вычислениях

Waterfall построен на Gantt bar: `WFS | Pos` задаёт позицию, `WFS | Size` задаёт длину бара. Столбцы начала и конца (AC Start / AC End) намеренно «обрезаются»: их высота считается как 3× максимальный поток. Иначе база в 30K визуально задавила бы движения в сотни клиентов.

```sql
// WFS | Period Key
CASE [P | WF Period] WHEN 'Daily' THEN 'DAY' WHEN 'Monthly' THEN 'MON' END

// WFS | Sel D1 — конечная дата шага waterfall
IF [WFS | Period Key] = 'DAY'
THEN { FIXED : MAX(IF [WF_PERIOD]='DAY' AND [WF_D1] <= DATE([DT | MaxDate]) THEN [WF_D1] END) }
ELSE { FIXED : MAX(IF [WF_PERIOD]='MON' AND DATETRUNC('month',[WF_D1]) = [P | Month] THEN [WF_D1] END) }
END

// WFS | Filter
[WF_PERIOD] = [WFS | Period Key] AND [WF_D1] = [WFS | Sel D1]
```
```sql
// WFS | Value
SUM([WF_VAL])

// WFS | Max Flow — максимальный поток без учёта столбцов начала и конца
WINDOW_MAX(IF FIRST() <> 0 AND LAST() <> 0 THEN ABS([WFS | Value]) END)

// WFS | Base
IF FIRST() = 0 THEN 3 * MAX(ZN([WFS | Max Flow]), 1) + MAX([WFS | Value] - LOOKUP([WFS | Value], LAST()), 0)
ELSEIF LAST() = 0 THEN 3 * MAX(ZN([WFS | Max Flow]), 1) + MAX([WFS | Value] - LOOKUP([WFS | Value], FIRST()), 0)
ELSE [WFS | Value]
END

// WFS | Pos
IF LAST() = 0 THEN [WFS | Base] ELSE RUNNING_SUM([WFS | Base]) END

// WFS | Size
-[WFS | Base]

// WFS | Color
IF FIRST() = 0 OR LAST() = 0 THEN 'AC'
ELSEIF [WFS | Value] >= 0 THEN 'Up' ELSE 'Down' END
```
```sql
// WFS | Order
CASE [METRIC]
WHEN 'AC Start' THEN 1  WHEN 'Churned' THEN 2  WHEN 'Returned' THEN 3
WHEN 'Reactivated' THEN 4  WHEN 'Went Dormant' THEN 5  WHEN 'New Active' THEN 6
WHEN 'Transfer In' THEN 7  WHEN 'Transfer Out' THEN 8  WHEN 'AC End' THEN 9
END

// WFS | Show — скрываем нулевые шаги и переводы в дневном режиме
IF [WFS | Period Key] = 'DAY' AND (MIN([WF_ORDER]) = 7 OR MIN([WF_ORDER]) = 8) THEN NULL
ELSEIF SUM([WF_VAL]) <> 0 OR MIN([WF_ORDER]) = 1 OR MIN([WF_ORDER]) = 9 THEN 'Yes'
END

// WFS | Header — подпись столбцов начала и конца с датой
CASE [METRIC]
WHEN 'AC Start' THEN 'AC on ' + [WFS | D0 Short]
WHEN 'AC End'   THEN 'AC on ' + [WFS | D1 Short]
ELSE [METRIC]
END

// WFS | Label
IF FIRST() = 0 OR LAST() = 0 THEN [WFS | Num Text]
ELSEIF [WFS | Value] > 0 THEN '+' + [WFS | Num Text]
ELSEIF [WFS | Value] < 0 THEN '-' + [WFS | Num Text]
ELSE '0'
END

// WFS | Num Text — разделитель тысяч в строковой метке
IF ABS([WFS | Value]) >= 1000
THEN STR(INT(ABS([WFS | Value]) / 1000)) + ',' + RIGHT('00' + STR(INT(ABS([WFS | Value])) % 1000), 3)
ELSE STR(INT(ABS([WFS | Value])))
END
```

---

### Inflow & outflow / Monthly client movement

```sql
// MOV | Group — дневные категории
IF [METRIC] = 'New Active' OR [METRIC] = 'Reactivated' OR [METRIC] = 'Returned' THEN 'Inflow'
ELSEIF [METRIC] = 'Went Dormant' OR [METRIC] = 'Churned' THEN 'Outflow'
END

// MOV | Group M — месячные категории (по порядку шага waterfall)
CASE [WF_ORDER]
    WHEN 3 THEN 'Inflow' WHEN 4 THEN 'Inflow' WHEN 6 THEN 'Inflow' WHEN 7 THEN 'Inflow'
    WHEN 2 THEN 'Outflow' WHEN 5 THEN 'Outflow' WHEN 8 THEN 'Outflow'
END

// MOV | Flow
SUM(IF NOT ISNULL([MOV | Group]) THEN [VAL] END)
```

---

### Product penetration

Доля считается от строки `Total Active` через `WINDOW_MAX`. Серая «дорожка» — служебная мера `PR | Track` = 1.0 на двойной оси.

```sql
// PR | D1 / PR | D0 — даты сравнения зависят от режима day / month
IF [P | WF Period] = 'Daily'
THEN { FIXED : MAX(IF DATE([REPORT_DATE]) <= DATE([DT | MaxDate]) THEN DATE([REPORT_DATE]) END) }
ELSE { FIXED : MAX(IF [IS_MONTH_END] = 1
                   AND DATETRUNC('month', DATE([REPORT_DATE])) = [P | Month]
                   THEN DATE([REPORT_DATE]) END) }
END

// PR | Value / PR | Prev / PR | Change
SUM(IF DATE([REPORT_DATE]) = [PR | D1] THEN [VAL] END)
SUM(IF DATE([REPORT_DATE]) = [PR | D0] THEN [VAL] END)
ZN([PR | Value]) - ZN([PR | Prev])

// PR | Share — проникновение = клиенты с продуктом / все активные
[PR | Value] / WINDOW_MAX([PR | Value])

// PR | Fill2 / PR | Track — синяя заливка и серая дорожка (без строки Total Active)
IF ATTR([METRIC]) = 'Total Active' THEN NULL ELSE [PR | Share] END
IF ATTR([METRIC]) = 'Total Active' THEN NULL ELSE 1.0 END
```

---

## 📁 Файлы

- [`Customer Activity Monitor.twbx`](Customer%20Activity%20Monitor.twbx): упакованная книга Tableau
- [`screenshots/`](screenshots/): скриншоты в режимах day и month
