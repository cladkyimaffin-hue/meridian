# 01. Товар (глава 1)

Спецификация модуля «Товар» для `wms-web`. Источник полей: `docs/Руководство LV wms 2025/AGENT-EDITABLE-vs-DISPLAY.md`, раздел 1 (глава 1), и разделы руководства `005`–`018`. Статусы полей (`edit`, `create-only`, `computed`, `readonly`, `conditional`) взяты оттуда.

Полное соответствие «элемент UI → состояние фронтенда → поле API → таблица.колонка БД», найденные расхождения сохранения (E1–E8) и проверка данных 2026-12-23: [01-product-mapping.md](01-product-mapping.md).

## 1. Экраны

| Экран | Режим | Реализация |
|---|---|---|
| «Товар – Поиск» (4 вкладки) | read-only, фильтры не пишутся в базу | `ProductsScreen.tsx`, `GET /api/products` |
| «Товар – Управление» | editable по статусам полей | `ProductCardScreen.tsx`, `GET /api/products/{id}` |

Окна подбора («Владельцы товара – Поиск», «Поставщики – Поиск», «Единица – Поиск», «Товар – Поиск») открываются вкладками рабочей области.

## 2. Поля «Товар – Управление»

Статусы: `edit` — ввод, `FK` — выбор из справочника, `flag` — переключатель, `create-only` — только при создании, `readonly` — просмотр.

### Общие сведения (`011`)

| Поле | Статус | Таблица.колонка |
|---|---|---|
| Код | edit | `LV_Product.prd_PrimaryCode` |
| Альтернативный код | edit | `LV_Product.prd_SecondaryCode` |
| Описание | edit | `LV_ProductLang.prdl_Description` (`LanguageID=4`) |
| Краткое описание | edit | `LV_ProductLang.prdl_ShortDescription` |
| Тип товара | FK | `LV_Product.prd_ItemTypeID` → `SYS_ItemType` |
| Шаблон товара | create-only | `LV_Product.prd_TemplateID` → `LV_ProductTemplate` (select активен при создании, пишет POST; при UPDATE не пишется) |
| Товарный шаблон | flag | `LV_Product.prd_TemplateLED` (`INFERRED`) |
| Неактивный | flag | `prd_InactiveLED` |
| Контроль номеров партий | flag | `prd_LotControlledLED` |
| Контроль вариантов | flag | `prd_VariantControlledLED` |
| Авто код вариантов | flag | `prd_VarCodeGenerateLED` |
| Счетчик вариантов | readonly | `prd_VariantSeq` |
| Исключить из учтенного запаса | flag | `prd_NoAccountStockLED` |
| Упаковочный материал | flag | `prd_PackingMaterialLED` |
| Разрешить свободные атрибуты | flag | `prd_AllowFreeStockAttrLED` |
| Комплекты товаров (наборы) | flag | `prd_KeepKitInvLED` (`INFERRED`) |
| Не резервировать на контроль качества | flag | `prd_AllocateQCStockLED` (`VERIFIED 2026-12-25`: 1 = отмечен, без инверсии; на новой карточке отмечен по умолчанию) |
| Детальный уровень запаса | flag | `prd_UseWholeUnitLED` |
| Контроль по аналитическому представлению | flag | `prd_UseExtInvLED` |
| Возвращаемый | flag | `prd_BondLED` (`INFERRED`) |
| Владельцы товара | таблица | `LV_ProductDepositor.pdp_ProductID`, `pdp_DepositorID`, `pdp_DomainID` |

### Дополнительно (`012`)

