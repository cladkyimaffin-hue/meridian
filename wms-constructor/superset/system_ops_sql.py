"""SQL набора данных dm_system_ops («Системные операции», дашборд wms-system-ops).

Таблица: ПО ОДНОЙ СТРОКЕ НА СПИСОК ЗАДАНИЙ ОТБОРА (документ PKL или PKF), шаблон заказчика «Отчёт по системным операциям», 21 столбец.
ДОПОЛНЕНО 2026-12-09 (решение заказчика «приёмку в эту же таблицу»): к спискам отбора добавлены ПРИХОДЫ — по одной строке на приход (SQL_RECEIPTS ниже,
объединение UNION ALL в SQL). Берутся приходы «Выполнен», «В работе», «Приостановлен» (262 из 301; «Отменен» и «В ожидании» не считаем операцией — допущение,
названо заказчику). Для прихода: «Номер PKL/PKF» и «Тип списка» пусты, «Код прихода» — номер прихода, «Код 1С» — он же, если есть во входящем заголовке из 1С
(MRDN_Exchange.IFC_ImportReceiptHeader, совпадает с rct_Code), «Клиент заказа» — поставщик, «Исполнитель» — фактические исполнители (rce_ActualLED = 1),
«Кол-во штук» — сумма фактического количества позиций (единицы разные: штуки, пары, метры), «Период» — от первой до последней записи журнала по приходу.
Абзацы ниже про «пока только отбор» и «Код прихода пуст» устарели.
Решения заказчика 2026-12-08: PKL (Picking List) — отбор мелкого товара в зоне А, PKF — отбор паллетами и коробами с агрегацией;
системные операции — отбор по строкам и приёмка; сейчас сделан ОТБОР (191 список), приёмка (приходы) — отдельным шагом позже,
поэтому «Код прихода» пока пуст; принятые допущения (названы заказчику): одна строка на документ, «Тип списка» = PKL или PKF,
«Тип операций» — тип транзакции (Отбор), «Дата в вода» = «Дата ввода» (дата ввода заказа), «Период» — длительность.

Откуда что (проверено на данных 2026-12-08):
  список — LV_TaskList (tkl_Code = номер PKL/PKF); строки — число заданий списка (LV_Task); штуки — сумма oss_QuantitySU из LV_OrderShipItemStock
    (у PKF задание «1» = несколько штук), если связи с заказом нет — сумма количества заданий;
  заказ — через LV_OrderShipItemStock → LV_OrderShipItem → LV_OrderShipment (у списка не больше одного заказа; у 13 списков заказа нет — столбцы заказа пусты);
  «Код 1С» — ord_CustomerOrderCode (код заказа клиента, по нему же идёт «Сверка расхода с 1С»), «Код расхода» — ord_Code;
  исполнитель — tsk_ActualUserID это COM_Employee.emp_ID → COM_Person (имя и фамилия), у списка один исполнитель;
  начало и конец — журнал LV_Log (log_StartDateTime, log_DateTime) по заданиям списка; если журнала нет (1 список из 191) — даты самого списка;
  «Период» — от начала до конца (журнал хранит длительности в миллисекундах, VERIFIED), текст чч:мм:сс.

Названия 21 столбца — по шаблону с правками: «Номер PKL\\PKF» → «Номер PKL/PKF» (обратная косая в имени столбца опасна), второй «Клиент» →
«Клиент заказа» (имена столбцов набора должны быть разными; первый «Клиент» — владелец товара, второй — получатель по заказу),
«Дата в вода» → «Дата ввода», «кол-во …» → «Кол-во …».
Даты и время — текст (ГГГГ-ММ-ДД, чч:мм:сс): так сортируется правильно и не зависит от часового пояса.

Ограничения SQL Server (PITFALLS, группа В): Superset оборачивает запрос в FROM (...), поэтому здесь нет WITH и ORDER BY.
"""

COLUMNS = ["Склад", "Клиент", "Номер PKL/PKF", "Дата создания", "Тип операций", "Тип списка", "Кол-во строк", "Кол-во штук", "Исполнитель",
           "Код прихода", "Код расхода", "Дата ввода", "Код 1С", "Плановая дата отгрузки", "Тип расходного заказа", "Клиент заказа",
           "Дата начала", "Время начала", "Дата окончания", "Время окончания", "Период"]   # порядок как в шаблоне заказчика

