# Модуль 02: Единицы измерения (справочник)

* Источник: руководство WMS ant LVision 2025, глава 1, темы 019–021 (стр. 39–45): «Единицы измерения», «Единица - Поиск», «Единица - Управление».
* Статус спецификации: реализована (2026-12-24)
* Дата и автор: 2026-12-24, Qoder

## 1. Назначение

Справочник единиц измерения `LV_Unit`: поиск, создание, изменение и удаление типоразмеров (PCS, BOX, паллеты, метры, килограммы…). Пункт меню «Товар → Единицы измерения» открывает экран «Единица - Поиск»; карточка «Единица - Управление» открывается двойным щелчком или кнопкой «Изменить». Справочник используется карточкой товара (единицы товара, габариты упаковок), фильтром «Единица» и окнами подбора.

## 2. Сущности и таблицы БД

| Сущность | Таблица | Ключевые поля | Статус |
|---|---|---|---|
| Единица | `LV_Unit` | `unt_ID`, `unt_Code` varchar(50), `unt_TypeID`, `unt_DimensionID`, `unt_DefaultLED`, `unt_Conversion` numeric(18,6), `unt_ConvExponent` int, `unt_Rounding` int, `unt_VariableDeadWeightLED`, `unt_DomainID` | VERIFIED 2026-12-24 (columns.csv) |
| Названия | `LV_UnitLang` | `untl_UnitID`, `untl_Description` nvarchar(64), `untl_ShortDescription` nvarchar(8), `untl_LanguageID` (русский — 4) | VERIFIED |
| Тип | `LV_UnitType` | 1 = Основная единица (BasicUnit), 2 = Общая единица (GenericUnit) | VERIFIED 2026-12-24 (данные) |
| Размерность | `LV_Dimension` | 1 Дистанция, 2 Область/Район, 3 Объем, 4 Вес, 5 Время, 6 Дискретная, 98 Другие; `dim_BaseUnitID` → базовая единица | VERIFIED 2026-12-24 (данные) |
| Тип упаковки единицы | `LV_StandardPackType` | `sdp_UnitID` (одна строка на единицу, есть не у всех: 16 строк на 28 единиц), `sdp_BasePackTypeID`, габариты numeric(19,6), флаги `sdp_*LED`, `sdp_SSCCCode` | VERIFIED |
| Базовый тип упаковки | `LV_BasePackType` | 1 Паллета, 2 Коробка, 3 Расходная единица | VERIFIED 2026-12-24 (данные) |
| Форма | `LV_Geometry` | 1 Прямоугольный, 2 Цилиндрический | VERIFIED |
| Атрибуты упаковки | `LV_PackProdAttrValue` | `ppv_PackTypeID` → `sdp_ID`, `ppv_ProductAttributeID` → `LV_ProductAttributes.pat_ID`, `ppv_Value` varchar(256) | VERIFIED (FK); в тестовой БД 0 строк |
| Пересчёты между единицами | `LV_UnitConversion` | `ucv_ConvertedUnitID`, `ucv_ReferenceUnitID` | VERIFIED; 0 строк, в UI не используется |

Подписи справочников — `LV_Messages.msg_Greek` (`msg_languageID = 4`) по `*MessageCode`.

## 3. Экранные формы

### «Единица - Поиск» (020), `UnitsScreen.tsx`

Тулбар как в «Товар - Поиск»: Поиск / Сброс / Новый / Изменить / Удалить / Печать / Помощь / Выход, быстрый поиск (Enter), стрелки страниц. Одна вкладка условий «Общие сведения»: Код (начало кода), Описание (подстрока), Тип (список), Размеры (список). Колонки результата: Код, Описание, Краткое описание, Тип, Размеры, Коэффициент, Степень 10, Округление, Базовая. Пагинация 25/50/100/200, «Всего: N». Выбор строки — mousedown; двойной щелчок открывает карточку. Сортировка по заголовку (белый список колонок на сервере). Печать и Помощь — заглушки с пояснением (как в «Товар - Поиск»). Настройка вида окна (меню колонок, перетаскивание ширины) в этот экран не переносилась — только в «Товар - Поиск».

### «Единица - Управление» (021), `UnitCardScreen.tsx`

Вкладка рабочего поля «Единица - Управление : <код> - <описание>» (новая — «: новый»). Тулбар: Сохранить / Сброс / Печать / Помощь / Выход / Удалить (с подтверждением). Три вкладки:

**Общие сведения** (маппинг VERIFIED 2026-12-24 по columns.csv):

