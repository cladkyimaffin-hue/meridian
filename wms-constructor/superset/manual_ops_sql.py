"""SQL набора данных dm_manual_ops («Не системные операции», дашборд wms-manual-ops) — данные WMS, только чтение.

ИСТОРИЯ: 2026-12-10 по ошибке была построена форма ввода данных на отдельной базе Postgres; 2026-12-11 заказчик пояснил, что таблица должна ОТОБРАЖАТЬ
уже введённые данные из таблиц MSSQL (WMS), а не принимать ввод, и всё построенное откатили (архив отката лежал в /tmp, дамп — в закрытом каталоге).

Определение заказчика: «не системные» операции — проверка товара через операцию, проверка ячеек, инвентаризация (процессы заложены в WMS).
Сейчас в WMS есть данные ТОЛЬКО по инвентаризации (модуль подсчёта: LV_CountPlan, LV_CountPlanLocation, LV_Count, LV_CountStock); «Проверка отбираемого»
в WMS есть как тип операции, но записей нет (0), отдельной «проверки ячеек» не найдено. Позже эти источники добавятся в SQL через UNION ALL.

ДОПУЩЕНИЯ (заказчик 2026-12-11: «сделай пока как знаешь», названы ему):
  строка = ОДИН ПЛАН ПОДСЧЁТА (инвентаризация целиком); «Тип операции» = «Инвентаризация»; «Номер плана» добавлен первым (нужен для опознания и чтобы одинаковые строки
  не склеивались в сыром режиме Superset), в шаблоне заказчика его нет;
  «Исполнитель», «Дополнительный сотрудник 1», «Дополнительный сотрудник 2» — разные сотрудники, вносившие подсчёты плана, по порядку первого подсчёта
  (цепочка передачи: начал, передал второму, тот третьему); LV_Count.cnt_EmployeeID — это COM_Employee.emp_ID;
  «Статус» — статус плана (LV_ProgressStatus: 2 «В работе», 3 «Выполнен»); «Владелец товара» — владелец остатка подсчитанных товаров (у товара в WMS поля владельца нет), а если остатка нет и в WMS ровно один владелец — он;
  начало — самое раннее из известных времён (время начала плана, если оно с временем, и первый подсчёт), конец — только у выполненных: самое позднее из времени окончания плана
  (если с временем) и последнего подсчёта; даты плана часто только датой (00:00) — тогда используется время подсчётов; «Период» — от начала до конца, текст чч:мм:сс.
Даты и время — текст (ГГГГ-ММ-ДД, чч:мм:сс), московское время, как в WMS. Superset оборачивает запрос в FROM (...), поэтому здесь нет WITH и ORDER BY верхнего уровня.
"""

COLUMNS = ["Номер плана", "Тип операции", "Исполнитель", "Владелец товара", "Статус", "Дата начала", "Время начала", "Дата окончания", "Время окончания",
           "Период", "Дополнительный сотрудник 1", "Дополнительный сотрудник 2"]