| Поле | Статус | Таблица.колонка |
|---|---|---|
| Сохранять задания отбора в SU | flag | `prd_KeepPickTasksInSULED` |
| Размещать с учетом FIFO | flag | `prd_PutByFIFOLED` |
| Размещать в зону ячеек отбора | flag | `prd_TryPutInPickingSectorLED` |
| Игнорировать альтернативные единицы | flag | `prd_MergeDifAltQtyLED` |
| Складской комплекс | FK | `LV_ProductLS.pls_LogisticSiteID` |
| Отслеживание серийного номера | flag | `pls_SNLED` |
| SN по верхнему типу упаковки | flag | `pls_TopQtySNLED` (`INFERRED`) |
| Track SN by SSCC | flag | `pls_SNPerSSCCLED` |
| Резервный запас | edit | `pls_SafetyStock` |
| Процент блокирования | edit | `pls_RetentionPercentage` |
| Цена единицы отгрузки | edit | `pls_SUValue` |
| Период пересмотра повторных заказов | edit | `pls_ReorderReviewPeriod` |
| Ожидаемое время поступления прихода | edit | `pls_POLeadTime` (`INFERRED`) |
| Единица пополнения | FK | `pls_ReplItemUnitID` (`INFERRED`) |
| Мин. количество пополнения | edit | `pls_MinReplQty` (`INFERRED`) |
| Подразделение | FK | `pls_DefaultLUID` → `COM_LogisticUnit.lou_ID` (`VERIFIED 2026-12-28`; колонка оригинала «Подразделение», прежнее название «Единица по умолчанию» — то же поле) |
| Причина блокировки прихода | FK | `LV_Product.prd_ReceiptReserveReasonID` → `LV_StockReserveReason.srr_ID` (`VERIFIED 2026-12-28`) |
| Количество на этикетку отгрузки | edit | `LV_Product.prd_QtyPerOrderLabel` numeric(18,3) (`VERIFIED 2026-12-28`) |
| Приоритет типов ячеек | таблица | `LV_ProductStoreSys`: `pss_StorageSystemID` → `LV_StorageSystems.sts_ID`, `pss_Priority` — редактируемая колонка «Приоритеты» (int NULL; `VERIFIED 2026-12-28`) |
| Значения атрибутов для блокировки товарного запаса | таблица | `LV_ProdStockAttrValRetain`: `psr_AttributeID` → `LV_StockAttributes.sat_ID`, `psr_Code` varchar(10), `psr_Value` varchar(64) (`VERIFIED 2026-12-28`) |

Реализовано 2026-12-28: все объекты вкладки «Дополнительно» как в оригинале 012 — select «Причина блокировки прихода», поле «Количество на этикетку отгрузки», таблицы «Приоритет типов ячеек» (с колонкой «Приоритеты») и «Значения атрибутов для блокировки товарного запаса», колонка «Подразделение» в «Складских комплексах». Гриды как в оригинале: первые две таблицы — рамки-группы рядом, «Складские комплексы» — рамка ниже во всю ширину; добавление строк через `*`-строку внизу грида (без кнопок), удаление — маркер строки + Delete; PUT карточки добавляет/удаляет строки `LV_ProductLS` со стражами остатков и документов. Новая карточка префиллит «Складские комплексы» строкой на каждый комплекс с подразделением по умолчанию (`COM_LogisticSite.los_WMSLogisticUnitID`). Маппинг — [01-product-mapping.md](01-product-mapping.md) §2. Запись в новые таблицы — решением 2026-12-28 (`docs/DECISIONS.md`).

### Единицы измерения (`013`)

Реализовано 2026-12-24: таблица единиц (`LV_ItemUnit`), дерево иерархии упаковки (`LV_ItemPackTypeHierarchy`, поле `parent_id`/`parent_quantity` в `units[]`) и форма «Единицы измерения - Управление» с тремя вкладками (013): Общие сведения / Дополнительно / Параметры типа упаковки. Тулбар вкладки: Новый / Изменить / Удалить; двойной щелчок по строке или элементу дерева открывает форму. Маппинг полей формы — [01-product-mapping.md](01-product-mapping.md) §3. Справочник единиц `LV_Unit` («Единица - Поиск/Управление», 020/021) — отдельный модуль [02-unit.md](02-unit.md), в карточку не входит.

### Атрибуты (`014`)

| Поле | Статус | Таблица.колонка |
|---|---|---|
| Атрибут, значение | edit | `LV_ProductAttributesValues.pav_attributeID`, `pav_Value` |
| Приоритеты | conditional | `pav_Order` — только при нескольких значениях одного атрибута |
| Требуется для хранения | flag | `pav_RequiredForStorageLed` |
| Не использовать при размещении | flag | `pav_NotForPuttingLED` |
| Атрибуты хранения | таблица | `LV_ProductStockAttributes.psa_*` |

### Штрихкоды (`015`)

`LV_ProductBarcode`: `pbc_String`, `pbc_BarcodeTypeID` → `LV_BarcodeType`, `pbc_ItemUnitID` → `LV_ItemUnit`, `pbc_Multiplier`, `pbc_Memo`, `pbc_UseInContLabelLED`. Все поля — edit.

### Скрипт проверки (`016`), Возвратные товары/тара (`017`), Формула (`018`)

