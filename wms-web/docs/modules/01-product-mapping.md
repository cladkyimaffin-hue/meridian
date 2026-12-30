# 01. Товар — полное соответствие фронтенд ↔ backend ↔ БД

Дата: 2026-12-23, ред. 2026-12-28 (вкладка «Дополнительно» как в оригинале 012: причина блокировки прихода, количество на этикетку, приоритет типов ячеек с колонкой «Приоритеты», значения атрибутов блокировки, подразделение; гриды в рамках рядом, добавление через `*`-строку, удаление через маркер + Delete, LS INSERT/DELETE при PUT; до этого ред. 2026-12-25 — шаблон товара при создании, полярность и default QC-флага; ред. 2026-12-24 — расхождения E1–E8, §11). Источники: руководство LV wms 2025, глава 1 (`010`–`018`), `AGENT-EDITABLE-vs-DISPLAY.md` §1, схема `docs/db/generated/` (выгрузка 2026-12-21), код `ProductCardScreen.tsx`, `api.ts`, `app/api/v1/products.py`, `app/schemas/products.py`, `app/repositories/products_repo.py`. Данные проверены запросами только на чтение к `LV_MERIDIAN` 2026-12-23.

Цепочка каждого элемента: **элемент UI → состояние фронтенда → поле API → таблица.колонка БД**. Чтение карточки — `GET /api/products/{id}` (`get_product_detail`, products_repo.py:781). Запись — `PUT /api/products/{id}` (`save_product`, products_repo.py:1129), одна транзакция учётной записью `MSSQL_WRITE_USER` (решение 2026-12-23). Фронтенд собирает тело в `payloadFrom` (ProductCardScreen.tsx:190).

Статусы: `VERIFIED` — колонка есть в columns.csv, поведение сверено с руководством; `INFERRED` — соответствие по имени/косвенным признакам. Все перечисленные ниже колонки **существуют в схеме** (сверено по columns.csv 2026-12-23), если не сказано иное.

## 1. Вкладка «Общие сведения» (руководство 011)

| Элемент UI | Состояние (general.*) | Поле API GET / PUT | БД | Запись PUT | Примечание |
|---|---|---|---|---|---|
| Код (input) | `primary_code` | `primary_code` | `LV_Product.prd_PrimaryCode` varchar(40) | UPDATE | Проверка повтора кода → 409 |
| Альтернативный код (input) | `secondary_code` | `secondary_code` | `LV_Product.prd_SecondaryCode` varchar(50) | UPDATE | |
| Шаблон товара (select; активен при создании, disabled у существующей карточки) | `template_id` | GET; POST `template_id` (create-only, `ProductCreateRequest`) | `LV_Product.prd_TemplateID` → `LV_ProductTemplate.ptn_ID` | INSERT при создании (с 2026-12-25, проверка существования шаблона → 409); при UPDATE не пишется — create-only по 011 (E8) | FK есть; список — `ptn_Description` по алфавиту (`ORDER BY ptn_Description, ptn_ID`), 15 строк, совпадает с оригиналом (VERIFIED 2026-12-25); копирование полей из товара-шаблона не реализовано — все `ptn_ProductID` ссылаются на отсутствующие товары |
| Описание (input) | `description` | `description` | `LV_ProductLang.prdl_Description` nvarchar(256), язык 4 | UPDATE, при отсутствии строки INSERT | В оригинале — дочерняя форма по языкам; у нас только язык 4 |
| Краткое описание (input) | `short_description` | `short_description` | `LV_ProductLang.prdl_ShortDescription` nvarchar(50), язык 4 | то же | |
| Товарный шаблон (checkbox) | `template_flag` | `template_flag` | `LV_Product.prd_TemplateLED` | UPDATE (с 2026-12-24, E1) | semantics INFERRED |
| Товарный шаблон (input, readonly) | `product_template` | только GET | `LV_ProductTemplate.ptn_Description` по `ptn_ProductID = prd_ID` (OUTER APPLY TOP 1) | — | имя шаблона, привязанного к товару |
| Тип товара (select) | `item_type_id` | `item_type_id` | `LV_Product.prd_ItemTypeID` → `SYS_ItemType.itt_ID` | UPDATE | подписи: `LV_Messages.msg_Greek` по `itt_MessageCode`, язык 4; в БД 4 типа (в руководстве 3) |
| Детальный уровень запаса (checkbox) | `use_whole_unit` | `use_whole_unit` | `LV_Product.prd_UseWholeUnitLED` | UPDATE | в 011 «Только детальное представление» |
| Контроль по аналитическому представлению (checkbox) | `use_ext_inv` | `use_ext_inv` | `LV_Product.prd_UseExtInvLED` | UPDATE | |
| Не резервировать товар на контроль качества (checkbox) | `allocate_qc_stock` | `allocate_qc_stock` | `LV_Product.prd_AllocateQCStockLED` | UPDATE; при создании default `true` | полярность VERIFIED 2026-12-25: 1 = отмечен, без инверсии (скриншот оригинала, все 15476 строк = 1, default constraint в БД нет — отметку задаёт клиент; Playwright: снятая отметка сохраняется и читается обратно) |
| Комплекты товаров (наборы) (checkbox) | `keep_kit_inv` | `keep_kit_inv` | `LV_Product.prd_KeepKitInvLED` | UPDATE | INFERRED |
| Исключить из учтенного запаса (checkbox) | `no_account_stock` | `no_account_stock` | `LV_Product.prd_NoAccountStockLED` | UPDATE | |
| Упаковочный материал (checkbox) | `packing_material` | `packing_material` | `LV_Product.prd_PackingMaterialLED` | UPDATE | |
| Неактивный (checkbox) | `inactive` | `inactive` | `LV_Product.prd_InactiveLED` | UPDATE | |
| Возвращаемый (checkbox) | `bond` | `bond` | `LV_Product.prd_BondLED` | UPDATE | INFERRED |
| Разрешить свободные атрибуты (checkbox) | `allow_free_stock_attr` | `allow_free_stock_attr` | `LV_Product.prd_AllowFreeStockAttrLED` | UPDATE | |
| Контроль номеров партий (checkbox) | `lot_controlled` | `lot_controlled` | `LV_Product.prd_LotControlledLED` | UPDATE | |
| Контроль вариантов (checkbox) | `variant_controlled` | `variant_controlled` | `LV_Product.prd_VariantControlledLED` | UPDATE | |
| Автоматически генерировать код вариантов (checkbox) | `var_code_generate` | `var_code_generate` | `LV_Product.prd_VarCodeGenerateLED` | UPDATE | |
| Счетчик вариантов (input, readonly) | `variant_seq` | только GET | `LV_Product.prd_VariantSeq` | — | 011: «Возможен только просмотр» — верно |
| Таблица «Владельцы товара» (select + добавить/удалить) | `owners[].depositor_id` | `owners: list[int]` (каждый ≥ 1) | `LV_ProductDepositor.pdp_ProductID`, `pdp_DepositorID` → `LV_Depositor.dep_ID`, `pdp_DomainID` | DELETE убранных + INSERT новых (поля не меняются) | id строки в GET = `dep_ID`; выбор «—» не отправляется (E5 исправлен 2026-12-24) |