| Поле UI | Поле API | БД | Примечание |
|---|---|---|---|
| Код | `code` | `unt_Code` | обязателен, ≤50, дубль → 409 |
| Описание | `description` | `LV_UnitLang.untl_Description` (язык 4) | ≤64 |
| Краткое описание | `short_description` | `untl_ShortDescription` | ≤8 (колонка nvarchar(8); руководство говорит «до 40» — схема уже) |
| Тип (select) | `type_id` | `unt_TypeID` → `LV_UnitType` | обязателен |
| Размеры (select) | `dimension_id` | `unt_DimensionID` → `LV_Dimension` | обязателен |
| Коэффициент преобразования к базовой единице | `conversion` | `unt_Conversion` numeric(18,6) | >0 или пусто |
| Степень 10 | `conv_exponent` | `unt_ConvExponent` int | замена коэффициента при многих нулях (мм³→м³: −9) |
| Округление | `rounding` | `unt_Rounding` int | число десятичных цифр, 0–18 |
| Базовая единица (checkbox) | `is_base` | `unt_DefaultLED` + `LV_Dimension.dim_BaseUnitID` | см. §5 |
| Нестандартная тара (checkbox) | `variable_dead_weight` | `unt_VariableDeadWeightLED` | в руководстве показана на вкладке упаковки; хранится в `LV_Unit` |

**Параметры типа упаковки** (`pack_type.*`, `LV_StandardPackType`, upsert по `sdp_UnitID`):

| Поле UI | Поле API | БД |
|---|---|---|
| Длина / Ширина / Высота | `length` / `width` / `height` | `sdp_Length` / `sdp_Width` / `sdp_Height` numeric(19,6), ≥0 |
| Единица (длины) | `length_unit_id` | `sdp_LengthUnitID` (единицы размерности 1) |
| Объем (вычисляется) | `volume` | `sdp_Volume` — авто из габаритов и формы, только просмотр |
| Единица объема | `volume_unit_id` | `sdp_VolumeUnitID` (размерность 3) |
| Базовый тип упаковки | `base_pack_type_id` | `sdp_BasePackTypeID` → `LV_BasePackType` |
| Форма | `geometry_id` | `sdp_GeometryID` → `LV_Geometry`; смена формы обнуляет габариты и объем (021) |
| Вес упаковки | `dead_weight` | `sdp_DeadWeight` |
| Единица веса | `weight_unit_id` | `sdp_WeightUnitID` (размерность 4) |
| Максимальный вес | `max_weight` | `sdp_MaxWeight` |
| Объем упаковки | `packing_volume` | `sdp_PackingVolume` |
| Высота упаковки | `packing_height` | `sdp_PackingHeight` |
| Диапазон высоты | `packing_height_margin` | `sdp_PackingHeightMargin` |
| Номер SSCC | `sscc_code` | `sdp_SSCCCode` (только при «Единица хранения») |
| Размеры пустой упаковки | `empty_dimensions` | `sdp_EmptyDimensionsLED` |
| Единица хранения | `container` | `sdp_ContainerLED` |
| Единое содержимое | `single_content` | `sdp_SingleContentLED` (только при container) |
| Не удалять пустой | `retain_empty` | `sdp_RetainEmptyLED` (только при container) |
| Разрешить смешанное содержимое | `mixed` | `sdp_MixedLED` |
| Тип упаковки | `packing_pack_type` | `sdp_PackingPackTypeLED` |
| Множество биллинговых упаковок | `multiple_billing_packs` | `sdp_MultipleBillingPacksLED` (только при «Тип упаковки») |
| Транспортировочный контейнер | `transport_container` | `sdp_TransportContainerLED` |
| Хранение одного товара | `single_item` | `sdp_SingleItemLED` (только при container) |

Не реализованы (нет в руководстве 021): `sdp_BondItemID`, `sdp_KeepEmptyBondInLocLED`, `sdp_SingleAttrPerItem`, `sdp_WeightDeviation`, `sdp_WDevPercentLED`.

**Атрибуты** (`attributes[]`, `LV_PackProdAttrValue`): таблица «Атрибут (select из `LV_ProductAttributes`) / Код (readonly) / Значение (select из списка атрибута или свободный ввод) / Удалить», кнопка «Добавить атрибут». Строки заменяются целиком при сохранении; привязаны к строке `LV_StandardPackType` единицы.

## 4. Статусы и переходы

Статусов нет — справочник.

## 5. Бизнес-правила