SQL = """
SELECT
  p.cpn_code AS [Номер плана],
  N'Инвентаризация' AS [Тип операции],
  ISNULL(emp.e1, N'') AS [Исполнитель],
  ISNULL(own.nm, ISNULL(solo.nm, N'')) AS [Владелец товара],
  ISNULL(m.msg_Greek, N'') AS [Статус],
  ISNULL(CONVERT(varchar(10), tt.t_start, 120), '') AS [Дата начала],
  ISNULL(CONVERT(varchar(8), tt.t_start, 108), '') AS [Время начала],
  ISNULL(CONVERT(varchar(10), tt.t_end, 120), '') AS [Дата окончания],
  ISNULL(CONVERT(varchar(8), tt.t_end, 108), '') AS [Время окончания],
  CASE WHEN pp.sec IS NULL OR pp.sec < 0 THEN ''
       ELSE CASE WHEN pp.sec / 3600 < 10 THEN '0' ELSE '' END + CAST(pp.sec / 3600 AS varchar(10)) + ':'
            + RIGHT('0' + CAST(pp.sec % 3600 / 60 AS varchar(2)), 2) + ':' + RIGHT('0' + CAST(pp.sec % 60 AS varchar(2)), 2) END AS [Период],
  ISNULL(emp.e2, N'') AS [Дополнительный сотрудник 1],
  ISNULL(emp.e3, N'') AS [Дополнительный сотрудник 2]
FROM dbo.LV_CountPlan p
LEFT JOIN dbo.LV_ProgressStatus ps ON ps.pst_ID = p.cpn_StatusID
LEFT JOIN dbo.LV_Messages m ON m.msg_code = ps.pst_MessageCode AND m.msg_languageID = 4
OUTER APPLY (SELECT MIN(c.cnt_CreateDate) AS t0, MAX(c.cnt_CreateDate) AS t1
             FROM dbo.LV_Count c JOIN dbo.LV_CountPlanLocation l ON l.clc_ID = c.cnt_CountPlanLocID
             WHERE l.clc_CountPlanID = p.cpn_ID) cc
OUTER APPLY (SELECT MAX(CASE WHEN y.rn = 1 THEN y.nm END) AS e1, MAX(CASE WHEN y.rn = 2 THEN y.nm END) AS e2, MAX(CASE WHEN y.rn = 3 THEN y.nm END) AS e3
             FROM (SELECT x.nm, ROW_NUMBER() OVER (ORDER BY x.t, x.emp_id) AS rn
                   FROM (SELECT c.cnt_EmployeeID AS emp_id, MIN(c.cnt_CreateDate) AS t,
                                MAX(LTRIM(RTRIM(ISNULL(pe.per_LastName, N'') + N' ' + ISNULL(pe.per_FirstName, N'')))) AS nm
                         FROM dbo.LV_Count c
                         JOIN dbo.LV_CountPlanLocation l ON l.clc_ID = c.cnt_CountPlanLocID
                         LEFT JOIN dbo.COM_Employee e ON e.emp_ID = c.cnt_EmployeeID
                         LEFT JOIN dbo.COM_Person pe ON pe.per_ID = e.emp_PersonID
                         WHERE l.clc_CountPlanID = p.cpn_ID AND c.cnt_EmployeeID IS NOT NULL
                         GROUP BY c.cnt_EmployeeID) x) y) emp
OUTER APPLY (SELECT TOP 1 ISNULL(NULLIF(c1.cmp_ShortName, ''), ISNULL(NULLIF(c1.cmp_FullName, ''), d.dep_Code)) AS nm
             FROM dbo.LV_CountStock cs
             JOIN dbo.LV_Count c ON c.cnt_ID = cs.csk_CountID
             JOIN dbo.LV_CountPlanLocation l ON l.clc_ID = c.cnt_CountPlanLocID
             JOIN dbo.LV_Stock s ON s.stk_ProductID = cs.csk_ProductID
             JOIN dbo.LV_Depositor d ON d.dep_ID = s.stk_DepositorID
             LEFT JOIN dbo.LV_Company c1 ON c1.cmp_ID = d.dep_CompanyID
             WHERE l.clc_CountPlanID = p.cpn_ID ORDER BY 1) own
OUTER APPLY (SELECT TOP 1 ISNULL(NULLIF(c2.cmp_ShortName, ''), ISNULL(NULLIF(c2.cmp_FullName, ''), d2.dep_Code)) AS nm
             FROM dbo.LV_Depositor d2 LEFT JOIN dbo.LV_Company c2 ON c2.cmp_ID = d2.dep_CompanyID
             WHERE (SELECT COUNT(*) FROM dbo.LV_Depositor) = 1) solo   -- запасной вариант: в WMS один владелец, значит владелец всего — он
OUTER APPLY (SELECT CASE WHEN p.cpn_StartDate IS NOT NULL AND CAST(p.cpn_StartDate AS time) <> '00:00:00' THEN p.cpn_StartDate END AS ps,
                    CASE WHEN p.cpn_EndDate IS NOT NULL AND CAST(p.cpn_EndDate AS time) <> '00:00:00' THEN p.cpn_EndDate END AS pe) pd
OUTER APPLY (SELECT CASE WHEN pd.ps IS NOT NULL AND (cc.t0 IS NULL OR pd.ps < cc.t0) THEN pd.ps ELSE ISNULL(cc.t0, p.cpn_CreateDate) END AS t_start,
                    CASE WHEN p.cpn_StatusID = 3 THEN CASE WHEN pd.pe IS NOT NULL AND (cc.t1 IS NULL OR pd.pe > cc.t1) THEN pd.pe ELSE cc.t1 END END AS t_end) tt
OUTER APPLY (SELECT DATEDIFF(second, tt.t_start, tt.t_end) AS sec) pp
"""