Служебное при записи: `prd_LastUpdateTime = GETDATE()`; `pdp_DomainID` берётся из `LV_Product.prd_DomainID`.

## 2. Вкладка «Дополнительно» (руководство 012)

Флаги «Общие настройки товара» (состояние `extra.*`, UPDATE `LV_Product`):

| Элемент UI | Поле API | БД |
|---|---|---|
| Сохранять задания отбора в единицах отгрузки (SU) | `keep_pick_tasks_in_su` | `prd_KeepPickTasksInSULED` |
| Размещать с учетом FIFO | `put_by_fifo` | `prd_PutByFIFOLED` |
| Размещать в зону ячеек отбора | `try_put_in_picking_sector` | `prd_TryPutInPickingSectorLED` |
| Игнорировать альтернативные единицы при слиянии запаса | `merge_dif_alt_qty` | `prd_MergeDifAltQtyLED` |

Поля над флагами (реализовано 2026-12-28, VERIFIED пробами БД и Playwright):

| Элемент UI | Поле API | БД |
|---|---|---|
| Причина блокировки прихода (select) | `receipt_reserve_reason_id` | `LV_Product.prd_ReceiptReserveReasonID` → `LV_StockReserveReason.srr_ID`; справочник `dictionaries.reserve_reasons` (4 строки: 01 ОТК, 02 Образцы, 03 ОТК брак, 04 Ошибка запаса); «—» = NULL |
| Количество на этикетку отгрузки (number) | `qty_per_order_label` | `LV_Product.prd_QtyPerOrderLabel` numeric(18,3), ≥ 0; пусто = NULL |

Таблица «Складские комплексы» — строки `LV_ProductLS` (`ls_rows[]`; с 2026-12-28 PUT выполняет INSERT/UPDATE/DELETE: `id > 0` из БД — UPDATE по `pls_ID` + `pls_ProductID`, новая строка (`id = null`) с выбранным комплексом — INSERT, отсутствующие в payload строки — DELETE со стражами: остатки `LV_Stock.stk_ProductID`, документы `LV_OrderItem`→`LV_Order.ord_LogisticSiteID` и `LV_ReceiptItem`→`LV_Receipt.rct_LogisticSiteID` этого комплекса → 409; строки без комплекса пропускаются; дубль комплекса в payload → 409 «Складской комплекс уже указан в другой строке»; при POST создаются по одной на комплекс из `ls_rows[].logistic_site_id`):

| Колонка UI | Состояние (ls_rows[].*) | Поле API PUT | БД | Примечание |
|---|---|---|---|---|
| Складской комплекс (select) | `logistic_site_id` | `logistic_site_id` | `pls_LogisticSiteID` → `COM_LogisticSite.los_ID` | UPDATE (с 2026-12-24, E2); в БД 1 комплекс (los_ID=2) |
| Подразделение (select) | `default_lu_id` | `default_lu_id` | `pls_DefaultLUID` → `COM_LogisticUnit.lou_ID` | реализовано 2026-12-28; в оригинале 012 колонка «Подразделение» (прежнее название «Единица по умолчанию» — то же поле); справочник `dictionaries.logistic_units` с `site_id`, список фильтруется по комплексу строки; предзаполнение новой карточки — `COM_LogisticSite.los_WMSLogisticUnitID` (`dictionaries.logistic_sites[].default_lu_id`); страж: подразделение должно принадлежать выбранному комплексу |
| Отслеживание Сер. Номера (checkbox) | `track_serial` | `track_serial` | `pls_SNLED` | |
| SN по верхнему типу упаковки (checkbox) | `sn_top_pack` | `sn_top_pack` | `pls_TopQtySNLED` | в 012 «Количество Серийных номеров по верхнему типу упаковки» |
| Track SN by SSCC (checkbox) | `sn_per_sscc` | `sn_per_sscc` | `pls_SNPerSSCCLED` | |
| Резервный запас (number) | `safety_stock` | `safety_stock` | `pls_SafetyStock` numeric(18,6) | |
| Процент блокирования (number) | `retention_percent` | `retention_percent` | `pls_RetentionPercentage` numeric(6,3) | границы ±999.999 в схеме и UI (E7 исправлен 2026-12-24) |
| Цена единицы отгрузки (number) | `ship_price` | `ship_price` | `pls_SUValue` numeric(18,3) | |
| Период пересмотра повторных заказов (number) | `reorder_review_period` | `reorder_review_period` | `pls_ReorderReviewPeriod` int (дни) | не `pls_CountPeriod` |
| Ожидаемое время поступления прихода (number) | `po_lead_time` | `po_lead_time` | `pls_POLeadTime` int | |
| Единица пополнения (select) | `replenishment_unit_id` | `replenishment_unit_id` | `pls_ReplItemUnitID` → `LV_ItemUnit.itu_ID` | список — единицы этого товара (`detail.units`) |
| Мин. количество пополнения (number) | `replenishment_qty` | `replenishment_qty` | `pls_MinReplQty` numeric(18,6) | |