Поля в руководстве не описаны. Связь `prd_Validation`, `prd_UseLocalValidationLED`, `prd_LotFormula`, `prd_LotSeq`, `prd_LotLastSeqRefVal` — `INFERRED`. «Счетчик» (`prd_LotSeq`) — readonly (системный счётчик последнего значения, 018); остальные поля активны. Таблицы «Возвратные товары/тара» и «Заменители» — просмотр, TODO до сверки с живой формой.

## 3. API

| Метод | Путь | Статус |
|---|---|---|
| GET | `/api/products` | фильтры и таблица результатов |
| GET | `/api/products/dictionaries` | справочники, в том числе `barcode_types`, `unit_use_levels`, `geometries`, `length_units`/`volume_units`/`weight_units` |
| GET | `/api/products/{id}` | карточка |
| POST | `/api/products` | 201, товар создан (тело — `ProductCreateRequest`) |
| PUT | `/api/products/{id}` | 200, карточка сохранена |
| DELETE | `/api/products/{id}` | 204; 409, если на товар ссылаются остатки/документы |
| GET | `/api/products/{id}/units/{itu_id}` | карточка единицы товара (013) |
| POST | `/api/products/{id}/units` | 201, единица создана (тело — `ProductUnitSaveRequest`) |
| PUT | `/api/products/{id}/units/{itu_id}` | 200, единица сохранена |
| DELETE | `/api/products/{id}/units/{itu_id}` | 204; 409, если единица в использовании |

Тело сохранения — `ProductSaveRequest`: поля со статусом edit, список владельцев и строки таблиц (`ls_rows`, `attributes`, `stock_attributes`, `barcodes`).

Сохранение идёт **одной транзакцией** отдельной учётной записью `MSSQL_WRITE_USER` (`wms_web_rw`):

1. `UPDATE dbo.LV_Product` — 24 поля и `prd_LastUpdateTime` (`prd_TemplateID` не пишется — create-only по 011, E8); проверка повтора `prd_PrimaryCode` (409) и взаимоисключения `psa_UseInInvLED`/`psa_UseInInvExtLED` (409, запрет 014).
2. `UPDATE dbo.LV_ProductLang` для языка 4; если строки нет — `INSERT`.
3. `LV_ProductDepositor`, `LV_ProductAttributesValues`, `LV_ProductStockAttributes`, `LV_ProductBarcode` — по строкам: `UPDATE` по id, `INSERT` для новых, `DELETE` для убранных.
4. `UPDATE dbo.LV_ProductLS` — по id строки складского комплекса.
5. `pav_Order` пишется только когда у атрибута больше одного значения, иначе `NULL`.
6. `commit`; при любой ошибке — `rollback` и ответ 500.

Ответ — обновлённая карточка (`ProductDetailResponse`). Нет товара — 404, нет права `update` на форму `Product` — 403, нет учётной записи для записи — 503. Владелец с id 0 и процент блокирования вне `numeric(6,3)` отклоняются схемой (422). Расхождения аудита E1–E8 исправлены 2026-12-24 (см. [01-product-mapping.md](01-product-mapping.md) §11).

### Создание (`POST /api/products`, решение 2026-12-24)

Тело — `ProductCreateRequest` (= `ProductSaveRequest` + обязательный `primary_code` + `template_id` create-only + `allocate_qc_stock` по умолчанию `true`, как в оригинальном клиенте и во всех строках базы, VERIFIED 2026-12-25). Право `insert` на форму `Product`. Одной транзакцией:

1. Проверка повтора `prd_PrimaryCode` — 409; запрет 014 (`use_in_inv`+`use_in_extra_inv`) — 409; выбранный шаблон должен существовать в `LV_ProductTemplate` — иначе 409.
2. `INSERT LV_Product`: `prd_ID = MAX+1` (`UPDLOCK, HOLDLOCK`), 24 поля edit, `prd_TemplateID` из `template_id` (NULL, если не выбран; create-only 011 — при UPDATE не пишется), `prd_DomainID = 0` (как у 15423 из 15476 товаров, VERIFIED 2026-12-24), `prd_LastUpdateTime = GETDATE()`.
3. `INSERT LV_ProductLang` (язык 4), владельцы (дубли схлопываются), по одной строке `LV_ProductLS` на каждый `COM_LogisticSite` (флаги серийников 0); `ls_rows` из тела игнорируются.
4. Атрибуты (`pav_Order` по правилу >1 значения), атрибуты хранения, штрихкоды — `INSERT` по строкам тела.
5. Единицы измерения создаются отдельно — `POST /api/products/{id}/units` (013, см. ниже).

