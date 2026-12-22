# Инструкция для AI-агента: Редактируемые vs Read-Only поля и таблицы LV WMS 2025 (с привязкой к БД `LV_MERIDIAN`)

**Источник:** Руководство LV wms 2025, коммит `46c33672a70403a13e26815cae0169ff4ec86b27` (235 разделов); схема БД `LV_MERIDIAN` из `wms-web/docs/db/generated/` (выгрузка 2026-12-21); `wms-constructor/docs/DATA-MAP-LV_MERIDIAN.md`.
**Статус:** производная спецификация для агента (не транскрипция страницы руководства). Утверждение `VERIFIED` — сверено с текстом раздела руководства и `columns.csv`; `INFERRED` — вывод по имени колонки, требует сверки с живой формой; `NEEDS HUMAN VERIFICATION` — список в конце файла.
**Дата:** 2026-12-22

> Запись в `LV_MERIDIAN` запрещена до отдельного решения администратора (`wms-web/docs/DECISIONS.md`, 2026-12-09: запись позже — только через хранимые процедуры вендора). Эта инструкция описывает режимы полей для реализации экранов и будущего API; операции записи не реализуются без решения о записи.


Источники (снимок коммита `46c33672a70403a13e26815cae0169ff4ec86b27` репозитория `cladkyimaffin-hue/meridian`):