Таблица «Приоритет типов ячеек» (реализовано 2026-12-28) — строки `LV_ProductStoreSys` (`store_sys_rows[]`, INSERT/UPDATE/DELETE по `pss_ID` + `pss_ProductID`):

| Колонка UI | Состояние (store_sys_rows[].*) | Поле API | БД | Примечание |
|---|---|---|---|---|
| Тип ячейки (select) | `storage_system_id` | `storage_system_id` | `pss_StorageSystemID` → `LV_StorageSystems.sts_ID` | справочник `dictionaries.storage_systems` (9 типов: ST Стелаж, SHELF Полка, IN Ячейки приемки, BUF Буфер, OTK, OUT Ячейки отгрузки, CONT Контроль и упаковка, EXP Хранение собранных заказов, VIRT Служебные ячейки) |
| Приоритеты (number) | `priority` | `priority` | `pss_Priority` int NULL без default (VERIFIED пробами 2026-12-28) | редактируемая колонка как в оригинале 012 (не порядок строк); пусто = NULL; GET сортирует по `pss_Priority, pss_ID` |

Таблица «Значения атрибутов для блокировки товарного запаса» (реализовано 2026-12-28) — строки `LV_ProdStockAttrValRetain` (`retain_rows[]`, INSERT/UPDATE/DELETE по `psr_ID` + `psr_ProductID`):

| Колонка UI | Состояние (retain_rows[].*) | Поле API | БД | Примечание |
|---|---|---|---|---|
| Атрибут (select) | `attribute_id` | `attribute_id` | `psr_AttributeID` → `LV_StockAttributes.sat_ID` | справочник `dictionaries.stock_attributes` (3 строки: SA01 Приход, SA02 Дата приемки, SA03 Партия); подписи — `LV_AttributeLabel` (язык 4) |
| Код (input) | `code` | `code` | `psr_Code` varchar(10) | |
| Значение (input) | `value` | `value` | `psr_Value` varchar(64) | |

Новая карточка: таблица «Складские комплексы» префиллится строкой на каждый комплекс из `dictionaries.logistic_sites` с подразделением по умолчанию (`los_WMSLogisticUnitID`); остальные таблицы пусты. Запись в `LV_ProductStoreSys`/`LV_ProdStockAttrValRetain` разрешена решением 2026-12-28 (`docs/DECISIONS.md`); при удалении товара строки этих таблиц удаляются вместе с карточкой (из стражей удаления исключены как собственные таблицы карточки). INSERT/DELETE строк `LV_ProductLS` при PUT — та же таблица карточки, покрыто тем же решением 2026-12-28 (отмечено в `JOURNAL.md` 2026-12-28).

Механика трёх гридов вкладки (с 2026-12-28, как в оригинале 012): «Приоритет типов ячеек» и «Значения атрибутов для блокировки товарного запаса» — рамки-группы (`fieldset.pc-group`) рядом (левая уже, правая шире), «Складские комплексы» — рамка ниже во всю ширину. Добавление строки — только через `*`-строку внизу грида (первое изменение значения материализует строку, фокус ввода сохраняется); кнопок «Добавить…» и колонок с `×` нет, текста «Нет записей» нет. Первая колонка — маркер: `▶` у выбранной строки (клик по строке/маркеру выбирает), `*` у строки добавления; Delete на маркере удаляет строку (для LS — DELETE при сохранении со стражами). В `*`-строке LS активен только выбор комплекса (остальные контролы disabled до выбора), подразделение подставляется из `default_lu_id` комплекса.

## 3. Вкладка «Единицы измерения» (руководство 012/013) — CRUD (2026-12-24), вид как в оригинале (2026-12-28), окно 013 сразу на новом товаре (2026-12-29)

Таблица единиц (`units[]` в карточке, GET):

| Колонка UI | Состояние (units[].*) | БД |
|---|---|---|
| Код | `code` | `LV_Unit.unt_Code` через `LV_ItemUnit.itu_UnitID` |
| Описание | `label` | `LV_UnitLang.untl_Description` (язык 4), запасной `untl_ShortDescription`, `unt_Code` |
| Способ использования единицы | `use_level` | `LV_ItemUnitUseLevel.iuu_Message_Code` → `LV_Messages.msg_Greek` (язык 4) через `itu_UseLevelID`; в БД 4 уровня: OnStockPackType / OnStockComputed / OnStock / OnCU |
| Минимальная единица | `is_minimum` | `LV_ItemUnit.itu_ConsumerUnitLED` (CU = клиентская/минимальная единица; подтверждено данными: у каждого товара ровно одна такая единица) |
| Родитель / количество | `parent_id`, `parent_quantity` | `LV_ItemPackTypeHierarchy.iph_ParentItemUnitID`, `iph_Quantity` (OUTER APPLY TOP 1 по `iph_ChildItemUnitID`); дерево строится на фронтенде |

Форма «Единицы измерения - Управление» — `ProductUnitForm.tsx`, API `GET/POST/PUT/DELETE /api/products/{id}/units[/{itu_id}]` (`ProductUnitSaveRequest`, правила — [01-product.md](01-product.md) §3 «Единицы товара»). GET возвращает группы `general`/`extra`/`pack_type`/`hierarchy`; в теле POST/PUT поля general и extra — на верхнем уровне, `pack_type` и `hierarchy[]` — вложенные. Маппинг полей формы (VERIFIED 2026-12-24, Playwright + pytest):

### Вкладка «Общие сведения»