SQL_PICKING = """
SELECT
  ISNULL(NULLIF(LTRIM(RTRIM(ls.los_Description)), ''), ISNULL(ls.los_Code, '')) AS [Склад],
  ISNULL(NULLIF(c1.cmp_ShortName, ''), ISNULL(NULLIF(c1.cmp_FullName, ''), ISNULL(d.dep_Code, ''))) AS [Клиент],
  l.tkl_Code AS [Номер PKL/PKF],
  CONVERT(varchar(16), l.tkl_CreateDate, 120) AS [Дата создания],
  ISNULL(m.msg_Greek, '') AS [Тип операций],
  LEFT(l.tkl_Code, 3) AS [Тип списка],
  ISNULL(tk.n, 0) AS [Кол-во строк],
  CAST(ISNULL(sq.su, tk.qty) AS float) AS [Кол-во штук],
  ISNULL(emp.nm, N'') AS [Исполнитель],
  '' AS [Код прихода],
  ISNULL(o.ord_Code, '') AS [Код расхода],
  ISNULL(CONVERT(varchar(16), o.ord_InputDate, 120), '') AS [Дата ввода],
  ISNULL(NULLIF(LTRIM(RTRIM(o.ord_CustomerOrderCode)), ''), '') AS [Код 1С],
  ISNULL(CONVERT(varchar(10), o.ord_ExpShipDate, 120), '') AS [Плановая дата отгрузки],
  ISNULL(LTRIM(RTRIM(ot.ort_Description)), N'') AS [Тип расходного заказа],
  ISNULL(NULLIF(c2.cmp_FullName, ''), ISNULL(c2.cmp_ShortName, ISNULL(u.cus_Code, N''))) AS [Клиент заказа],
  ISNULL(CONVERT(varchar(10), tt.t_start, 120), '') AS [Дата начала],
  ISNULL(CONVERT(varchar(8), tt.t_start, 108), '') AS [Время начала],
  ISNULL(CONVERT(varchar(10), tt.t_end, 120), '') AS [Дата окончания],
  ISNULL(CONVERT(varchar(8), tt.t_end, 108), '') AS [Время окончания],
  CASE WHEN pp.sec IS NULL OR pp.sec < 0 THEN ''
       ELSE CASE WHEN pp.sec / 3600 < 10 THEN '0' ELSE '' END + CAST(pp.sec / 3600 AS varchar(10)) + ':'
            + RIGHT('0' + CAST(pp.sec % 3600 / 60 AS varchar(2)), 2) + ':' + RIGHT('0' + CAST(pp.sec % 60 AS varchar(2)), 2) END AS [Период]
FROM dbo.LV_TaskList l
LEFT JOIN dbo.COM_LogisticSite ls ON ls.los_ID = l.tkl_LogisticSiteID
LEFT JOIN dbo.LV_TransactionType t ON t.trt_ID = l.tkl_TransactionTypeID
LEFT JOIN dbo.LV_Messages m ON m.msg_code = t.trt_MessageCode AND m.msg_languageID = 4
OUTER APPLY (SELECT COUNT(*) AS n, SUM(k.tsk_Quantity) AS qty, MAX(k.tsk_DepositorID) AS dep_id
             FROM dbo.LV_Task k WHERE k.tsk_TaskListID = l.tkl_ID) tk
OUTER APPLY (SELECT SUM(os.oss_QuantitySU) AS su FROM dbo.LV_OrderShipItemStock os WHERE os.oss_TaskListID = l.tkl_ID) sq
OUTER APPLY (SELECT TOP 1 sh.ost_OrderID AS oid
             FROM dbo.LV_OrderShipItemStock os
             JOIN dbo.LV_OrderShipItem si ON si.osi_ID = os.oss_OrderShipItemID
             JOIN dbo.LV_OrderShipment sh ON sh.ost_ID = si.osi_OrderShipmentID
             WHERE os.oss_TaskListID = l.tkl_ID ORDER BY sh.ost_OrderID) x
LEFT JOIN dbo.LV_Order o ON o.ord_ID = x.oid
LEFT JOIN dbo.LV_OrderType ot ON ot.ort_ID = o.ord_TypeID
LEFT JOIN dbo.LV_Customer u ON u.cus_ID = o.ord_CustomerID
LEFT JOIN dbo.LV_Company c2 ON c2.cmp_ID = u.cus_CompanyID
LEFT JOIN dbo.LV_Depositor d ON d.dep_ID = ISNULL(o.ord_DepositorID, tk.dep_id)
LEFT JOIN dbo.LV_Company c1 ON c1.cmp_ID = d.dep_CompanyID
OUTER APPLY (SELECT TOP 1 LTRIM(RTRIM(ISNULL(p.per_LastName, N'') + N' ' + ISNULL(p.per_FirstName, N''))) AS nm
             FROM dbo.LV_Task k3
             JOIN dbo.COM_Employee e ON e.emp_ID = k3.tsk_ActualUserID
             JOIN dbo.COM_Person p ON p.per_ID = e.emp_PersonID
             WHERE k3.tsk_TaskListID = l.tkl_ID AND k3.tsk_ActualUserID IS NOT NULL) emp
OUTER APPLY (SELECT MIN(g.log_StartDateTime) AS t_start, MAX(g.log_DateTime) AS t_end
             FROM dbo.LV_Task k2
             JOIN dbo.LV_Log g ON g.log_TaskCode = k2.tsk_Code AND g.log_TransactionTypeID = l.tkl_TransactionTypeID
             WHERE k2.tsk_TaskListID = l.tkl_ID) lg
OUTER APPLY (SELECT ISNULL(lg.t_start, l.tkl_CreateDate) AS t_start, ISNULL(lg.t_end, l.tkl_CompleteDate) AS t_end) tt
OUTER APPLY (SELECT DATEDIFF(second, tt.t_start, tt.t_end) AS sec) pp
"""