* **Дубль кода** `unt_Code` у справочника — 409 (коллация CI: регистр не различается).
* **Тип и размерность** должны существовать в справочниках — 409.
* **Базовая единица** (`is_base`): установка снимает `unt_DefaultLED` с других единиц той же размерности и пишет `LV_Dimension.dim_BaseUnitID = unt_ID` в той же транзакции; снятие (или смена размерности у базовой) обнуляет `dim_BaseUnitID` старой размерности. Подтверждено данными: `unt_DefaultLED = 1` ровно у единиц, на которые указывает `dim_BaseUnitID` (m, m2, m3, kg). Семантика синхронизации — INFERRED (по данным, живой формы вендора нет).
* **Домен**: `unt_DomainID` / `untl_DomainID` / `sdp_DomainID` / `ppv_DomainID` при создании = `usr_DomainID` вошедшего пользователя (INFERRED: домены единиц 1/29 совпадают с доменами пользователей; у товаров принято 0 — у единиц 0 нет).
* **Строка типа упаковки**: создаётся, только если задан «Базовый тип упаковки» или есть атрибуты; если строка уже есть — обновляется всегда. У единиц без упаковочных свойств (mm, kg…) строки нет — как в данных вендора (16 строк на 28 единиц).
* **SSCC и флаги содержимого** пишутся только при «Единица хранения»; «Множество биллинговых упаковок» — только при «Тип упаковки» (гасятся на сервере).
* **Объем** вычисляется на фронтенде: прямоугольный — Д×Ш×В; цилиндрический — π×(Ш/2)²×В (INFERRED, ширина = диаметр). Пересчёт в единицу объема через коэффициенты единиц (`unt_Conversion`×10^`unt_ConvExponent`). Проверено по данным: E-PAL 1.2×0.8×0.15 м = 0.144 м³ = `sdp_Volume`. Смена формы обнуляет габариты и объем (021).
* **Удаление**: страж по 142 FK-ссылкам на `LV_Unit` (146 из foreign_keys.csv минус 4 удаляемые вместе: `LV_UnitLang`, `LV_StandardPackType.sdp_UnitID`, `LV_UnitConversion`×2). Любая ссылка (товары, остатки, документы, `LV_Dimension.dim_BaseUnitID`) — 409, ничего не удаляется. Базовую единицу нельзя удалить, пока она указана базовой в размерности. Иначе одной транзакцией удаляются: атрибуты упаковок (`LV_PackProdAttrValue` через `sdp_ID`), тип упаковки, пересчёты (`LV_UnitConversion` в обе стороны), названия (все языки), сама единица.
* Границы схем: габариты numeric(19,6) ≥0, коэффициент numeric(18,6) >0, степени/округление — int (округление 0–18), код ≤50, описание ≤64, краткое ≤8, значение атрибута ≤256.

## 6. Операции записи

Хранимых процедур вендора для единиц нет (routines.csv, VERIFIED 2026-12-24). Запись — прямым SQL в репозитории под `MSSQL_WRITE_USER` одной транзакцией (решения 2026-12-23/2026-12-24, `DECISIONS.md`); права на таблицы есть (`db_datawriter`).

| Операция | Таблицы | Побочные эффекты |
|---|---|---|
| POST /api/units | INSERT `LV_Unit`, `LV_UnitLang` (язык 4), опционально `LV_StandardPackType`, `LV_PackProdAttrValue` | при is_base — UPDATE `LV_Unit` (сброс флага у других) и `LV_Dimension.dim_BaseUnitID` |
| PUT /api/units/{id} | UPDATE тех же таблиц (upsert lang/pack, замена атрибутов) | синхронизация базовой единицы, в т.ч. обнуление указателя старой размерности |
| DELETE /api/units/{id} | DELETE `LV_PackProdAttrValue`, `LV_StandardPackType`, `LV_UnitConversion`, `LV_UnitLang`, `LV_Unit` | страж 142 ссылок → 409 |

## 7. Права доступа

Форма `LV_Form.frm_SecurityCode = 'Units'` (frm_ID = 94, VERIFIED 2026-12-24): select — чтение поиска/карточки/справочников, insert/update/delete — соответствующие операции. Категория 1 «Администратор» — 127 (полные). Без сессии — 401, без права — 403.

## 8. API

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/api/units` | поиск: `q`, `code`, `description`, `type_id`, `dimension_id`, `sort`, `direction`, `limit`/`offset`, `total` |
| GET | `/api/units/dictionaries` | `unit_types`, `dimensions`, `base_pack_types`, `geometries`, `length_units`/`volume_units`/`weight_units` (с коэффициентами), `units` (для подбора), `product_attributes` |
| GET | `/api/units/{id}` | карточка: `general`, `pack_type`, `attributes[]` |
| POST | `/api/units` | 201, тело `UnitSaveRequest` |
| PUT | `/api/units/{id}` | 200 |
| DELETE | `/api/units/{id}` | 204; 409 при ссылках |

Ошибки: 404 единицы нет; 409 дубль кода/правила/ссылки; 422 границы схем и id<1; 503 нет учётки записи/БД. Окно подбора «Единица - Поиск» в «Товар - Поиск» продолжает работать через `GET /api/products/units` (право Product).

## 9. Критерии приёмки и тесты

* pytest: маппинг карточки/справочников, дубль кода, синхронизация базовой единицы, upsert типа упаковки, замена атрибутов, страж удаления, границы схем, 404/422.
* Playwright на тестовой единице: меню «Единицы измерения» открывает поиск; фильтры; создание единицы через форму; редактирование; базовая единица; удаление; отказы 409 на используемой единице (PCS). Тестовые данные удаляются.

## 10. Открытые вопросы (NEEDS HUMAN VERIFICATION)

1. «Единица по умолчанию» из 021: отдельной колонки в `LV_Unit` нет (`unt_DefaultLED` = базовая); `COM_LogisticUnit` — логистическая единица (ресурс), не мера. Поле не реализовано.
2. Формула объема цилиндра (ширина = диаметр?) — INFERRED.
3. Семантика синхронизации `unt_DefaultLED` ↔ `dim_BaseUnitID` и домена создания — INFERRED по данным.
4. Поведение вендора при снятии признака базовой без назначения другой — принято «обнулить указатель размерности».