| Поле UI | Поле API | БД | Примечание |
|---|---|---|---|
| Единица (select) | `unit_id` | `itu_UnitID` → `LV_Unit.unt_ID` | справочник `dictionaries.units`; дубль у товара — 409; выбор автоподставляет способ/хранение/SSCC (см. ниже), двойной щелчок открывает 021 |
| Способ использования единицы измерения (select; подпись окна 013 — LV_Messages `UnitUseLevel`, язык 4) | `use_level_id` | `itu_UseLevelID` → `LV_ItemUnitUseLevel` | `dictionaries.unit_use_levels` |
| Держать на складе (checkbox) | `alternate_stock` | `itu_AlternateStockUnitLED` | disabled и гасится при уровне 1 («Иерархия типов упаковки») |
| Минимальная единица (checkbox) | `is_minimum` | `itu_ConsumerUnitLED` | первая единица — автоматически; флаг снимается с других; последнюю минимальную снять/удалить нельзя (409) |
| Единица отгрузки (checkbox) | `is_ship` | `itu_SaleUnitLED` | |
| По умолчанию в расходном заказе (checkbox) | `is_order_default` | `itu_OrderUnitLED` | |
| По умолчанию в приходе (checkbox) | `is_receiving_default` | `itu_ReceivingUnitLED` | |
| Единица баланса склада (checkbox) | `is_balance` | `itu_BalanceLED` | |
| По умолчанию в заказах на поставку (checkbox) | `is_porder_default` | `itu_POrderUnitLED` | |
| Наименьшая единица в приходе (checkbox) | `is_min_receiving` | `itu_MinReceivingUnitLED` | |
| Входной тип упаковки (checkbox) | `is_input` | `itu_InputUnitLED` | |
| Ввести на единицу (checkbox-legend рамки) | `record_per_unit` | `itu_RecordPerUnitLED` | включает select «Тип складской операции»; без флага тип гасится и пишется NULL (VERIFIED 2026-12-28) |
| Тип складской операции (select) | `record_in_trans_type_id`, в GET ещё `record_in_trans_type` | `itu_RecordInTransTypeID` → `LV_TransactionType.trt_ID` | словарь `dictionaries.transaction_types`: `trt_OperationLED = 1` (19 операций), подписи `LV_Messages.msg_Greek` (язык 4) по `trt_MessageCode`; смысл фильтра — INFERRED, NEEDS HUMAN VERIFICATION |
| Единица хранения (checkbox) | `pack_type.container` | `ipt_ContainerLED` | включает SSCC и коэффициент укладки |
| Номер SSCC (number) | `pack_type.sscc_code` | `ipt_SSCCCode` | пишется только при container |
| Коэффициент укладки (number) | `pack_type.stowage_factor` | `ipt_StowageFactor` | пишется только при container |
| Иерархия типов упаковки (таблица) | `hierarchy[]` | `LV_ItemPackTypeHierarchy` | коробка → `iph_ChildItemUnitID` (единицы этого товара), количество → `iph_Quantity` (>0), уровни → `iph_Layers`; строки заменяются целиком; циклы/чужой товар/второй родитель — 409 |

### Вкладка «Дополнительно» (в GET — `extra.*`, в POST/PUT — верхний уровень)

| Поле UI | Поле API | БД |
|---|---|---|
| Отбирать целыми упаковками (checkbox) | `pick_whole` | `itu_PickWholeLED` |
| Отбор из ячеек хранения (checkbox) | `pick_from_stock` | `itu_PickFromStockLED` |
| Не отображать количество по умолчанию в RF (checkbox) | `qty_not_defaulted` | `itu_QtyNotDefaultedLED` |
| Использовать для управления запасом (checkbox) | `stock_control` | `itu_StockControlLED` |
| Верхний предел отклонения (number) | `var_upper_limit` | `itu_VarUpperLimit` numeric(18,3) |
| Нижний предел отклонения (number) | `var_lower_limit` | `itu_VarLowerLimit` numeric(18,3) |
| Отклонение в процентах (checkbox) | `var_percent` | `itu_VarPercentLED` (disabled без stock_control) |
| Использовать как вес нетто (checkbox) | `use_as_net_weight` | `itu_UseAsNetWeightLED` |
| Нестандартная тара (checkbox) | `variable_dead_weight` | `itu_VariableDeadWeightLED` |
| Ограничение на превышение количества в расходном заказе (number) | `exceed_order_limit` | `itu_ExceedOrderLimit` numeric(18,3) |

### Вкладка «Параметры типа упаковки» (`pack_type.*`, `LV_ItemPackType`, upsert по `ipt_ItemUnitID`)

| Поле UI | Поле API | БД |
|---|---|---|
| Длина / Ширина / Высота (number) | `length` / `width` / `height` | `ipt_Length` / `ipt_Width` / `ipt_Height` numeric(19,6), ≥0 |
| Единица длины (select) | `length_unit_id` | `ipt_LengthUnitID` (`dictionaries.length_units`: `LV_Unit.unt_DimensionID = 1`) |
| Объем (number) | `volume` | `ipt_Volume` numeric(19,6) |
| Единица объема (select) | `volume_unit_id` | `ipt_VolumeUnitID` (`volume_units`: DimensionID 3) |
| Форма (select) | `geometry_id` | `ipt_GeometryID` → `LV_Geometry` (`geometries`: 1 Прямоугольный, 2 Цилиндрический) |
| Размеры пустой упаковки (checkbox) | `empty_dimensions` | `ipt_EmptyDimensionsLED` |
| Вес нетто (number) | `net_weight` | `ipt_NetWeight` numeric(19,6) |
| Вес упаковки (number) | `dead_weight` | `ipt_DeadWeight` numeric(19,6) |
| Единица веса (select) | `weight_unit_id` | `ipt_WeightUnitID` (`weight_units`: DimensionID 4) |

### Грид «Преобразование единиц» вкладки товара (012, реализовано 2026-12-28)

`unit_conversions[]` в GET карточки и `unit_conversion_rows[]` в POST/PUT — **`LV_ItemUnitConversion`** (продуктовая, `iuc_ProductID`), не справочная `LV_UnitConversion` (та — в [02-unit.md](02-unit.md), 021). Запись разрешена решением 2026-12-24 (таблица явно перечислена среди 5 таблиц единиц). В тестовой БД 2 вендорские строки (prd 80: 6→34 фактор 4; prd 72: 37→34 фактор 3), обратные `iuc_InvConversion`/`iuc_InvConvExponent` у них NULL — не заполняются (VERIFIED 2026-12-28).

| Колонка UI | Поле API | БД | Примечание |
|---|---|---|---|
| Единица (select) | `converted_unit_id` / `converted_unit` | `iuc_ConvertedUnitID` → `LV_Unit` | только единицы этого товара (`units[].unit_id`); чужая — 409 |
| Базовая единица (select) | `reference_unit_id` / `reference_unit` | `iuc_ReferenceUnitID` → `LV_Unit` | любая из справочника; в *-строке предзаполняется минимальной единицей товара; отсутствие в справочнике — 409 |
| Фактор преобраз (number) | `conversion` | `iuc_Conversion` numeric(18,6) | >0, ≤999999999999.999999; self-пара и дубль пары в payload — 409 |
| Степень 10 (number) | `conv_exponent` | `iuc_ConvExponent` int | |