Ответ 201 — карточка (`ProductDetailResponse`). Пустой код — 422, повтор кода — 409, нет права — 403, нет учётки записи — 503. В UI: кнопка «Новый» открывает вкладку «Товар - Управление : новый», «Сохранить» создаёт товар и продолжает редактирование уже созданной карточки. На новой карточке select «Шаблон товара» активен (список `LV_ProductTemplate.ptn_Description` по алфавиту, как в оригинале, 15 строк, VERIFIED 2026-12-25), «Не резервировать товар на контроль качества» отмечен по умолчанию; после создания select блокируется (create-only). Копирование полей из товара-шаблона (`ptn_ProductID`) не реализовано: все 15 `ptn_ProductID` ссылаются на отсутствующие в копии товары (VERIFIED 2026-12-25).

### Удаление (`DELETE /api/products/{id}`, решение 2026-12-24)

Право `delete` на форму `Product`. Товар блокируется (`UPDLOCK, ROWLOCK`), затем страж ссылок по белому списку FK из `docs/db/generated/foreign_keys.csv`: 72 проверки таблиц, ссылающихся на `prd_ID`, и 89 — на единицы товара (`itu_ID`). Любая ссылка (остатки, документы, настройки склада) — 409, ничего не удаляется. Иначе одной транзакцией удаляются: 7 таблиц карточки (`LV_ProductBarcode`, `LV_ProductLS`, `LV_ProductAttributesValues`, `LV_ProductStockAttributes`, `LV_ProductDepositor`, `LV_ProductLang` + сам товар), 5 таблиц единиц (`LV_ItemPackTypeHierarchy`, `LV_ItemPackType`, `LV_ItemUnitPacking`, `LV_ItemUnitConversion`, `LV_ItemUnit`) и `LV_Product`. Права на 5 таблиц единиц выданы `wms_web_rw` через `sa` 2026-12-24 (выбор администратора «Расширить права на единицы»). Ответ 204; нет товара — 404, id < 1 — 422. В UI удаление доступно из карточки и из тулбара «Товар - Поиск» (кнопка «Удалить» по выбранной строке), с подтверждением.

### Единицы товара (`/api/products/{id}/units`, решение 2026-12-24)

Форма «Единицы измерения - Управление» (013). Тело — `ProductUnitSaveRequest`: поля единицы верхнего уровня (`unit_id`, `use_level_id`, флаги) + `pack_type` + `hierarchy[]`. Запись — одной транзакцией под `MSSQL_WRITE_USER`; права `insert`/`update`/`delete` формы `Product`.

- **Минимальная единица** (`itu_ConsumerUnitLED`): первая единица товара становится минимальной автоматически; установка флага снимает его с других единиц товара в той же транзакции; снять последний минимальный флаг или удалить минимальную единицу при наличии других — 409. Удаление последней единицы товара допустимо.
- **Дубль**: одна и та же `LV_Unit` у товара дважды — 409 «Такая единица у товара уже есть».
- **Способ использования** (`itu_UseLevelID`, справочник `LV_ItemUnitUseLevel`): при «Иерархии типов упаковки» (1) флаг «Держать на складе» (`itu_AlternateStockUnitLED`) гасится.
- **Иерархия** (`LV_ItemPackTypeHierarchy`): дочерняя единица — того же товара, не сама себя, без повторов, без циклов (проверка подъёмом по родителям), у дочерней единицы один родитель; количество > 0. Строки иерархии единицы при сохранении заменяются целиком.
- **Тип упаковки** (`LV_ItemPackType`): строка есть у каждой единицы (upsert); SSCC и коэффициент укладки пишутся только при «Единице хранения» (`ipt_ContainerLED`).
- **Ввести на единицу** (`itu_RecordPerUnitLED`) и **Тип складской операции** (`itu_RecordInTransTypeID` → `LV_TransactionType`, 2026-12-28): select активен только при флаге, без флага тип гасится и пишется NULL; неизвестный тип — 409. Словарь `dictionaries.transaction_types` — `LV_TransactionType` с `trt_OperationLED = 1` (19 операций), подписи `LV_Messages.msg_Greek` (язык 4) по `trt_MessageCode`; смысл фильтра — INFERRED, NEEDS HUMAN VERIFICATION.
- **Преобразование единиц** (`LV_ItemUnitConversion`, грид вкладки товара, 2026-12-28): `unit_conversion_rows[]` в POST/PUT карточки. Единица преобразования — единица этого товара, базовая — любая из справочника (в *-строке предзаполняется минимальной единицей товара); чужая единица, self-пара, дубль пары, отсутствие базовой в справочнике — 409; фактор `iuc_Conversion` numeric(18,6) > 0. Синхронизация UPDATE/INSERT/DELETE в транзакции карточки; обратные поля не заполняются.
- **Удаление**: удаляются иерархия (в обе стороны), тип упаковки, `LV_ItemUnitPacking`, преобразования единиц (`LV_ItemUnitConversion`, в обе стороны), сама единица. Перед удалением — страж по 93 FK-ссылкам на `LV_ItemUnit` (89 общих + штрихкоды и 3 колонки `LV_ProductLS`; выверено по `foreign_keys.csv`): любая ссылка — 409, ничего не удаляется.
- Ошибки: 404 товар/единица не найдены; 409 правила выше или ссылки; 422 границы схем (лимиты `numeric(18,3)`, габариты `numeric(19,6)`, количество `numeric(18,6)`); 503 нет учётки записи.