* [Руководство LV wms 2025](https://github.com/cladkyimaffin-hue/meridian/tree/46c33672a70403a13e26815cae0169ff4ec86b27/docs/%D0%A0%D1%83%D0%BA%D0%BE%D0%B2%D0%BE%D0%B4%D1%81%D1%82%D0%B2%D0%BE%20LV%20wms%202025) (235 `.md`-файлов, 7 глав + введение)
* [Схема БД `wms-web/docs/db`](https://github.com/cladkyimaffin-hue/meridian/tree/46c33672a70403a13e26815cae0169ff4ec86b27/wms-web/docs/db) (`SCHEMA-OVERVIEW.md`, `columns.csv`, `topics/product.md`, `topics/stock.md`)
* [Карта данных `DATA-MAP-LV_MERIDIAN.md`](https://github.com/cladkyimaffin-hue/meridian/blob/46c33672a70403a13e26815cae0169ff4ec86b27/wms-constructor/docs/DATA-MAP-LV_MERIDIAN.md)

Масштаб БД `LV_MERIDIAN` (`SCHEMA-OVERVIEW.md`, выгрузка от 2026-12-21): **1 237 таблиц** (504 с данными; таблиц с префиксом `LV_` — 577, из них с данными — 229), **1 306 представлений** (`V*`, `VST*`, `VP*`, и др.), **51 функция/процедура**, **2 076 внешних ключей**.

---

## 0. Глобальные правила для агента (UI → БД)

Базовое правило по типам экранов: **«… – Поиск»** — только фильтры и таблица результатов (read-only; к редактированию ведут «Новый», выбор строки, контекстное меню); **«… – Управление»** — ввод и редактирование, но внутри часто есть серые, информационные, авторасчётные и индикаторные поля; **журналы, сводки, отчёты, «…запас», «Краткий просмотр»** — строго read-only (отображение, печать, выгрузка).


При генерации экранов, API-эндпоинтов и прав редактирования руководствуйся следующими инвариантами:

1. **Экраны «… – Поиск»** → строго `READ-ONLY` (`SELECT` по `V*`-представлениям или таблицам с фильтрами). Изменение записей на самой таблице поиска запрещено; переход к редактированию выполняется кнопками «Новый» / «Изменить» / контекстным меню.
2. **Экраны «… – Управление»** → режим `EDITABLE` (`INSERT`/`UPDATE`), но **каждое** поле проверяется по правилам ниже:
   * **`edit`** — прямой ввод или выбор из справочника (`SELECT` из FK-таблицы).
   * **`create-only`** — редактируется только при создании записи (`INSERT`), блокируется при `UPDATE` (например, шаблон товара).
   * **`auto/edit`** — автогенерация при создании (если включена настройка нумератора) или ручной ввод кода.
   * **`conditional`** — редактируется только при выполнении условия (иначе `disabled`).
   * **`computed`** — пересчитывается системой; прямой ввод отключён.
   * **`readonly`** — информационное поле, счётчик, индикатор состояния, FK-отображение или поле, выделенное серым цветом в UI.
   * **`action-only`** — меняется не прямым `UPDATE` ячейки, а специальной операцией/кнопкой (например, «Заменить запас», «Копировать запас в план», «Внести изменение»).
3. **Журналы, архивы, сводки и отчёты (`LOG_*`, `LV_Log*`, `LV_ShipStock`, «Краткий просмотр», «План подсчетов», отчёты)** → строго `READ-ONLY`. Писать в `LV_Log*` вручную из форм запрещено.

### Легенда статусов покрытия

* **Подтверждено** — столбец найден в `topics/product.md`, `topics/stock.md`, `columns.csv` или `DATA-MAP-LV_MERIDIAN.md`, и поведение поля сверено с `.md`-файлом руководства.
* **Выведено (`INFERRED`)** — колонка существует в схеме, но соответствие полю формы следует из имени колонки и не подтверждено живой формой вендора.
* **Проверить в `columns.csv`** — форма или поле есть в оглавлении/руководстве, но точный столбец не попал в открытые выдержки (не выдумывать имя столбца — перед генерацией SQL сверить по `wms-web/docs/db/generated/columns.csv`).

### Сводная классификация экранов по главам

| Глава | Только отображение / поиск (read-only) | Ввод и редактирование (editable) |
| --- | --- | --- |
| 1. Товар | «Товар – Поиск» (все вкладки), «Единица – поиск», дерево иерархии упаковок и сводные таблицы справа на вкладке «Единицы измерения» | «Товар – Управление», «Единица – Управление», дочерние формы описаний |
| 2. Приход | «Ожидаемые приходы – Поиск», «Возвраты товара – Поиск», «Поставщики – Поиск», «Заказы на поставку – Поиск», «Журнал приема товара»; в «Приход – Управление»: «Краткий просмотр» | «Ожидаемые приходы – Управление», «Приход – Управление», «Возвраты товара – Управление», «Поставщики – Управление», «Заказы на поставку – Управление» |
| 3. Задания | «Задания» (критерии и результаты), «Списки заданий – Поиск», отчёты модулей | «Задания – Управление: № кода задания…» (ограниченно), создание заданий перемещения/пополнения, «Пре-упаковка – Управление» |
| 4. Расход | «Расходные заказы – Поиск» (все вкладки), пустая вкладка «Расходные партии» на создании заказа | «Расходные заказы – Управление», «Упаковки расходных заказов» (операции) |
| 5. Отгрузка | «Отгрузки – Поиск», «Отгруженный запас», «Расход – Упаковки расходных заказов» (просмотр и печать) | «Отгрузки – Управление» (создаётся из «Отгрузки – Поиск» кнопкой «Новый», `162`), терминальные операции |
| 6. Товарный запас | «Товарный запас – Поиск» (все вкладки), «Журнал склада» | «Товарный запас – Управление» (точечно), «Единица хранения – Управление», «Списание», «Изменение упаковки/переупаковка» |
| 7. Инвентаризация | «План подсчетов», отчёты «Инвентаризационная опись» и «Сличительная ведомость» | Заголовок и детализация плана инвентаризации, пересчёт, отмена/добавление ячеек |

---

## Глава 1. Группа меню «Товар»

### 1.1. Режим экранов

| Экран / вкладка | Режим | Основные таблицы БД |
| --- | --- | --- |
| «Товар – Поиск» (Общие сведения, Дополнительно, Атрибуты, Атрибуты хранения) | `READ-ONLY` | `LV_Product`, `LV_ProductLang`, `LV_ProductAttributesValues`, `LV_ProductStockAttributes` |
| «Товар – Управление» | `EDITABLE` | `LV_Product`, `LV_ProductLang`, `LV_ProductDepositor`, `LV_ProductLS`, `LV_ItemUnit`, `LV_ProductAttributesValues`, `LV_ProductStockAttributes`, `LV_ProductBarcode` |
| «Единица – поиск» | `READ-ONLY` | `LV_Unit`, `LV_UnitLang`, `LV_UnitType` |
| «Единица – Управление» | `EDITABLE` | `LV_Unit`, `LV_UnitLang`, `LV_UnitType` |
| «Печать этикеток товара» / «Печать этикеток SSCC» | `READ-ONLY` (печать) | Проверить в `columns.csv` |

### 1.2. «Товар – Управление». Вкладка «Общие сведения» (`011`)

| Поле / таблица UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| Код | `edit` | `dbo.LV_Product` | `prd_PrimaryCode` | Локальный код товара (артикул) |
| Альтернативный код | `edit` | `dbo.LV_Product` | `prd_SecondaryCode` | Альтернативный код товара |
| Описание (дочерняя форма по языкам) | `edit` | `dbo.LV_ProductLang` | `prdl_Description` | Связь `prdl_ProductID` → `prd_ID`, язык `prdl_LanguageID` (`4` = русский) |
| Краткое описание (дочерняя форма по языкам) | `edit` | `dbo.LV_ProductLang` | `prdl_ShortDescription` | Связь `prdl_ProductID` → `prd_ID`, язык `prdl_LanguageID` |
| Тип товара | `edit` (FK) | `dbo.LV_Product` | `prd_ItemTypeID` | Справочник `SYS_ItemType` (Поставляемый / Производимый / Вспомогательный) |
| Шаблон товара / Товарный шаблон | `create-only` | `dbo.LV_Product` | `prd_TemplateID` | → `LV_ProductTemplate`; используется только при создании записи |
| Неактивный | `edit` (flag) | `dbo.LV_Product` | `prd_InactiveLED` | Переключатель |
| Контроль номеров партий | `edit` (flag) | `dbo.LV_Product` | `prd_LotControlledLED` | Переключатель |
| Счетчик вариантов | `readonly` | `dbo.LV_Product` | `prd_VariantSeq` | В руководстве прямо указано: *«Возможен только просмотр»* |
| Исключить из учтенного запаса | `edit` (flag) | `dbo.LV_Product` | `prd_NoAccountStockLED` | Не участвует в учтённом запасе и отчётах |
| Упаковочный материал | `edit` (flag) | `dbo.LV_Product` | `prd_PackingMaterialLED` | Товар используется как упаковочный материал |
| Разрешить свободные атрибуты | `edit` (flag) | `dbo.LV_Product` | `prd_AllowFreeStockAttrLED` |  |
| Контроль вариантов | `edit` (flag) | `dbo.LV_Product` | `prd_VariantControlledLED` | Атрибуты варианта задаются на вкладке «Атрибуты» |
| Автоматически генерировать код вариантов | `edit` (flag) | `dbo.LV_Product` | `prd_VarCodeGenerateLED` |  |
| Комплекты товаров (наборы) | `edit` (flag) | `dbo.LV_Product` | `prd_KeepKitInvLED` (`INFERRED`) | Кандидат по имени; альтернатива — `prd_BondLED`. Проверить по живой форме |
| Не резервировать товар на КК | `edit` (flag) | `dbo.LV_Product` | `prd_AllocateQCStockLED` (`INFERRED`, инверсия) | Проверить полярность флага на живой форме |
| Только детальное представление; Контроль по аналитическому представлению; Возвращаемый | `edit` (flags) | `dbo.LV_Product` | Проверить в `columns.csv` | Кандидаты `prd_PhantomLED`, `prd_BondLED`, `prd_TemplateLED` не назначать без сверки с живой формой |
| Таблица «Владельцы товара» (1 колонка) | `edit` (таблица) | `dbo.LV_ProductDepositor` | `pdp_ProductID`, `pdp_DepositorID`, `pdp_DomainID` | Выбор одного или нескольких владельцев |

### 1.3. «Товар – Управление». Вкладка «Дополнительно» (`012`)

| Поле / таблица UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| Подразделение / складской комплекс | `edit` (FK) | `dbo.LV_ProductLS` | `pls_LogisticSiteID`, `pls_DomainID` | Привязка к складскому комплексу |
| Резервный запас | `edit` | `dbo.LV_ProductLS` | `pls_SafetyStock` | Числовое поле |
| Процент блокирования | `edit` | `dbo.LV_ProductLS` | `pls_RetentionPercentage` | Числовое поле |
| Цена единицы отгрузки | `edit` | `dbo.LV_ProductLS` | `pls_SUValue` | Числовое поле |
| Период пересмотра повторных заказов | `edit` | `dbo.LV_ProductLS` | `pls_ReorderReviewPeriod` | Интервал в днях (`012`). Не `pls_CountPeriod` — тот относится к циклу подсчёта вместе с `pls_CountDate` |
| Отслеживание серийного номера | `edit` (flag) | `dbo.LV_ProductLS` | `pls_SNLED` | Переключатель |
| Единица по умолчанию | `edit` (FK) | `dbo.LV_ProductLS` | `pls_DefaultLUID` (`INFERRED`) | Логистическая единица по умолчанию |
| Единица пополнения | `edit` (FK) | `dbo.LV_ProductLS` | `pls_ReplItemUnitID` (`INFERRED`) | Тип упаковки пополнения из центральной ячейки |
| Минимальное количество пополнения | `edit` | `dbo.LV_ProductLS` | `pls_MinReplQty` (`INFERRED`) | Минимум для пополнения |
| Ожидаемое время поступления прихода | `edit` | `dbo.LV_ProductLS` | `pls_POLeadTime` (`INFERRED`) | Интервал «заказ на покупку → приёмка» |
| Сохранять задания отбора в SU; Размещать с учётом FIFO; Размещать в зону ячеек отбора; Игнорировать альтернативные единицы при слиянии | `edit` (flags) | `dbo.LV_Product` | `prd_KeepPickTasksInSULED`, `prd_PutByFIFOLED`, `prd_TryPutInPickingSectorLED`, `prd_MergeDifAltQtyLED` | Группировка «Общие настройки товара» в `012` |
| Track SN by SSCC; Количество серийных номеров по верхнему типу упаковки | `edit` (flags) | `dbo.LV_ProductLS` | `pls_SNPerSSCCLED`, `pls_TopQtySNLED` (`INFERRED`) | Учёт серийных номеров |
| Подразделение | `edit` (FK) | Проверить в `columns.csv` | — | Поле есть только при включённом модуле производства; в `LV_ProductLS` колонки подразделения нет |
| «Приоритет типов ячеек», «Значения атрибутов для блокирования ТЗ» | `edit` (таблицы/группы) | дочерние таблицы (проверить) | Проверить в `columns.csv` | Явно помеченных `read-only` полей в `012` нет |

### 1.4. «Товар – Управление». Вкладка «Единицы измерения» (`013`)

| Поле / таблица UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| Дерево иерархии упаковок (слева) | `readonly` | `dbo.LV_ItemUnit` | `itu_ID`, `itu_ProductID`, `itu_UnitID`, `itu_UseLevelID` | Отображение структуры |
| Две сводные таблицы справа (типы упаковки, пересчёт к мин. единице) | `readonly` | `dbo.LV_ItemUnit`, `dbo.LV_ItemPackTypeHierarchy`, `dbo.LV_Unit` | `iph_ParentItemUnitID`, `iph_ChildItemUnitID`, `unt_Conversion` | Отображение настроенной структуры (не форма ввода) |
| Кнопка «Новый» → форма «Единицы измерения – Управление» | `edit` | `dbo.LV_ItemUnit` | `itu_ProductID`, `itu_UnitID`, `itu_UseLevelID` (`→ LV_ItemUnitUseLevel`), `itu_AlternateStockUnitLED`, `itu_RecordInTransTypeID`, `itu_RecordPerUnitLED`, `itu_ConsumerUnitLED`, `itu_OrderUnitLED`, `itu_ReceivingUnitLED`, `itu_PickWholeLED` | Основная форма редактирования единиц товара |
| Держать на складе | `conditional` | `dbo.LV_ItemUnit` | Проверить в `columns.csv` | **Недоступно**, если способ использования = «В иерархии типов упаковки» |
| Номер SSCC | `conditional` | `dbo.LV_ItemUnit` | Проверить в `columns.csv` | **Недоступно**, если единица не используется как единица хранения |
| Таблица «Иерархия типов упаковки» (Коробка, Количество, Уровни) | `edit` (таблица) | `dbo.LV_ItemPackTypeHierarchy` | `iph_ParentItemUnitID`, `iph_ChildItemUnitID`, `iph_Quantity`, `iph_Layers` | FK на `LV_ItemUnit` (`VERIFIED` по `foreign_keys.csv`) |
| Вкладка «Параметры типа упаковки» в форме единицы товара (`021`) | `edit` | `dbo.LV_StandardPackType` | `sdp_Length`, `sdp_Width`, `sdp_Height`, `sdp_LengthUnitID`, `sdp_Volume`, `sdp_VolumeUnitID`, `sdp_GeometryID` (→ `LV_Geometry`), `sdp_DeadWeight`, `sdp_WeightUnitID`, `sdp_EmptyDimensionsLED`, `sdp_ContainerLED` | Стандартный тип упаковки единицы измерения |
| Параметры типа упаковки для конкретного товара (`013`) | `edit` | `dbo.LV_ItemPackType` | `ipt_ItemUnitID` (→ `LV_ItemUnit`), `ipt_Length`, `ipt_Width`, `ipt_Height`, `ipt_Volume`, `ipt_GeometryID`, `ipt_DeadWeight`, `ipt_NetWeight`, `ipt_WeightUnitID` | Вес нетто / вес упаковки для формул паллета (`013`) |
| Номер SSCC; Коэффициент укладки | `edit` | `dbo.LV_ItemPackType` / `LV_StandardPackType` | `ipt_SSCCCode` / `sdp_SSCCCode`; `ipt_StowageFactor` (`INFERRED`) | Код типа упаковки для генерации SSCC; число уровней укладки |

### 1.5. «Товар – Управление». Вкладка «Атрибуты» (`014`)

| Поле / таблица UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| Атрибут, Значение | `edit` | `dbo.LV_ProductAttributesValues` | `pav_ProductID`, `pav_attributeID` (`→ LV_ProductAttributes`), `pav_Value`, `pav_DomainID`, `pav_LogisticSiteID` | Форма «Атрибуты – управление» |
| Приоритеты | `conditional` | `dbo.LV_ProductAttributesValues` | `pav_Order` | **Разрешено только если указано > 1 значения** для одного атрибута |
| Не использовать при размещении | `edit` (flag) | `dbo.LV_ProductAttributesValues` | `pav_NotForPuttingLED` | Переключатель |
| Совместить со значением ячейки | `edit` (flag) | `dbo.LV_ProductAttributesValues` | `pav_RequiredForStorageLed` | Переключатель |
| Таблица «Атрибуты хранения» (нижний блок) | `edit` (таблица) | `dbo.LV_ProductStockAttributes` | `psa_ProductID`, `psa_AttributeID`, `psa_MultipleValuesLED`, `psa_UniquePerCULED`, `psa_AutoValueOverrideID`, `psa_UseInVariantLED`, `psa_UseInLotLED`, `psa_OutboundPolicyID`, `psa_PolicyPriority` | Настройки атрибутов запаса |

### 1.6. «Товар – Управление». Вкладка «Штрих коды» (`015`)

| Поле / таблица UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| Штрих код | `edit` | `dbo.LV_ProductBarcode` | `pbc_String` | Кнопки «Новый» / «Изменить» / «Удалить» |
| Тип штрих кода (`EAN 13`, `EAN 8`, `ITF 14`) | `edit` (FK) | `dbo.LV_ProductBarcode` | `pbc_BarcodeTypeID` | Справочник типов ШК |
| Типы упаковки товара | `edit` (FK) | `dbo.LV_ProductBarcode` | `pbc_ItemUnitID` | Связь с `LV_ItemUnit` |
| Коэффициент | `edit` | `dbo.LV_ProductBarcode` | `pbc_Multiplier` | Числовое поле |
| Используется в этикетке контейнера | `edit` (flag) | `dbo.LV_ProductBarcode` | `pbc_UseInContLabelLED` | Переключатель |
| Памятка / примечание | `edit` | `dbo.LV_ProductBarcode` | `pbc_Memo` | Текст |

*Вкладки «Скрипт проверки», «Возвратные товары/тара», «Формула» (стр. 38–39 руководства): отдельные `.md`-файлы не открывались — перед реализацией сверить поля и столбцы в `columns.csv`.*

---

## Глава 2. Группа меню «Приход»

### 2.1. Режим экранов

| Экран | Режим | Основные таблицы БД |
| --- | --- | --- |
| «Ожидаемые приходы – Поиск», «Возвраты товара – Поиск», «Поставщики – Поиск», «Заказы на поставку – Поиск» | `READ-ONLY` | `LV_Receipt` и сопутствующие представления `V*` |
| «Журнал приема товара» | `READ-ONLY` | `LV_Log*` / `LOG_Receipt` (снимки для 1С) |
| «Ожидаемые приходы – Управление» | `EDITABLE` | `dbo.LV_Receipt`, `dbo.LV_ReceiptItem`, `dbo.LV_ReceiptItemAllocation` |
| «Приход – Управление» | Смешанный | `dbo.LV_Receipt`, `dbo.LV_ReceiptItem`, `dbo.LV_StockContainer` |
| «Возвраты товара – Управление», «Поставщики – Управление», «Заказы на поставку – Управление», «Типы ожидаемых приходов», «Причины возврата товара», «Типы заказов на поставку» | `EDITABLE` | Возвраты: `LV_Return`, `LV_ReturnItem`, справочник причин `LV_ReturnReason` (`rer_Code`, `rer_Description`); поставщики: `LV_Supplier` (`spl_Code`); заказы поставщику: `LV_PurchaseOrder`, `LV_PurchaseOrderItem`; типы: `LV_ReceiptType` (`rtt_*`), `LV_PurchaseOrderType` (`pot_*`). Таблицы существуют в схеме (`VERIFIED`), часть пуста на выгрузке 2026-12-21 |

### 2.2. «Ожидаемые приходы – Управление». Вкладка «Общие сведения» (`033`)

| Поле / таблица UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| Код | `edit` | `dbo.LV_Receipt` | `rct_Code` | Номер ожидаемого прихода |
| Поставщик | `edit` (FK) | `dbo.LV_Receipt` | `rct_SupplierID` | Выбор поставщика |
| Типы ожидаемых приходов | `edit` (FK) | `dbo.LV_Receipt` | `rct_TypeID` | → `LV_ReceiptType` |
| Статус (В ожидании / Приостановлен / В работе / Выполнен / Отменен) | `edit` (FK) | `dbo.LV_Receipt` | `rct_ProgressID` | → `LV_ProgressStatus` |
| Дата ввода | `edit` | `dbo.LV_Receipt` | `rct_InputDate` | Ввод и коррекция |
| Ожидаемая дата | `edit` | `dbo.LV_Receipt` | `rct_ExpectedDate` | Ввод и коррекция |
| Дата приема | `edit` | `dbo.LV_Receipt` | `rct_ActualDate` | Ввод и коррекция |
| Количество строк | `computed` / `readonly` | `dbo.LV_Receipt` | `rct_LineCount` | Считается по строкам `LV_ReceiptItem` |
| Таблица «Товар» — строка прихода | `edit` (таблица) | `dbo.LV_ReceiptItem` | `rci_ID` (PK), `rci_ReceiptID`, `rci_ProductID`, `rci_ProdItemID`, `rci_POrderItemID`, `rci_ReceiptLine` | Связи и номер строки |
| Ожидаемое количество | `edit` | `dbo.LV_ReceiptItem` | `rci_ExpQuantity` (`numeric(19,6)`) | План |
| Количество заданий | `computed` / `readonly` | `dbo.LV_ReceiptItem` | `rci_TaskQuantity` (`numeric(19,6)`) | Сколько передано в задания |
| Полученное количество | `edit` / приёмка | `dbo.LV_ReceiptItem` | `rci_ActQuantity` (`numeric(19,6)`) | Факт приёмки |
| Количество в упаковочном листе (по документам) | `edit` | `dbo.LV_ReceiptItem` | `rci_DocumentQty` (`numeric(19,6)`) | Документное количество |
| Тип упаковки при приходе | `edit` (в ASN) / `readonly` (в приёмке) | `dbo.LV_ReceiptItem` | `rci_InputItemUnitID` (`int`) | См. `046` ниже |
| Принимаемый тип упаковок | `edit` (FK) | `dbo.LV_ReceiptItem` | `rci_ActItemUnitID` (`int`) | Единица фактической приёмки |
| Тип упаковки по документам | `edit` (FK) | `dbo.LV_ReceiptItem` | `rci_DocItemUnitID` (`int`) | Единица по документам |
| Ожидаемая ячейка приёмки | `edit` (FK) | `dbo.LV_ReceiptItem` | `rci_ExpectLocationID` (`int`) | План ячейки |
| Ячейка приёмки | `edit` (FK) | `dbo.LV_ReceiptItem` | `rci_LocationID` (`int`) | Факт ячейки |
| Номер SSCC | `edit` / автогенерация | `dbo.LV_ReceiptItem` | `rci_SSCC` (`varchar(26)`) | Код контейнера |
| Причина резервирования / блокировки, Цена, Дата факта | `edit` | `dbo.LV_ReceiptItem` | `rci_ReserveReasonID`, `rci_Price` (`numeric(18,6)`), `rci_ActualDate` | Фактические параметры строки |

### 2.3. «Приход – Управление». Вкладки (`046`)

| Вкладка / поле UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| Общие сведения → «Тип упаковки при приходе» | `readonly` | `dbo.LV_ReceiptItem` | `rci_InputItemUnitID` | В руководстве: *«без возможности коррекции»* |
| Общие сведения → «Количество» (при типе упаковки при приходе) | `edit` | `dbo.LV_ReceiptItem` | `rci_ActQuantity` | В руководстве: *«возможно корректировать»* |
| Общие сведения → «Принимаемый тип упаковки» | `edit` | `dbo.LV_ReceiptItem` | `rci_ActItemUnitID` | Смена принимаемой упаковки |
| Общие сведения → «Количество» (при принимаемом типе упаковки) | `computed` (`readonly`) | `dbo.LV_ReceiptItem` | `rci_ActQuantity` | В руководстве: *«автоматически пересчитывается»* |
| Вкладка «Краткий просмотр» | `readonly` | `dbo.LV_ReceiptItem` | `rci_InputItemUnitID`, `rci_ActQuantity` | Только просмотр типа и количества упаковок |
| Вкладка «Атрибуты (хранения)» | `readonly` | `dbo.LV_StockAttributesValues` | `sav_StockID`, `sav_attributeID`, `sav_Value` | Выводятся заданные атрибуты |
| Вкладка «Данные паллета» | `readonly` (кроме флага перезаписи веса) | `dbo.LV_StockContainer` | `stc_SSCC`, `stc_EntryDate`, `stc_GrossWeight`, `stc_NetWeight`, `stc_WeightUnitID`, `stc_WeightNotDerivedLED` | Отображение данных контейнера; флаг `stc_WeightNotDerivedLED` управляет перезаписью веса по умолчанию |
| Вкладка «Детальный просмотр» (дерево единиц хранения) | `action-only` (контекстное меню) | `dbo.LV_StockContainer`, `dbo.LV_StockPackType` | `spt_StockID`, `spt_ItemUnitID`, `spt_Quantity`, `spt_ParentID` | Операции: Разделить, Переместить с паллеты, Изменить иерархию/количество, Удалить, Сформировать/Разбить паллету |

---

## Глава 3. Группа меню «Задания»

### 3.1. Режим экранов

| Экран | Режим | Основные таблицы БД |
| --- | --- | --- |
| «Задания» (панель критериев поиска `083` и результаты) | `READ-ONLY` | `dbo.LV_Task`, `dbo.LV_ProgressStatus` |
| «Списки заданий – Поиск» | `READ-ONLY` | `dbo.LV_TaskList`, `dbo.LV_TaskSequence` |
| «Задания – Управление: № кода задания…» (`094`) | `EDITABLE` (ограниченно) | `dbo.LV_Task` |
| «Пре-Упаковка – Управление», «Выполняемые задания – Управление», справочники «Типы заданий», «Типы списков заданий», «Правила совместимости заданий» | `EDITABLE` | Проверить в `columns.csv` |

### 3.2. «Задания – Управление: № кода задания…» (`094`) и `LV_TaskList`

| Поле / элемент UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| Поля, выделенные серым цветом | `readonly` (`disabled`) | `dbo.LV_Task` | `tsk_CreateTime`, `tsk_ActualTime`, `tsk_ExpUserID`, `tsk_ActualUserID`, `tsk_StatusID` (`→ LV_ProgressStatus`) | В руководстве прямо указано: изменение в серых полях невозможно |
| Тип упаковки | `readonly` (`disabled`) | `dbo.LV_TaskPackType` | `tpt_ItemUnitID` | *«Невозможно изменить тип упаковки, можно изменить только количество для заданного типа упаковки»* (`094`) |
| Количество товара к отбору | `edit` | `dbo.LV_Task` | `tsk_Quantity` (`numeric(19,6)`) | Прямой ввод допустим; существование колонки — `VERIFIED`, семантика — `INFERRED` |
| Начальная ячейка отбора | `action-only` | `dbo.LV_Task` | `tsk_FromLocationID` | Меняется только кнопкой **«Заменить запас»** из окна выбора «Товарный запас» |
| Конечная ячейка | `readonly` / процесс | `dbo.LV_Task` | `tsk_ToLocationID` | Назначение задания |
| Заголовок списка заданий (`LV_TaskList`) | `readonly` в поиске / `edit` при создании | `dbo.LV_TaskList` | `tkl_ID` (PK), `tkl_Code`, `tkl_TransactionTypeID`, `tkl_StatusID`, `tkl_OrderTypeID`, `tkl_CreateDate`, `tkl_CompleteDate`, `tkl_CreateUserID`, `tkl_LogisticSiteID`, `tkl_PreviousListID`, `tkl_ReasonCode`, `tkl_OriginalReasonCode`, `tkl_Comments` | Списки заданий |

---

## Глава 4. Группа меню «Расход»

### 4.1. Режим экранов

| Экран | Режим | Основные таблицы БД |
| --- | --- | --- |
| «Расходные заказы – Поиск» (все вкладки) | `READ-ONLY` | `dbo.LV_Order`, `dbo.LV_OrderStatus`, `dbo.LV_OrderType` |
| «Расходные заказы – Управление» (создание / редактирование) | `EDITABLE` | `dbo.LV_Order`, `dbo.LV_OrderItem` |
| «Упаковки расходных заказов» (операции / распаковка) | `EDITABLE` / `action-only` | `dbo.LV_OrderShipItemStock`, `dbo.LV_StockContainer` |

### 4.2. «Расходные заказы – Управление» (`130`)

| Поле / вкладка UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| Код заказа | `auto/edit` | `dbo.LV_Order` | `ord_Code` | Автогенерация по настройке системы либо ручной ввод |
| Тип расходного заказа | `edit` (FK) | `dbo.LV_Order` | `ord_TypeID` | → `LV_OrderType` |
| Клиент | `edit` (FK) | `dbo.LV_Order` | `ord_CustomerID` | Выбор клиента |
| Статус | `edit` (FK) / процесс | `dbo.LV_Order` | `ord_StatusID` | → `LV_OrderStatus`. При создании присваивается «В ожидании» автоматически; менять статус на создании нецелесообразно (`130`) |
| Дата ввода / Ожидаемая дата отгрузки | `edit` | `dbo.LV_Order` | `ord_InputDate`, `ord_ExpShipDate` | Даты заказа |
| Количество строк | `computed` (`readonly`) | `dbo.LV_Order` | `ord_LineCount` | По строкам `LV_OrderItem` |
| Вкладка «Расходные партии» (при создании заказа) | `readonly` (пуста) | `dbo.LV_OrderShipment` | — | Заполняется только на последующих этапах обработки |
| Поля «Повторный заказ», «Сегмент расходного заказа» | `computed` / авто | `dbo.LV_Order` | Проверить в `columns.csv` | Относятся к повторным заказам, создаваемым автоматически при дефиците |
| Строки расходного заказа (таблица) | `edit` (таблица) | `dbo.LV_OrderItem` | `ori_ID` (PK), `ori_OrderID`, `ori_ProductID`, `ori_OrderLine`, `ori_ParentLineID`, `ori_SSCC`, `ori_GroupReference`, `ori_ItemUnitID`, `ori_Quantity` (`numeric(19,6)`), `ori_QuantitySU` (`numeric(19,6)`), `ori_SUItemUnitID`, `ori_CancelReasonID`, `ori_SCRuleID`, `ori_KitVariantID`, `ori_LogisticUnitID`, `ori_Priority` | Состав заказа |

---

## Глава 5. Пункт меню «Отгрузка»

### 5.1. Режим экранов и поля (`162`, `165`)

| Экран / поле UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| «Отгрузки – Поиск» | `READ-ONLY` | `dbo.LV_OrderShipment` | — | Поиск с кнопкой «Новый» |
| «Отгрузки – Управление» → «Код Отгрузки» | `auto/readonly` | `dbo.LV_OrderShipment` | `ost_Code` (`varchar(26)`) | Присваивается автоматически после нажатия «Сохранить» |
| «Отгрузки – Управление» → поля и прикрепление партий | `edit` / `action-only` | `dbo.LV_OrderShipment` | `ost_ID` (PK), `ost_StatusID` (`→ LV_OrderStatus`), `ost_OrderID`, `ost_GroupID`, `ost_ShipmentID`, `ost_OrderBatchID`, `ost_ExecuteDate`, `ost_ShipDate`, `ost_DeliveryDate`, `ost_CompleteDate`, `ost_PlanDeliveryDate`, `ost_LastProcessDate`, `ost_DispatchMethodID`, `ost_AgencyID`, `ost_AgencyZoneID`, `ost_AgencyServiceID`, `ost_LogisticSiteID`, `ost_Weight`, `ost_Volume`, `ost_ExportedStatusID`, `ost_DelayReasonID`, `ost_NoDeliveryReasonID` | Кнопка «Добавить» прикрепляет расходные партии |
| Строки отгрузки | `edit` / процесс | `dbo.LV_OrderShipItem` | `osi_ID` (PK), `osi_OrderShipmentID`, `osi_OrderItemID`, `osi_GroupItemID`, `osi_Quantity`, `osi_QuantitySU`, `osi_Volume`, `osi_Weight`, `osi_StatusID`, `osi_NoStockActionID`, `osi_LastProcessDate` | Детализация отгрузки |
| «Расход – Упаковки расходных заказов» | `READ-ONLY` | `dbo.LV_StockContainer`, `dbo.LV_OrderShipItemStock` | Проверить в `columns.csv` | Просмотр контейнеров и печать упаковочных листов |
| «Отгруженный запас» (`165`) | `READ-ONLY` | `dbo.LV_ShipStock` | Проверить в `columns.csv` | Только просмотр уже отгруженных партий и кодов отгрузок |

---

## Глава 6. Группа меню «Товарный запас»

### 6.1. Режим экранов

| Экран | Режим | Основные таблицы БД |
| --- | --- | --- |
| «Товарный запас – Поиск» (все 9 вкладок) | `READ-ONLY` | `dbo.LV_Stock`, `dbo.LV_StockContainer`, `dbo.LV_Location`, `dbo.LV_StockAttributesValues` |
| «Журнал склада» | `READ-ONLY` | `dbo.LV_Log`, `dbo.LV_LogStock`, `dbo.LV_LogStockContainer`, `dbo.LV_LogStockPackType`, `dbo.LV_LogStockAttrValue` |
| «Товарный запас – Управление» (`185`) | `EDITABLE` (точечно) | `dbo.LV_Stock` |
| «Единица хранения – Управление», «Списание», «Изменение упаковки/переупаковка», «Причина отбраковки», «Причина блокировки», «Серийный номер» | `EDITABLE` | `dbo.LV_StockContainer`, `dbo.LV_StockPackType`, `dbo.LV_StockReserveReason`, `LV_UnsuitabilityReason` |

### 6.2. «Товарный запас – Управление». Вкладка «Общие сведения» (`185`)

| Поле UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| Товар (код и название) | `readonly` | `dbo.LV_Stock` | `stk_ProductID` (`→ LV_Product`) | В руководстве прямо указано: *«информационное поле»* |
| Владелец товара, Номер SSCC, Ячейка | `readonly` | `dbo.LV_Stock` | `stk_DepositorID`, `stk_ContainerID` (`→ LV_StockContainer.stc_SSCC`), `stk_LocationID` (`→ LV_Location`) | Идентификаторы привязки запаса |
| Причины блокировки | `edit` (FK) | `dbo.LV_Stock` | `stk_ReserveReasonID` | → `LV_StockReserveReason` (`srr_Code`, `srr_Description`) |
| Причины отбраковки | `edit` (FK) | `dbo.LV_Stock` | `stk_UnsuitReasonID` | → `LV_UnsuitabilityReason` |
| Количество | `edit` | `dbo.LV_Stock` | `stk_CUQuantity` | Менять **синхронно** с «Доступное количество», затем «Внести изменение» |
| Доступное количество | `edit` | `dbo.LV_Stock` | `stk_CUQuantityFree` | Менять **синхронно** с «Количество» |
| «Журнал склада» (история операций) | `READ-ONLY` | `dbo.LV_Log`, `dbo.LV_LogStock`, `dbo.LV_LogStockContainer`, `dbo.LV_LogStockPackType`, `dbo.LV_LogStockAttrValue` | `log_DateTime`, `log_UserID`, `log_TransactionTypeID`, `lsk_ProductID`, `lsk_LocationID`, `lsk_FromStockID`, `lsk_ToStockID`, `lsk_CUQuantity`, `Lsc_SSCC`, `lsp_Quantity`, `lsa_Value` | В таблицах `LV_Log*` нет FK (лог-снимки транзакций); только чтение |

---

## Глава 7. Пункт меню «Инвентаризация»

### 7.1. Режим экранов и поля (`219`, `220`)

| Экран / поле UI | Режим | Таблица БД | Столбец БД | Примечание |
| --- | --- | --- | --- | --- |
| «Инвентаризация – Управление» → Код плана | `auto/edit` | `dbo.LV_CountPlan` | `cpn_code` (`varchar(10)`) | Автоподстановка или ручной ввод по настройке (`219`) |
| Статус (`0 - В ожидании`, `05`, `10`, `90 - Выполнен`, `99`) | `auto/edit` / процесс | `dbo.LV_CountPlan` | `cpn_StatusID` | `0` присваивается автоматически при создании, `90` — по завершении процесса. Справочник статуса подтвердить по FK (в выгрузке FK для `cpn_StatusID` нет) |
| Тип подсчета | `edit` (FK) | `dbo.LV_CountPlan` | `cpn_CountTypeID` → `sys_CountType.ctt_ID` | «Ячейка» / «Товар» (`219`) |
| Записанные атрибуты; Количество подсчетов; Описание; Блокировка ячейки; Складской комплекс | `edit` | `dbo.LV_CountPlan` | `cpn_CountAttrSetID` (`INFERRED`); `cpn_CountNumber`; `cpn_Description`; `cpn_CountLockTypeID` (`INFERRED`); `cpn_LogisticSiteID` → `COM_LogisticSite.los_ID` | Настройка правил подсчёта |
| Переключатели «Другие параметры» | `edit` (flags) | `dbo.LV_CountPlan` | `cpn_ContainerCountLED`, `cpn_DetailCountingLED`, `cpn_CountExtContLED`, `cpn_EmptyContainerCountLED`, `cpn_AlternateUnitLED`, `cpn_SNLED` + `cpn_SNCountNumber`, `cpn_TopPackTypeLED`, `cpn_ConvertToCULED`, `cpn_UnlockOnUpdateLED`, `cpn_UpdateByDifLED`, `cpn_UpdateNoDifLED`, `cpn_CopyFromStockLED` (`INFERRED` для части) | Соответствие имён — по `219`, полярность уточнить по живой форме |
| Индикаторы «Обновить товарный запас», «Серийные номера обновлены», «Экспортировать» | `readonly` (индикаторы) | `dbo.LV_CountPlan` | `cpn_StockUpdatedLED`, `cpn_SNUpdatedLED`, `cpn_ExportedLED` | Отображают факт выполненного действия (`219`: «отображает, что было произведено…») |
| Вкладка «Ячейка» (добавление ячеек/товаров, «Копировать запас в план») | `edit` / `action-only` | `dbo.LV_Count`, `dbo.LV_CountDetailStock` | `cnt_ID`, `cnt_CountPlanLocID`, `cnt_Number`, `cnt_CountSourceTypeID`, `cnt_DiscrepancyFoundLED`, `cnt_EmployeeID`, `cnt_CreateDate`; `cds_CountID`, `cds_LocationID`, `cds_ProductID`, `cds_DepositorID`, `cds_ContainerID`, `cds_CUItemUnitID`, `cds_CUQuantity`, `cds_UnsuitReasonID`, `cds_ReserveReasonID` | Копирование учётного остатка в план подсчёта |
| «План подсчетов» (просмотр скопированных данных) | `READ-ONLY` | `dbo.LV_CountDetailStock` | `cds_CUQuantity`, `cds_WeightQty`, `cds_VolumeQty`, `cds_LengthQty`, `cds_AreaQty` | Просмотр учётного снимка по подсчёту №1 |
| Расхождения / пересчёт | `READ-ONLY` (в отчётах) / расчёт | `dbo.LV_CountStockDif` | `csd_NewCountID`, `csd_OldCountID`, `csd_ProductID`, `csd_ItemUnitID`, `csd_OldQuantity`, `csd_NewQuantity`, `csd_QuantityDif`, `csd_CountPlanLocID` | Используется для сличительной ведомости и обновления остатков |
| Отчёты «Инвентаризационная опись», «Сличительная ведомость» | `READ-ONLY` | `LV_CountDetailStock`, `LV_CountStockDif` | — | Печатные отчёты |

---

## Чек-лист перед генерацией кода агентом

1. Не разрешать прямой `INSERT`/`UPDATE`/`DELETE` на экранах «… – Поиск», в таблицах `LV_Log*`, `LOG_*`, `LV_ShipStock`, отчётах и `V*`-представлениях.
2. Поля с пометкой `auto/edit`, `readonly`, `computed`, `conditional` и `action-only` реализовывать соответствующими состояниями (`disabled`/`readOnly`/вызов сервисного метода), а не обычными `<input>`.
3. Для всех строк, помеченных «Проверить в `columns.csv`», перед написанием SQL/ORM-маппинга выполнять проверку точных имён столбцов по `wms-web/docs/db/generated/columns.csv` и внешних ключей по `wms-web/docs/db/generated/foreign_keys.csv`.
4. Не реализовывать операции записи в `LV_MERIDIAN`, пока администратор не примет отдельное решение о записи (см. шапку файла).

---

## Источники, статус уверенности и открытые вопросы

### Подтверждено (`VERIFIED`)

- Трёхтипная классификация экранов (раздел 0) — по названиям и текстам разделов руководства (`005–021`, `046`, `094`, `107`, `162`, `185`, `193`, `219–220` и др.).
- Существование всех поименованных в таблицах колонок — по `columns.csv` на коммите `46c3367` (проверено автоматическим поиском каждой колонки).
- Ключевые связи (`LV_Product` ↔ `LV_ProductLang`, `LV_ItemPackTypeHierarchy` ↔ `LV_ItemUnit`, `LV_CountPlan` ↔ `LV_Count`/`LV_CountDetailStock`) — по `foreign_keys.csv` и `DATA-MAP-LV_MERIDIAN.md`.

### Выведено (`INFERRED`, сверить с живой формой)

- Семантика части флагов `LV_Product`/`LV_ProductLS`/`LV_CountPlan` (помечены в таблицах): `prd_KeepKitInvLED`, полярность `prd_AllocateQCStockLED`, `pls_ReplItemUnitID`, `pls_MinReplQty`, `pls_POLeadTime`, `ipt_StowageFactor`, `cpn_CountAttrSetID`, `cpn_CountLockTypeID`, `cpn_CopyFromStockLED`.

### `NEEDS HUMAN VERIFICATION`

- Вкладки «Скрипт проверки» (`016`), «Возвратные товары/тара» (`017`), «Формула» (`018`): поля в текстовом слое не перечислены (только скриншоты) — не выдумывать колонки.
- Справочные формы «Типы заданий»/«Типы списков заданий» (`111–112`): таблицы `LV_TaskType` в схеме нет — найти фактический словарь заданий в живой системе.
- «Пре - Упаковка - Управление» (`104`): детальные поля не разбирались в этой инструкции.
- Формы «Причина отбраковки» (`190`) и «Причина блокировки» (`191`): состав полей и таблицы словарей (`LV_StockReserveReason` подтверждён для блокировки; словарь отбраковки уточнить).
- Поля, видимые только на скриншотах любых разделов: имена брать со скриншота живой системы, режим — по разделу 0 (сомнение = read-only).