Синхронизация `_sync_unit_conversions` в той же транзакции save/create: UPDATE по `iuc_ID`, INSERT с `_next_id` и доменом товара, DELETE убранных. При удалении единицы товара её преобразования (в обе стороны, `iuc_ConvertedUnitID`/`iuc_ReferenceUnitID`) удаляются в той же транзакции (INFERRED: вендорских примеров удаления нет).

Вид как в оригинале (VERIFIED 2026-12-28, Playwright `pw_units7.py` + скриншоты): вкладка — панель кнопок Новый/Изменить/Удалить на градиентной полосе, дерево «Иерархия типов упаковки» во всю высоту слева, грид Код/Описание/Способ использования единицы/Минимальная единица с линованными пустыми строками без «Нет записей» и подсказки, ниже синяя полоса «Преобразование единиц» и узкий грид с *-строкой и маркер-колонкой (▶ выбранная, Delete удаляет); блок преобразований стоит сразу под гридом единиц (середина экрана, как в оригинале 012), ниже — свободное место панели, а не прижат к низу вкладки (2026-12-29). Окно 013 по кнопке «Новый» открывается сразу, в том числе на несохранённом товаре (2026-12-29, запрос администратора «когда нажимаю новый выходит оповещение, а в оригинале сразу окно»; прежнее оповещение «Сначала сохраните товар» убрано). Сохранение единицы на несохранённом товаре сначала создаёт товар (POST /api/products из текущего состояния карточки, код обязателен), затем единицу (POST /api/products/{id}/units); как оригинал сохраняет единицу несохранённого товара — UNKNOWN, наше поведение INFERRED. Вид окна как на скриншоте оригинала (VERIFIED 2026-12-29, pw_u9_new.py + скриншот /tmp/pw_u9_window.png): узкое окно ~520px, заголовок «Единицы измерения - Управление» без суффикса; toolbar Сохранить/Сброс/Помощь/Выход + ▾-меню («Сохранить и выйти», «Выход без сохранения») и стрелки навигации по записям |◀ ◀ ▶ ▶| (первая/предыдущая/следующая/последняя единица товара, на новой единице disabled, при несохранённых изменениях — подтверждение); вкладки Общие сведения/Дополнительно/Параметры типа упаковки; слева select «Единица» и «Способ использования единицы измерения» (подпись LV_Messages UnitUseLevel), checkbox «Держать на складе», рамка «Ввести на единицу» с checkbox-legend и select «Тип складской операции» (disabled без флага); справа рамка с 8 checkbox-признаками; ниже во всю ширину рамка «Единица хранения» с checkbox-legend и полями «Номер SSCC»/«Коэффициент укладки» в один ряд (disabled без флага); внизу синяя полоса иерархии (пустая без выбранной единицы) и грид [маркер]/Единица/Количество/Уровни во всю ширину окна с *-строкой и линованными пустыми строками.

Автоподстановка при выборе единицы и переход в 021 (2026-12-30, запрос администратора со скриншотами; правило подтверждено пробами БД VERIFIED 2026-12-29): выбор единицы автоматически ставит способ использования = 1 «Иерархия типов упаковки» (все 15478 вендорских строк `LV_ItemUnit.itu_UseLevelID` = 1), включает «Единица хранения» и подставляет «Номер SSCC» из `LV_StandardPackType` выбранной единицы (BOX: `sdp_SSCCCode` = 2, `sdp_ContainerLED` = 1); если кода SSCC нет (PCS: NULL/0) или строки типа упаковки нет (m) — признак снимается, поле очищается и гасится; «Держать на складе» при уровне 1 гасится. Автоподстановка только при выборе пользователем, не при загрузке сохранённой единицы товара. Синяя полоса при выбранной единице показывает «Иерархия типов упаковки - <описание единицы>», без единицы пуста. Двойной щелчок по select «Единица» открывает карточку 021 вкладкой рабочей области (событие `wms:open-unit` → `App.handleOpenUnit`; поведение оригинала INFERRED по скриншоту). Проверено Playwright `pw_u10.py`.

Справочник единиц `LV_Unit` (020/021 «Единица - Поиск/Управление») — отдельный модуль [02-unit.md](02-unit.md).

## 4. Вкладка «Атрибуты» (руководство 014)

Таблица «Атрибуты» — `LV_ProductAttributesValues` (`attributes[]`; UPDATE по `pav_ID`, INSERT новых с `pav_DomainID` из товара, DELETE убранных; строка с `attribute_id = null` пропускается и удаляется):

| Колонка UI | Состояние | Поле API PUT | БД | Примечание |
|---|---|---|---|---|
| Название атрибута (select) | `attribute_id` | `attribute_id` | `pav_attributeID` → `LV_ProductAttributes.pat_ID` | подписи: `LV_AttributeLabel.atl_Label` по `atl_PrdAttrID`, язык 4 |
| Код (текст) | `code` | только GET | `LV_ProductAttributes.pat_Code` | read-only, верно |
| Значение (select/input) | `value` | `value` | `pav_Value` varchar(256) | для списочных атрибутов хранится `LV_ProductAttributeList.pal_Code`; подпись значения — `LV_AttributeListValue.all_Value` (язык 4) по `all_PrdAttrListID`; свободный ввод — если у атрибута нет списка |
| Приоритеты (number) | `order` | `order` | `pav_Order` | disabled при <2 значениях атрибута; сервер пишет NULL при <2 (`attribute_order`, products_repo.py:1120) — соответствует 014 |
| Требуется для хранения (checkbox) | `required_for_storage` | `required_for_storage` | `pav_RequiredForStorageLed` | в 014 «Совместить со значением ячейки» |
| Не использовать при размещении (checkbox) | `not_for_putting` | `not_for_putting` | `pav_NotForPuttingLED` | |