В UI (с 2026-12-28 как в оригинале 012/013): вкладка «Единицы измерения» — тулбар Новый / Изменить / Удалить на градиентной полосе, дерево иерархии во всю высоту слева (строится из `parent_id` в `units[]`), грид с линованными пустыми строками, ниже синяя полоса «Преобразование единиц» с *-строкой и маркер-колонкой (Delete удаляет); двойной щелчок открывает форму. Окно 013: узкое окно как в оригинале, toolbar Сохранить/Сброс/Помощь/Выход + ▾-меню выхода и стрелки навигации по единицам товара, рамка «Ввести на единицу», рамка признаков справа, «Единица хранения» во всю ширину (SSCC и коэффициент укладки в ряд), синяя полоса иерархии (пустая без выбранной единицы) и грид иерархии *-строкой. С 2026-12-29 окно открывается по «Новый» сразу и на несохранённом товаре: сохранение единицы сначала создаёт товар, затем единицу (поведение оригинала для несохранённого товара UNKNOWN, наше — INFERRED); после создания товара в той же сессии reload карточки идёт по созданному id (иначе грид единиц не обновлялся). С 2026-12-30 выбор единицы в 013 автоподставляет способ использования = 1 «Иерархия типов упаковки», признак «Единица хранения» и номер SSCC из `LV_StandardPackType` выбранной единицы (нет кода — признак снимается; VERIFIED по данным: BOX SSCC 2, PCS NULL); синяя полоса показывает «Иерархия типов упаковки - <описание единицы>»; двойной щелчок по select «Единица» открывает карточку 021 вкладкой (INFERRED).

## 4. Открытые вопросы (NEEDS HUMAN VERIFICATION)

1. Запись напрямую в `LV_*` разрешена 2026-12-23 для тестовой базы (см. `DECISIONS.md`); хранимой процедуры вендора для товара нет. Закрыто.
2. «Товарный шаблон» — это `prd_TemplateLED`?
3. Полярность `prd_AllocateQCStockLED` — закрыто 2026-12-25: 1 = «не резервировать», чекбокс отмечен, без инверсии. Источники: скриншот оригинального клиента (новая карточка — отмечен), все 15476 товаров базы имеют 1, default constraint в БД нет (отметка задаётся клиентом), Playwright — снятая отметка сохраняется и читается обратно.
4. «Подразделение» и «Приоритеты типов ячеек» вкладки «Дополнительно» — закрыто 2026-12-28: «Подразделение» = `LV_ProductLS.pls_DefaultLUID` → `COM_LogisticUnit` (колонка есть, прежнее утверждение об отсутствии было ошибкой); «Приоритет типов ячеек» = `LV_ProductStoreSys`, «Значения атрибутов для блокировки товарного запаса» = `LV_ProdStockAttrValRetain`. Реализовано в UI, маппинг — [01-product-mapping.md](01-product-mapping.md) §2.
5. «Условие» для `pav_Order`: поле отключено, когда у атрибута одно значение; сервер в этом случае пишет `NULL`. Закрыто.
6. Связь полей вкладок «Скрипт проверки» и «Формула» со столбцами — `INFERRED`.