SQL_RECEIPTS = """
SELECT
  ISNULL(NULLIF(LTRIM(RTRIM(ls.los_Description)), ''), ISNULL(ls.los_Code, '')) AS [Склад],
  ISNULL(NULLIF(c1.cmp_ShortName, ''), ISNULL(NULLIF(c1.cmp_FullName, ''), ISNULL(d.dep_Code, ''))) AS [Клиент],
  '' AS [Номер PKL/PKF],
  ISNULL(CONVERT(varchar(16), r.rct_InputDate, 120), '') AS [Дата создания],
  ISNULL(m.msg_Greek, '') AS [Тип операций],
  '' AS [Тип списка],
  ISNULL(it.n, 0) AS [Кол-во строк],
  CAST(ISNULL(it.qty, 0) AS float) AS [Кол-во штук],
  ISNULL(emp.nm, N'') AS [Исполнитель],
  r.rct_Code AS [Код прихода],
  '' AS [Код расхода],
  ISNULL(CONVERT(varchar(16), r.rct_InputDate, 120), '') AS [Дата ввода],
  ISNULL(h.code_1c, '') AS [Код 1С],
  '' AS [Плановая дата отгрузки],
  '' AS [Тип расходного заказа],
  ISNULL(NULLIF(c2.cmp_FullName, ''), ISNULL(c2.cmp_ShortName, ISNULL(s.spl_Code, N''))) AS [Клиент заказа],
  ISNULL(CONVERT(varchar(10), tt.t_start, 120), '') AS [Дата начала],
  ISNULL(CONVERT(varchar(8), tt.t_start, 108), '') AS [Время начала],
  ISNULL(CONVERT(varchar(10), tt.t_end, 120), '') AS [Дата окончания],
  ISNULL(CONVERT(varchar(8), tt.t_end, 108), '') AS [Время окончания],
  CASE WHEN pp.sec IS NULL OR pp.sec < 0 THEN ''
       ELSE CASE WHEN pp.sec / 3600 < 10 THEN '0' ELSE '' END + CAST(pp.sec / 3600 AS varchar(10)) + ':'
            + RIGHT('0' + CAST(pp.sec % 3600 / 60 AS varchar(2)), 2) + ':' + RIGHT('0' + CAST(pp.sec % 60 AS varchar(2)), 2) END AS [Период]
FROM dbo.LV_Receipt r
LEFT JOIN dbo.COM_LogisticSite ls ON ls.los_ID = r.rct_LogisticSiteID
LEFT JOIN dbo.LV_TransactionType t ON t.trt_ID = 16
LEFT JOIN dbo.LV_Messages m ON m.msg_code = t.trt_MessageCode AND m.msg_languageID = 4
LEFT JOIN dbo.LV_Depositor d ON d.dep_ID = r.rct_DepositorID
LEFT JOIN dbo.LV_Company c1 ON c1.cmp_ID = d.dep_CompanyID
LEFT JOIN dbo.LV_Supplier s ON s.spl_ID = r.rct_SupplierID
LEFT JOIN dbo.LV_Company c2 ON c2.cmp_ID = s.spl_CompanyID
OUTER APPLY (SELECT COUNT(*) AS n, SUM(i.rci_ActQuantity) AS qty FROM dbo.LV_ReceiptItem i WHERE i.rci_ReceiptID = r.rct_ID) it
OUTER APPLY (SELECT TOP 1 h0.ReceiptCode AS code_1c FROM MRDN_Exchange.dbo.IFC_ImportReceiptHeader h0
             WHERE h0.ReceiptCode COLLATE DATABASE_DEFAULT = r.rct_Code COLLATE DATABASE_DEFAULT) h
OUTER APPLY (SELECT STUFF((SELECT ', ' + x.nm FROM (SELECT DISTINCT LTRIM(RTRIM(ISNULL(p.per_LastName, N'') + N' ' + ISNULL(p.per_FirstName, N''))) AS nm
                           FROM dbo.LV_ReceiptEmployee re
                           JOIN dbo.COM_Employee e ON e.emp_ID = re.rce_EmployeeID
                           JOIN dbo.COM_Person p ON p.per_ID = e.emp_PersonID
                           WHERE re.rce_ReceiptID = r.rct_ID AND re.rce_ActualLED = 1) x
                     ORDER BY x.nm FOR XML PATH(''), TYPE).value('.', 'nvarchar(max)'), 1, 2, N'') AS nm) emp
OUTER APPLY (SELECT MIN(ISNULL(g.log_StartDateTime, g.log_DateTime)) AS t_start, MAX(g.log_DateTime) AS t_end
             FROM dbo.LV_Log g WHERE g.log_ReceiptID = r.rct_ID) lg
OUTER APPLY (SELECT lg.t_start AS t_start, ISNULL(lg.t_end, r.rct_ActualDate) AS t_end) tt
OUTER APPLY (SELECT DATEDIFF(second, tt.t_start, tt.t_end) AS sec) pp
WHERE r.rct_ProgressID IN (2, 3, 5)
"""

SQL = SQL_PICKING.strip() + "\nUNION ALL\n" + SQL_RECEIPTS.strip() + "\n"