Не показывается и не редактируется: `pav_LogisticSiteID` (в данных 1 строка с ним: pav_ID=117074, товар 2, атрибут 18, комплекс 2; INSERT пишет NULL), `pav_DomainID`.

Таблица «Атрибуты хранения» — `LV_ProductStockAttributes` (`stock_attributes[]`; UPDATE/INSERT/DELETE по тому же образцу):

| Колонка UI | Состояние | Поле API PUT | БД | Примечание |
|---|---|---|---|---|
| Название атрибута (select) | `attribute_id` | `attribute_id` | `psa_AttributeID` → `LV_StockAttributes.sat_ID` | подписи: `atl_Label` по `atl_StkAttrID`, язык 4 |
| Код (текст) | `code` | только GET | `LV_StockAttributes.sat_Code` | |
| Допускается несколько значений (checkbox) | `multiple_values` | `multiple_values` | `psa_MultipleValuesLED` | |
| Уникальное для единицы (checkbox) | `unique_per_cu` | `unique_per_cu` | `psa_UniquePerCULED` | |
| Использовать в вариантах (checkbox) | `use_in_variant` | `use_in_variant` | `psa_UseInVariantLED` | |
| Использовать в партиях (checkbox) | `use_in_lot` | `use_in_lot` | `psa_UseInLotLED` | |
| Использовать в учёте запаса (checkbox) | `use_in_inv` | `use_in_inv` | `psa_UseInInvLED` | в 014 «Использовать в общем представлении»; взаимоисключение с расширенным учётом проверяется в UI и на сервере, 409 (E6 исправлен 2026-12-24) |
| Использовать в расширенном учёте (checkbox) | `use_in_extra_inv` | `use_in_extra_inv` | `psa_UseInInvExtLED` | в 014 «Использовать в аналитическом представлении» |
| Приоритеты (number) | `policy_priority` | `policy_priority` | `psa_PolicyPriority` | приоритет политики отбора (014) |
| Только предпочтение в расходных заказах (checkbox) | `order_preference` | `order_preference` | `psa_OrderPreferenceLED` | «Только предпочтение в расходных заказах» (014); checkbox добавлен 2026-12-24 (E4) |

Не реализовано в UI (есть в 014 и в схеме): «Игнорировать рассчитанное значение» (`psa_AutoValueOverrideID`), «Политика отбора» (`psa_OutboundPolicyID` → `SYS_OutboundPolicy.obp_ID`, FK подтверждён), «Первичный/Вторичный атрибут» (кандидаты `psa_DriverLED`/`psa_SeriesLED` — INFERRED, не назначать без живой формы).

## 5. Вкладка «Штрихкоды» (руководство 015)

Таблица «Штрихкоды» — `LV_ProductBarcode` (`barcodes[]`; UPDATE/INSERT/DELETE по образцу):

| Колонка UI | Состояние | Поле API PUT | БД |
|---|---|---|---|
| Штрихкод (input) | `barcode` | `barcode` | `pbc_String` varchar(40) |
| Тип штрихкода (select) | `barcode_type_id` | `barcode_type_id` | `pbc_BarcodeTypeID` → `LV_BarcodeType.btp_ID` (FK нет, связь логическая; подписи через `LV_Messages`, язык 4) |
| Тип упаковки товара (select) | `unit_id` | `unit_id` | `pbc_ItemUnitID` → `LV_ItemUnit.itu_ID` (список — единицы этого товара) |
| Коэффициент (number) | `multiplier` | `multiplier` | `pbc_Multiplier` int (дробный ввод отбрасывается в UI, E7 исправлен 2026-12-24) |
| Примечание (input) | `memo` | `memo` | `pbc_Memo` nvarchar(256) |
| Использовать в контейнере (checkbox) | `use_in_cont_label` | `use_in_cont_label` | `pbc_UseInContLabelLED` |

Таблица «Поставщики» — только просмотр: `LV_ProductSupplier` (`prs_ID`, `prs_SupplierID` → `LV_Supplier`, `prs_ProductCode`, `prs_ProductDescription`); в тестовой БД пуста (0 строк). В оригинале 015 на форме штрихкода есть ещё список «Атрибуты хранения» штрихкода (`LV_BarcodeAttributeValues.bav_ProductBarcodeID`) — не реализован.

## 6. Вкладка «Скрипт проверки» (руководство 016)

| Элемент UI | Состояние | Поле API PUT | БД | Примечание |
|---|---|---|---|---|
| Использовать локальные установки (checkbox) | `validation.use_local` | `use_local_validation` | `prd_UseLocalValidationLED` | semantics подтверждена текстом 016 (локальный скрипт вместо скрипта владельца); колонка INFERRED |
| Скрипт (textarea) | `validation.script` | `validation` | `prd_Validation` varchar(4000) | VB-скрипт проверки при приёмке (016) |

## 7. Вкладка «Возвратные товары/тара» (руководство 017) — только просмотр

| Таблица UI | БД | Колонки |
|---|---|---|
| Возвратные товары и тара | `LV_ProductBond` | `pbd_ID`, `pbd_BondProductID` → `LV_Product` (код+описание язык 4), `pbd_Quantity` int, `pbd_BondQuantity` int, `pbd_ItemUnitID` → `LV_ItemUnit` → `LV_Unit` |
| Заменители товаров | `LV_ProductSubstitute` | `psu_ID`, `psu_SubstProductID` → `LV_Product`, `psu_ReplacedSUqty` numeric(10,3), `psu_SubstituteSUqty` numeric(10,3), `psu_Priority`, `psu_UseAttributesLED` |

Обе таблицы в тестовой БД пусты (0 строк). Поля в 017 не описаны (скриншоты) — соответствие INFERRED.

## 8. Вкладка «Формула» (руководство 018)

| Элемент UI | Состояние | Поле API PUT | БД | Примечание |
|---|---|---|---|---|
| Формула (input) | `formula.lot_formula` | `lot_formula` | `prd_LotFormula` varchar(128) | формула значений атрибутов партии (018) |
| Счетчик (input, readonly) | `formula.lot_seq` | только GET | `prd_LotSeq` int | 018: хранит последнее значение счётчика (системное); readonly с 2026-12-24 (E3) |
| Справочное значение счетчика (input) | `formula.lot_last_seq_ref_val` | `lot_last_seq_ref_val` (UPDATE с 2026-12-24, E3) | `prd_LotLastSeqRefVal` varchar(64) | 018: значение, при котором счётчик сбрасывается |

