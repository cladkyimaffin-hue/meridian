"""SQL набора данных dm_cell_slice («Срез по ячейкам», дашборд wms-cell-slice).

Что за таблица: ПО ОДНОЙ СТРОКЕ НА ПАРУ «ячейка + товар» (шаблон заказчика «Отчёт срез по ячейкам», 21 столбец).
Пустая ячейка — одна строка без товара; в ячейке с несколькими товарами — по строке на товар.
Решения заказчика 2026-12-08: «Подсекция» — последняя цифра адреса полки и стеллажа (A02-21-3-1 -> 1);
«Владелец» — из остатка; «Тип ячейки» — система хранения; «Отбор/Хранение» — тип отбора ячейки;
объём и вес тары как в базе (нет данных -> 0); тестовые данные не делаем.

Названия 21 столбца — по шаблону заказчика с двумя правками орфографии/регистра (названы в отчёте):
«Заполненость» -> «Заполненность», «ед.измер» -> «Ед. измер.», остальные — с заглавной буквы.
Это настоящие имена столбцов набора (русские, как у «Задач склада»): в таблице и в выгрузке в Excel те же заголовки.
Служебные английские столбцы cell_id и occupied нужны графикам (считать ячейки, а не строки) и в таблицу не выводятся.

Ограничения SQL Server (PITFALLS, группа В): Superset оборачивает запрос в FROM (...), поэтому здесь нет WITH и ORDER BY.
Пересобирается из LV_* только на чтение.
"""

_LOCK_FIX = ("REPLACE(REPLACE(REPLACE(REPLACE(REPLACE((lr.llr_Description COLLATE Cyrillic_General_CS_AS), "
             "N'ЗанЯта', N'Занята'), N'ИнвентаризациЯ', N'Инвентаризация'), N'ТехнологическаЯ', N'Технологическая'), "
             "N'ХозЯйственные', N'Хозяйственные'), N'хранениЯ', N'хранения')")   # порча «я» в справочнике; та же замена, что в «Местах хранения»

COLUMNS = ["Владелец", "Ячейка", "Ряд", "Секция", "Уровень", "Подсекция", "Тип ячейки", "Отбор/Хранение", "Заполненность",
           "Причины блокировки", "Ширина", "Длина", "Высота", "Ед. измер.", "Объём", "Вес", "Объём тары", "Вес тары",
           "Кол-во артикулов", "Код товара", "Наименование товара"]   # порядок как в шаблоне заказчика

SQL = f"""
SELECT
  ISNULL(NULLIF(c.cmp_ShortName, ''), ISNULL(NULLIF(c.cmp_FullName, ''), ISNULL(d.dep_Code, ''))) AS [Владелец],
  l.loc_Code AS [Ячейка],
  ISNULL(l.loc_SectorCode, '') AS [Ряд],
  ISNULL(l.loc_ColumnCode, '') AS [Секция],
  ISNULL(l.loc_LevelCode, '') AS [Уровень],
  CASE WHEN st.sts_Code IN ('SHELF', 'ST') AND CHARINDEX('-', l.loc_Code) > 0
       THEN RIGHT(l.loc_Code, CHARINDEX('-', REVERSE(l.loc_Code)) - 1) ELSE '' END AS [Подсекция],
  ISNULL(st.sts_Description, '') AS [Тип ячейки],
  ISNULL(mpk.msg_Greek, '') AS [Отбор/Хранение],
  ISNULL(mcs.msg_Greek, '') AS [Заполненность],
  CASE WHEN l.loc_LockLED = 1 THEN ISNULL({_LOCK_FIX}, N'') ELSE N'' END AS [Причины блокировки],
  CAST(ISNULL(l.loc_Width, 0) AS float) AS [Ширина],
  CAST(ISNULL(l.loc_Length, 0) AS float) AS [Длина],
  CAST(ISNULL(l.loc_Height, 0) AS float) AS [Высота],
  ISNULL(CASE ul.unt_Code WHEN 'm' THEN N'м' ELSE ul.unt_Code END, N'') + N' / '
    + ISNULL(CASE uv.unt_Code WHEN 'm3' THEN N'м³' ELSE uv.unt_Code END, N'') + N' / '
    + ISNULL(CASE uw.unt_Code WHEN 'kg' THEN N'кг' ELSE uw.unt_Code END, N'') AS [Ед. измер.],
  CAST(ISNULL(l.loc_Volume, 0) AS float) AS [Объём],
  CAST(ISNULL(l.loc_MaxWeight, 0) AS float) AS [Вес],
  CAST(ISNULL(t.vol, 0) AS float) AS [Объём тары],
  CAST(ISNULL(t.dead_w, 0) AS float) AS [Вес тары],
  ISNULL(sc.n, 0) AS [Кол-во артикулов],
  ISNULL(p.prd_PrimaryCode, '') AS [Код товара],
  ISNULL(pl.prdl_Description, '') AS [Наименование товара],
  l.loc_ID AS cell_id,
  CASE WHEN sc.n > 0 THEN 1 ELSE 0 END AS occupied
FROM dbo.LV_Location l
LEFT JOIN dbo.LV_StorageSystems st ON st.sts_ID = l.loc_StorageSystemID
LEFT JOIN dbo.LV_LocPickingType pk ON pk.lpk_ID = l.loc_PickingTypeID
LEFT JOIN dbo.LV_Messages mpk ON mpk.msg_code = pk.lpk_MessageCode AND mpk.msg_languageID = 4
LEFT JOIN dbo.LV_CapacityStatus cs ON cs.cst_ID = l.loc_CapacityStatusID
LEFT JOIN dbo.LV_Messages mcs ON mcs.msg_code = cs.cst_MessageCode AND mcs.msg_languageID = 4
LEFT JOIN dbo.LV_LocLockReason lr ON lr.llr_ID = l.loc_LockReasonID
LEFT JOIN dbo.LV_Unit ul ON ul.unt_ID = l.loc_LengthUnitID
LEFT JOIN dbo.LV_Unit uv ON uv.unt_ID = l.loc_VolumeUnitID
LEFT JOIN dbo.LV_Unit uw ON uw.unt_ID = l.loc_WeightUnitID
LEFT JOIN (SELECT s.stk_LocationID AS loc_id, s.stk_ProductID AS prd_id, MIN(s.stk_DepositorID) AS dep_id
           FROM dbo.LV_Stock s GROUP BY s.stk_LocationID, s.stk_ProductID) g ON g.loc_id = l.loc_ID
LEFT JOIN (SELECT stk_LocationID AS loc_id, COUNT(DISTINCT stk_ProductID) AS n
           FROM dbo.LV_Stock GROUP BY stk_LocationID) sc ON sc.loc_id = l.loc_ID
LEFT JOIN dbo.LV_Product p ON p.prd_ID = g.prd_id
LEFT JOIN dbo.LV_ProductLang pl ON pl.prdl_ProductID = p.prd_ID AND pl.prdl_LanguageID = 4
LEFT JOIN dbo.LV_Depositor d ON d.dep_ID = g.dep_id
LEFT JOIN dbo.LV_Company c ON c.cmp_ID = d.dep_CompanyID
OUTER APPLY (SELECT SUM(k.stc_Volume) AS vol, SUM(k.stc_DeadWeight) AS dead_w
             FROM (SELECT DISTINCT s2.stk_ContainerID AS cid FROM dbo.LV_Stock s2
                   WHERE s2.stk_LocationID = l.loc_ID AND s2.stk_ProductID = g.prd_id AND s2.stk_ContainerID IS NOT NULL) x
             JOIN dbo.LV_StockContainer k ON k.stc_ID = x.cid) t
"""