В тестовой БД ни у одного товара формула/счётчик не заполнены.

## 9. Справочники выпадающих списков (`GET /api/products/dictionaries`)

| Список UI | БД | Подпись |
|---|---|---|
| depositors (владельцы) | `LV_Depositor` + `LV_Company` | `dep_Code - cmp_ShortName` |
| logistic_sites | `COM_LogisticSite` | `los_Code - los_Description`; с 2026-12-28 поле `default_lu_id` = `los_WMSLogisticUnitID` (предзаполнение подразделения новой карточки) |
| reserve_reasons (с 2026-12-28) | `LV_StockReserveReason` | `srr_Code - srr_Description`, `ORDER BY srr_Code, srr_ID` (4 строки) |
| storage_systems (с 2026-12-28) | `LV_StorageSystems` | `sts_Code - sts_Description`, `ORDER BY sts_ID` (9 типов ячеек) |
| logistic_units (с 2026-12-28) | `COM_LogisticUnit` | `lou_Code - lou_Name`, `ORDER BY lou_Code, lou_ID`; поле `site_id` = `lou_LogisticSiteID` для фильтра по комплексу |
| units (фильтр поиска) | `LV_Unit` + `LV_UnitLang` (язык 4) | `untl_Description` |
| templates | `LV_ProductTemplate` | `ptn_Description`, `ORDER BY ptn_Description, ptn_ID` — алфавит как в оригинале (15 строк, VERIFIED 2026-12-25); используется при создании товара |
| item_types | `SYS_ItemType` + `LV_Messages` (язык 4) | `msg_Greek` по `itt_MessageCode` |
| product_attributes | `LV_ProductAttributes` + `LV_AttributeLabel` (язык 4); options — `LV_ProductAttributeList` + `LV_AttributeListValue` (язык 4) | `atl_Label`; option value = `pal_Code` |
| stock_attributes | `LV_StockAttributes` + `LV_AttributeLabel` (язык 4) | `atl_Label` |
| barcode_types | `LV_BarcodeType` + `LV_Messages` (язык 4) | `msg_Greek` по `btp_MessageCode` |
| unit_types / dimensions | `LV_UnitType` / `LV_Dimension` + `LV_Messages` (язык 4) | для окна «Единица – Поиск» |
| Единица пополнения / Тип упаковки в карточке | `detail.units` (`LV_ItemUnit` этого товара) | `unt_Code - untl_Description` |

## 10. Экран «Товар – Поиск» (read-only): фильтры → БД

`GET /api/products` → `_build_where` (products_repo.py:74). Фильтры не пишутся в БД.

| Фильтр UI | Условие SQL |
|---|---|
| Поиск (search) | `prd_PrimaryCode LIKE` OR `prdl_Description LIKE` |
| Активные / Неактивные | `prd_InactiveLED = 0/NULL` / `<> 0` |
| Владелец | EXISTS `LV_ProductDepositor` (`pdp_DepositorID`) |
| Поставщик | EXISTS `LV_ProductSupplier` OR через `LV_ReceiptItem`→`LV_Receipt.rct_SupplierID` (связка пуста) |
| Описание / Краткое описание / Код / Альт. код | LIKE по `prdl_Description` / `prdl_ShortDescription` / `prd_PrimaryCode` / `prd_SecondaryCode` |
| Штрихкод | EXISTS `LV_ProductBarcode.pbc_String` |
| Единица | EXISTS `LV_ItemUnit.itu_UnitID` |
| Шаблон | `prd_TemplateID = ?` OR EXISTS `LV_ProductTemplate.ptn_ProductID` |
| Складской комплекс / Цена / Процент блокирования / Резервный запас от-до / Отслеживание SN | EXISTS `LV_ProductLS`: `pls_LogisticSiteID` / `pls_SUValue` / `pls_RetentionPercentage` / `pls_SafetyStock` / `pls_SNLED` |
| Тип товара | `prd_ItemTypeID` |
| Неактивный (флаг) / Возвращаемый / Комплекты / Контроль партий | `prd_InactiveLED` / `prd_BondLED` / `prd_KeepKitInvLED` / `prd_LotControlledLED` `<> 0` |
| Нет в запасе | NOT EXISTS `LV_Stock` (`stk_CUQuantity > 0`) |
| Атрибуты (строки) | EXISTS/NOT EXISTS `LV_ProductAttributesValues` (`pav_attributeID`, `pav_Value`) |
| Атрибуты хранения (строки) | EXISTS/NOT EXISTS `LV_ProductStockAttributes` (`psa_AttributeID`) |

Колонки результатов: `prd_ID`, `prd_PrimaryCode`, `prd_SecondaryCode`, `prdl_Description`, `prdl_ShortDescription`, `prd_InactiveLED`, `prd_TemplateLED`, шаблон (`ptn_Description` по `ptn_ProductID` и по `prd_TemplateID`). Сортировка — белый список `_SORT_COLUMNS` (products_repo.py:218).

## 11. Несоответствия аудита 2026-12-23 и исправления 2026-12-24

Данные в БД чистые (§12); ошибки были в цепочке сохранения UI → API → БД.
**E1–E7 исправлены 2026-12-24** по запросу администратора («исправляй все E7»):

* **E1 (исправлен).** «Товарный шаблон»: `template_flag` добавлен в `payloadFrom`, `ProductSavePayload`, `ProductSaveRequest` и UPDATE (`prd_TemplateLED`). Semantics по-прежнему INFERRED (§13).
* **E2 (исправлен).** «Складской комплекс» строки: `logistic_site_id` добавлен в payload, `ProductSaveLSRow` и UPDATE (`pls_LogisticSiteID`). Строки по-прежнему задаёт сервер (не добавляются/не удаляются).
* **E3 (исправлен).** «Счетчик» (`prd_LotSeq`) сделан readonly (системный счётчик, 018); «Справочное значение счетчика» (`lot_last_seq_ref_val`, max 64) добавлено в payload, схему и UPDATE (`prd_LotLastSeqRefVal`).
* **E4 (исправлен).** В таблицу «Атрибуты хранения» добавлена колонка-чекбокс «Только предпочтение в расходных заказах» (`psa_OrderPreferenceLED`).
* **E5 (исправлен).** Владелец «—» (id 0) не отправляется: фильтр в `payloadFrom` + схема `owners: list[int ≥ 1]` (422 вместо 500 от FK).
* **E6 (исправлен).** Взаимоисключение «в учёте запаса» / «в расширенном учёте» (014): в UI включение одного снимает другой; сервер отклоняет оба одновременно — `ProductSaveConflict` → 409 с русским сообщением.
* **E7 (исправлен).** Границы числовых колонок: `retention_percent` ±999.999 (numeric(6,3)) — в схеме (422) и в UI (обрезка, step 0.001); целые колонки (`pbc_Multiplier`, `pav_Order`, `psa_PolicyPriority`, `pls_ReorderReviewPeriod`, `pls_POLeadTime`) — дробный ввод отбрасывается в UI, step 1.
* **E8 (исправлен 2026-12-24, кроме заглушек).** «Добавить владельца»: если все владельцы справочника уже добавлены, показывается «Все владельцы уже добавлены», строка не добавляется (раньше добавлялся дубликат с конфликтующим React-ключом); id новой строки — `-Date.now()`. `prd_TemplateID` убран из UPDATE, схемы `ProductSaveRequest` и payload — create-only по 011, при UPDATE не пишется (в GET-детали остаётся). «Удалить» и создание товара — заглушки 501 остаются намеренно: вне главы 1, отдельная задача по решению администратора. **Обновление 2026-12-24:** создание и удаление реализованы по запросу администратора (POST 201 / DELETE 204, страж ссылок 409), заглушек 501 в модуле «Товар» не осталось — см. [01-product.md](01-product.md) §3 и решение 2026-12-24 в `DECISIONS.md`. **Обновление 2026-12-25:** select «Шаблон товара» активен на новой карточке, POST пишет `prd_TemplateID` (проверка существования шаблона → 409); при UPDATE по-прежнему не пишется.

Проверено 2026-12-24: `pytest` — 76 passed (3 новых теста: запись `prd_TemplateLED`/`prd_LotLastSeqRefVal`/`pls_LogisticSiteID` и отсутствие `prd_TemplateID` в UPDATE, отказ 409 при обоих флагах учёта, отказ схемы при владельце 0 и проценте 1000); браузер (Playwright, 22/22 по E1–E7 + 9/9 по E8): каждое исправление сохранением с перечитыванием из БД и возвратом исходных значений товара prd_ID=1; API: owners=[0] → 422, retention 1000 → 422, оба флага учёта → 409, PUT с лишним `template_id` → 200 и `prd_TemplateID` не меняется.

## 12. Проверка данных (только чтение, 2026-12-23)

Прогон: `/tmp/check_product_data.py` в контейнере `wms-web-backend` (constructor_ro). Товаров: **15 476**.

| Проверка | Результат |
|---|---|
| Товары без русской строки `LV_ProductLang` (язык 4) | 0 |
| Дубли `prd_PrimaryCode`; дубли (товар, язык) в `LV_ProductLang` | 0 |
| Сироты FK: `prd_ItemTypeID`, `prd_TemplateID`, все дочерние таблицы (владельцы, LS, атрибуты, атрибуты хранения, штрихкоды, поставщики, тара, заменители, единицы) | 0 |
| Дубли: (товар, владелец), (товар, комплекс), (товар, атрибут, значение), (товар, атрибут хранения), (товар, штрихкод) | 0 |
| `pav_Value` вне списка кодов списочного атрибута | 0 |
| `pav_Order` при единственном значении атрибута | 0 |
| `psa_UseInInvLED` и `psa_UseInInvExtLED` одновременно (запрет 014) | 0 |
| Единица пополнения / штрихкод ссылаются на единицу чужого товара | 0 |
| Процент блокирования вне 0..100; коэффициент штрихкода ≤ 0 | 0 |
| Товары без минимальной единицы / с >1 минимальной (`itu_ConsumerUnitLED`) | 0 / 0 |
| LED-колонки `LV_Product` вне {0, 1, NULL} (18 колонок) | 0 |
| Коды атрибутов без русского значения; атрибуты без русской подписи | 0 |

Объёмы: владельцев 15 476, LS 15 476 (комплекс один, los_ID=2), значений атрибутов 112 150, атрибутов хранения 32 016, штрихкодов 3 682, единиц товара 15 478; `LV_ProductSupplier`/`LV_ProductBond`/`LV_ProductSubstitute` пусты; шаблонов 15, ни один товар не ссылается; формулы/скрипты проверки не заполнены ни у одного товара. Особая строка: `pav_ID=117074` — единственная с `pav_LogisticSiteID = 2` (товар 2, атрибут 18).

## 13. NEEDS HUMAN VERIFICATION

1. Полярность `prd_AllocateQCStockLED` и semantics `prd_TemplateLED`, `prd_KeepKitInvLED`, `prd_BondLED` — сверить с живой формой (E1).
2. «Счетчик» формулы — точно readonly? (018: «содержит его последнее значение» — вывод, не прямая цитата о запрете ввода.)
3. «Первичный/Вторичный атрибут» (014) — какие колонки (`psa_DriverLED`/`psa_SeriesLED` — кандидаты, не назначать).
4. ~~«Подразделение», «Приоритет типов ячеек», «Значения атрибутов для блокирования ТЗ» (012) — таблиц/колонок не найдено.~~ Закрыто 2026-12-28: `pls_DefaultLUID`, `LV_ProductStoreSys` (включая редактируемую колонку «Приоритеты» = `pss_Priority`), `LV_ProdStockAttrValRetain` — см. §2.
5. `pav_LogisticSiteID`: должен ли новый атрибут наследовать комплекс товара (в данных 1 строка с комплексом)?
6. Вкладки «Скрипт проверки»/«Формула»: точный состав полей по скриншотам 016/018.