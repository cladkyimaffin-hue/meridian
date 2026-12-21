# Тема: access (создано tools/export_schema.py)

Шаблоны имён: `LV_User*`, `LV_Form*`, `COM_Employee*`, `COM_Person*`, `COM_LSUserAccess*`, `COM_LogisticSite*`. Таблиц: 15. Данные не читались; только структура.

## dbo.COM_Employee

Строк (оценка по sys.partitions): 9. Первичный ключ: `emp_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `emp_ID` | int | нет |  |
| `emp_PersonID` | int | да |  |
| `emp_HireDate` | datetime | да |  |
| `emp_ActiveLED` | int | да |  |
| `emp_DepartmentID` | int | да |  |
| `emp_LogisticUnitID` | int | да |  |
| `emp_WorkTimeModelID` | int | да |  |
| `emp_Card` | varchar(20) | да |  |
| `emp_Salary` | numeric(18,3) | да |  |
| `emp_WorkHoursPerWeek` | numeric(18,3) | да |  |
| `emp_HourlyRate` | numeric(18,3) | да |  |
| `emp_DomainID` | int | да |  |

Ссылается на:
- `emp_DepartmentID` → `dbo.LV_CompanyDepartment`(`cmd_ID`)
- `emp_LogisticUnitID` → `dbo.COM_LogisticUnit`(`lou_ID`)
- `emp_PersonID` → `dbo.COM_Person`(`per_ID`)

На неё ссылаются:
- `dbo.COM_EmployeesByGroup`(`ebg_EmployeeID`) → `emp_ID`
- `dbo.COM_EmployeesByTeam`(`ebt_EmployeeID`) → `emp_ID`
- `dbo.COM_LotGenealogy`(`lge_ResponsibleID`) → `emp_ID`
- `dbo.COM_SkillsByEmployee`(`ske_EmployeeID`) → `emp_ID`
- `dbo.FSM_ActivityResult`(`atr_ResponsibleID`) → `emp_ID`
- `dbo.FSM_AuditorsByAuditPlan`(`abp_InternalAuditorID`) → `emp_ID`
- `dbo.FSM_AuditorsByAudit`(`aba_InternalAuditorID`) → `emp_ID`
- `dbo.FSM_CheckObject`(`cho_EmployeeID`) → `emp_ID`
- `dbo.FSM_CheckPoint`(`chp_ResponsibleEmployeeID`) → `emp_ID`
- `dbo.FSM_CheckPoint`(`chp_SupervisingEmployeeID`) → `emp_ID`
- `dbo.FSM_PRP_JobObject`(`joo_EmployeeID`) → `emp_ID`
- `dbo.FSM_PRP_Job`(`job_ResponsibleEmployeeID`) → `emp_ID`
- `dbo.FSM_PRP_Job`(`job_SupervisingEmployeeID`) → `emp_ID`
- `dbo.FSM_ParticipantsBySeminar`(`pbs_EmployeeID`) → `emp_ID`
- `dbo.FSM_Test`(`tst_EmployeeID`) → `emp_ID`
- `dbo.LV_ClarkUser`(`clu_UserID`) → `emp_ID`
- `dbo.LV_CompanyDepartment`(`cmd_ResponsibleEmployeeID`) → `emp_ID`
- `dbo.LV_Count`(`cnt_EmployeeID`) → `emp_ID`
- `dbo.LV_MachineUser`(`mnu_UserID`) → `emp_ID`
- `dbo.LV_MissingStockLog`(`msl_EmployeeID`) → `emp_ID`
- `dbo.LV_RFUser`(`rfu_UserID`) → `emp_ID`
- `dbo.LV_ReceiptEmployee`(`rce_EmployeeID`) → `emp_ID`
- `dbo.LV_ReturnEmployee`(`ree_EmployeeID`) → `emp_ID`
- `dbo.LV_Task`(`tsk_ActualUserID`) → `emp_ID`
- `dbo.LV_Task`(`tsk_ExpUserID`) → `emp_ID`
- `dbo.PRO_InventoryLogProduction`(`ilp_ResponsibleID`) → `emp_ID`

## dbo.COM_EmployeeGroup

Строк (оценка по sys.partitions): 3. Первичный ключ: `egr_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `egr_ID` | int | нет |  |
| `egr_Code` | varchar(10) | да |  |
| `egr_Name` | varchar(64) | да |  |
| `egr_LogisticSiteID` | int | да |  |
| `egr_DomainID` | int | да |  |

На неё ссылаются:
- `dbo.COM_EmployeesByGroup`(`ebg_GroupID`) → `egr_ID`
- `dbo.COM_OperationsByGroup`(`obg_GroupID`) → `egr_ID`

## dbo.COM_EmployeesByGroup

Строк (оценка по sys.partitions): 8. Первичный ключ: `ebg_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `ebg_ID` | int | нет |  |
| `ebg_GroupID` | int | да |  |
| `ebg_EmployeeID` | int | да |  |
| `ebg_DomainID` | int | да |  |

Ссылается на:
- `ebg_EmployeeID` → `dbo.COM_Employee`(`emp_ID`)
- `ebg_GroupID` → `dbo.COM_EmployeeGroup`(`egr_ID`)

## dbo.COM_LogisticSite

Строк (оценка по sys.partitions): 1. Первичный ключ: `los_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `los_ID` | int | нет |  |
| `los_CompanyID` | int | да |  |
| `los_Code` | varchar(10) | да |  |
| `los_Description` | varchar(50) | да |  |
| `los_Memo` | varchar(255) | да |  |
| `los_Address` | varchar(64) | да |  |
| `los_Area` | varchar(32) | да |  |
| `los_City` | varchar(32) | да |  |
| `los_CountryID` | int | да |  |
| `los_ZipCode` | varchar(10) | да |  |
| `los_Phone` | varchar(24) | да |  |
| `los_Fax` | varchar(24) | да |  |
| `los_WMSLogisticUnitID` | int | да |  |
| `los_DomainID` | int | да |  |
| `los_x` | varchar(32) | да |  |
| `los_y` | varchar(32) | да |  |
| `los_AddressNotes` | nvarchar(50) | да |  |
| `los_CountryStateID` | int | да |  |
| `los_AddressClassID` | int | да |  |
| `los_EmergencyPersonID` | int | да |  |
| `los_EmergencyPhone` | nvarchar(24) | да |  |
| `los_EmergencyTitle` | nvarchar(100) | да |  |
| `los_InfMatPersonID` | int | да |  |
| `los_InfMatPhone` | nvarchar(24) | да |  |
| `los_InfMatTitle` | nvarchar(100) | да |  |
| `los_CurrencyID` | int | да |  |

Ссылается на:
- `los_CompanyID` → `dbo.LV_Company`(`cmp_ID`)
- `los_CountryStateID` → `dbo.LV_CountryState`(`cst_ID`)
- `los_CurrencyID` → `dbo.COM_Currency`(`cry_ID`)
- `los_EmergencyPersonID` → `dbo.COM_Person`(`per_ID`)
- `los_InfMatPersonID` → `dbo.COM_Person`(`per_ID`)
- `los_WMSLogisticUnitID` → `dbo.COM_LogisticUnit`(`lou_ID`)

На неё ссылаются:
- `dbo.BI_MSRByDimension`(`msb_LogisticSiteID`) → `los_ID`
- `dbo.BI_MeasurementDepLS`(`mdl_LogisticSiteID`) → `los_ID`
- `dbo.BI_PNLMsrByDimension`(`pmr_LogisticSiteID`) → `los_ID`
- `dbo.BI_PriceListDepositorLS`(`pdl_LogisticSiteID`) → `los_ID`
- `dbo.BI_ServiceContract`(`svc_LogisticSiteID`) → `los_ID`
- `dbo.BI_WorkOrder`(`woo_LogisticSiteID`) → `los_ID`
- `dbo.COM_FormReportLS`(`frl_LogisticSiteID`) → `los_ID`
- `dbo.COM_LSPackSingleAttribute`(`lpa_LogisticSiteID`) → `los_ID`
- `dbo.COM_LSParameters`(`lpm_LogisticSiteID`) → `los_ID`
- `dbo.COM_LSUserAccess`(`lua_LogisticSiteID`) → `los_ID`
- `dbo.COM_LogisticUnit`(`lou_LogisticSiteID`) → `los_ID`
- `dbo.CT_CargoOrder`(`cor_LogisticSiteID`) → `los_ID`
- `dbo.CT_CargoReceipt`(`cro_LogisticSiteID`) → `los_ID`
- `dbo.CT_LSParameters`(`clp_LogisticSiteID`) → `los_ID`
- `dbo.FSM_ControlPoint`(`cpp_LogisticSiteID`) → `los_ID`
- `dbo.FSM_TestInstrument`(`tin_logisticSiteID`) → `los_ID`
- `dbo.FSM_TestOrderReference`(`tor_LogisticSiteID`) → `los_ID`
- `dbo.FSM_Test`(`tst_LogisticSiteID`) → `los_ID`
- `dbo.GT_PassageNote`(`pgn_LogisticSiteID`) → `los_ID`
- `dbo.GT_ServiceOrder`(`gso_LogisticSiteID`) → `los_ID`
- `dbo.GT_TerminalArea`(`gta_LogisticSiteID`) → `los_ID`
- `dbo.LV_ABCRawData`(`ard_LogisticSiteID`) → `los_ID`
- `dbo.LV_AgencyDelivery`(`agd_LogisticSiteID`) → `los_ID`
- `dbo.LV_Consignment`(`cns_LogisticSiteID`) → `los_ID`
- `dbo.LV_CountPlan`(`cpn_LogisticSiteID`) → `los_ID`
- `dbo.LV_CustomerBranchLS`(`cbl_LogisticSiteID`) → `los_ID`
- `dbo.LV_CustomerLS`(`cul_LogisticSiteID`) → `los_ID`
- `dbo.LV_DepositorAgency`(`dag_LogisticSiteID`) → `los_ID`
- `dbo.LV_DepositorParameterLS`(`dpl_LogisticSiteID`) → `los_ID`
- `dbo.LV_ImpLogFile`(`ilf_LogisticSiteID`) → `los_ID`
- `dbo.LV_LSLoadUnit`(`llu_LogisticSiteID`) → `los_ID`
- `dbo.LV_LSOrderWaveParam`(`lwp_LogisticSiteID`) → `los_ID`
- `dbo.LV_LoadPlan`(`lpl_LogisticSiteID`) → `los_ID`
- `dbo.LV_LocBuildings`(`lcb_LogisticSiteID`) → `los_ID`
- `dbo.LV_OrderShipmentGroup`(`osg_LogisticSiteID`) → `los_ID`
- `dbo.LV_OrderShipment`(`ost_LogisticSiteID`) → `los_ID`
- `dbo.LV_Order`(`ord_LogisticSiteID`) → `los_ID`
- `dbo.LV_P2LController`(`p2c_LogisticSiteID`) → `los_ID`
- `dbo.LV_P2LGroup`(`p2g_LogisticSiteID`) → `los_ID`
- `dbo.LV_Pile`(`ple_LogisticSiteID`) → `los_ID`
- `dbo.LV_Printer`(`prn_LogisticSiteID`) → `los_ID`
- `dbo.LV_ProductLS`(`pls_LogisticSiteID`) → `los_ID`
- `dbo.LV_ReceiptStatistics`(`rst_LogisticSiteID`) → `los_ID`
- `dbo.LV_ReceiptStep`(`rsp_LogisticSiteID`) → `los_ID`
- `dbo.LV_Receipt`(`rct_LogisticSiteID`) → `los_ID`
- `dbo.LV_ReplAdvLSParam`(`rap_LogisticSiteID`) → `los_ID`
- `dbo.LV_ReplenishmentAdvice`(`rpa_LogisticSiteID`) → `los_ID`
- `dbo.LV_Return`(`ret_LogisticSiteID`) → `los_ID`
- `dbo.LV_SNLog`(`snl_LogisticSiteID`) → `los_ID`
- `dbo.LV_SN`(`snr_LogisticSiteID`) → `los_ID`
- `dbo.LV_SequencesLS`(`sql_LogisticSiteID`) → `los_ID`
- `dbo.LV_Shipment`(`shp_LogisticSiteID`) → `los_ID`
- `dbo.LV_TaskListSequence`(`tls_LogisticSiteID`) → `los_ID`
- `dbo.LV_TaskList`(`tkl_LogisticSiteID`) → `los_ID`
- `dbo.LV_TaskReceive`(`tkr_LogisticSiteID`) → `los_ID`
- `dbo.LV_TaskSequence`(`tsq_LogisticSiteID`) → `los_ID`
- `dbo.LV_Task`(`tsk_LogisticSiteID`) → `los_ID`
- `dbo.LV_TransportFee`(`trf_LogisticSiteID`) → `los_ID`
- `dbo.LV_Truck`(`trk_LogisticSiteID`) → `los_ID`
- `dbo.LV_Users`(`usr_LogisticSiteID`) → `los_ID`
- `dbo.PRO_Phase`(`pha_LogisticSiteID`) → `los_ID`
- `dbo.ST_AKLA`(`akl_LogisticSiteID`) → `los_ID`
- `dbo.ST_CustomsFixedColumn`(`cfx_LogisticSiteID`) → `los_ID`
- `dbo.ST_DispatchList`(`dlt_LogisticSiteID`) → `los_ID`
- `dbo.ST_DocumentComment`(`dco_LogisticSiteID`) → `los_ID`
- `dbo.ST_DocumentPageRemarks`(`dpr_LogisticSiteID`) → `los_ID`
- `dbo.ST_DocumentShipmentArea`(`dsp_LogisticSiteID`) → `los_ID`
- `dbo.ST_DocumentTransParameters`(`tpr_LogisticSiteID`) → `los_ID`
- `dbo.ST_DocumentTransPurpose`(`trp_LogisticSiteID`) → `los_ID`
- `dbo.ST_DocumentTransTotalPeriod`(`tpo_LogisticSiteID`) → `los_ID`
- `dbo.ST_DocumentTransTotalProduct`(`tot_LogisticSiteID`) → `los_ID`
- `dbo.ST_DocumentTrans`(`dtr_LogisticSiteID`) → `los_ID`
- `dbo.ST_FinancialAuthNumber`(`fan_LogisticSiteID`) → `los_ID`
- `dbo.ST_Series`(`ser_LogisticSiteID`) → `los_ID`
- `dbo.ST_TransAccountTypeCopies`(`tcp_LogisticSiteID`) → `los_ID`
- `dbo.ST_TransAccountTypeLS`(`tal_LogisticSiteID`) → `los_ID`

## dbo.COM_LSUserAccess

Строк (оценка по sys.partitions): 6. Первичный ключ: `lua_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `lua_ID` | int | нет |  |
| `lua_LogisticSiteID` | int | да |  |
| `lua_UserID` | int | да |  |
| `lua_UpdateLED` | int | да |  |
| `lua_DomainID` | int | да |  |

Ссылается на:
- `lua_LogisticSiteID` → `dbo.COM_LogisticSite`(`los_ID`)
- `lua_UserID` → `dbo.LV_Users`(`usr_ID`)

## dbo.COM_Person

Строк (оценка по sys.partitions): 10. Первичный ключ: `per_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `per_ID` | int | нет |  |
| `per_Code` | varchar(10) | да |  |
| `per_FirstName` | varchar(20) | да |  |
| `per_LastName` | varchar(30) | да |  |
| `per_CraftID` | int | да |  |
| `per_Address` | varchar(30) | да |  |
| `per_Area` | varchar(20) | да |  |
| `per_City` | varchar(20) | да |  |
| `per_ZipCode` | varchar(20) | да |  |
| `per_CountryID` | int | да |  |
| `per_Phone` | varchar(22) | да |  |
| `per_Mobile` | varchar(22) | да |  |
| `per_Email` | varchar(64) | да |  |
| `per_Memo` | varchar(255) | да |  |
| `per_ExternalLED` | int | да |  |
| `per_CompanyID` | int | да |  |
| `per_DomainID` | int | да |  |
| `per_IDNumber` | varchar(30) | да |  |
| `per_PassportNumber` | varchar(30) | да |  |
| `per_SmartCard` | varchar(30) | да |  |
| `per_SecurityCardID` | int | да |  |
| `per_CountryStateID` | int | да |  |

Ссылается на:
- `per_CompanyID` → `dbo.LV_Company`(`cmp_ID`)
- `per_CountryID` → `dbo.LV_Country`(`cty_ID`)
- `per_CountryStateID` → `dbo.LV_CountryState`(`cst_ID`)
- `per_CraftID` → `dbo.COM_Craft`(`cra_ID`)
- `per_SecurityCardID` → `dbo.GT_SecurityCard`(`scc_ID`)

На неё ссылаются:
- `dbo.COM_Employee`(`emp_PersonID`) → `per_ID`
- `dbo.COM_LogisticSite`(`los_EmergencyPersonID`) → `per_ID`
- `dbo.COM_LogisticSite`(`los_InfMatPersonID`) → `per_ID`
- `dbo.FSM_AuditorsByAuditPlan`(`abp_ExternalAuditorID`) → `per_ID`
- `dbo.FSM_AuditorsByAudit`(`aba_ExternalAuditorID`) → `per_ID`
- `dbo.FSM_CheckObject`(`cho_PersonID`) → `per_ID`
- `dbo.FSM_CheckPoint`(`chp_ResponsiblePersonID`) → `per_ID`
- `dbo.FSM_PRP_JobObject`(`joo_PersonID`) → `per_ID`
- `dbo.FSM_PRP_Job`(`job_ResponsiblePersonID`) → `per_ID`
- `dbo.FSM_ParticipantsBySeminar`(`pbs_PersonID`) → `per_ID`
- `dbo.GT_PassageEscortedPerson`(`pep_PersonID`) → `per_ID`
- `dbo.GT_PassageNote`(`pgn_PersonID`) → `per_ID`
- `dbo.GT_PersonTransportMean`(`ptm_PersonID`) → `per_ID`
- `dbo.GT_ServiceOrder`(`gso_PersonID`) → `per_ID`
- `dbo.LV_Receipt`(`rct_DriverID`) → `per_ID`
- `dbo.LV_Shipment`(`shp_DriverID`) → `per_ID`
- `dbo.LV_TruckDriver`(`trd_DriverID`) → `per_ID`
- `dbo.LV_Users`(`usr_PersonID`) → `per_ID`
- `dbo.ST_DocumentTransDelivery`(`dtv_DriverID`) → `per_ID`
- `dbo.SUM_SupportiveJob`(`suj_ResponsibleID`) → `per_ID`

## dbo.LV_Form

Строк (оценка по sys.partitions): 400. Первичный ключ: `frm_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `frm_ID` | int | нет |  |
| `frm_SecurityCode` | varchar(32) | да |  |
| `frm_MessageCode` | varchar(64) | да |  |
| `frm_GroupMessageCode` | varchar(64) | да |  |
| `frm_DomainID` | int | да |  |

На неё ссылаются:
- `dbo.COM_AttachmentGroupByForm`(`agf_FormID`) → `frm_ID`
- `dbo.COM_Attachment`(`amn_FormID`) → `frm_ID`
- `dbo.LV_Actions`(`act_FormID`) → `frm_ID`
- `dbo.LV_CustomLabelForm`(`clf_FormID`) → `frm_ID`
- `dbo.LV_Export`(`exp_FormID`) → `frm_ID`
- `dbo.LV_UserCategoryFormRights`(`ucr_FormID`) → `frm_ID`
- `dbo.LV_UserListFormat`(`ulf_FormID`) → `frm_ID`
- `dbo.LV_UserQuery`(`uqr_FormID`) → `frm_ID`

## dbo.LV_UserCategory

Строк (оценка по sys.partitions): 4. Первичный ключ: `usc_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `usc_ID` | int | нет |  |
| `usc_Code` | varchar(10) | да |  |
| `usc_Description` | varchar(50) | да |  |
| `usc_Memo` | varchar(255) | да |  |
| `usc_DomainID` | int | нет |  |
| `usc_UsePackItemButtonLED` | int | да |  |
| `usc_AllDashboardsLED` | int | да |  |

На неё ссылаются:
- `dbo.LV_UserCategoryDboardRights`(`udr_UserCategoryID`) → `usc_ID`
- `dbo.LV_UserCategoryFieldRights`(`ufr_CategoryID`) → `usc_ID`
- `dbo.LV_UserCategoryFormRights`(`ucr_CategoryID`) → `usc_ID`
- `dbo.LV_UserRoles`(`uro_CategoryID`) → `usc_ID`

## dbo.LV_UserCategoryFieldRights

Строк (оценка по sys.partitions): 1. Первичный ключ: `ufr_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `ufr_ID` | int | нет |  |
| `ufr_CategoryID` | int | нет |  |
| `ufr_FieldID` | int | да |  |
| `ufr_FieldName` | nvarchar(128) | да |  |
| `ufr_FieldDescription` | nvarchar(255) | да |  |
| `ufr_TableName` | varchar(32) | да |  |
| `ufr_ActionID` | int | да |  |
| `ufr_MessageCode` | varchar(64) | да |  |
| `ufr_AccessRight` | int | нет |  |
| `ufr_DomainID` | int | нет |  |

Ссылается на:
- `ufr_CategoryID` → `dbo.LV_UserCategory`(`usc_ID`)
- `ufr_FieldID` → `dbo.LV_Field`(`fld_ID`)

## dbo.LV_UserCategoryFormRights

Строк (оценка по sys.partitions): 1408. Первичный ключ: `ucr_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `ucr_ID` | int | нет |  |
| `ucr_CategoryID` | int | нет |  |
| `ucr_FormID` | int | да |  |
| `ucr_AccessRight` | int | нет |  |
| `ucr_DomainID` | int | нет |  |

Ссылается на:
- `ucr_CategoryID` → `dbo.LV_UserCategory`(`usc_ID`)
- `ucr_FormID` → `dbo.LV_Form`(`frm_ID`)

## dbo.LV_UserFavoritesAction

Строк (оценка по sys.partitions): 3. Первичный ключ: `ufa_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `ufa_ID` | int | нет |  |
| `ufa_ActionID` | int | да |  |
| `ufa_FolderID` | int | да |  |
| `ufa_UserID` | int | да |  |
| `ufa_Image` | image | да |  |
| `ufa_DomainID` | int | да |  |

Ссылается на:
- `ufa_ActionID` → `dbo.LV_Actions`(`act_ID`)
- `ufa_FolderID` → `dbo.LV_UserFavoritesFolder`(`uff_ID`)

## dbo.LV_UserListFormat

Строк (оценка по sys.partitions): 79. Первичный ключ: `ulf_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `ulf_ID` | int | нет |  |
| `ulf_UserID` | int | да |  |
| `ulf_FormID` | int | да |  |
| `ulf_FormCode` | varchar(32) | да |  |
| `ulf_Format` | nvarchar(max) | да |  |
| `ulf_DomainID` | int | да |  |
| `ulf_StatusBar` | nvarchar(4000) | да |  |
| `ulf_From` | varchar(1000) | да |  |
| `ulf_Where` | varchar(1000) | да |  |
| `ulf_Fields` | varchar(500) | да |  |
| `ulf_PageSize` | int | да |  |

Ссылается на:
- `ulf_FormID` → `dbo.LV_Form`(`frm_ID`)
- `ulf_UserID` → `dbo.LV_Users`(`usr_ID`)

## dbo.LV_UserQuery

Строк (оценка по sys.partitions): 1. Первичный ключ: `uqr_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `uqr_ID` | int | нет |  |
| `uqr_UserID` | int | да |  |
| `uqr_FormID` | int | да |  |
| `uqr_Name` | nvarchar(64) | да |  |
| `uqr_Data` | text | да |  |
| `uqr_DomainID` | int | да |  |

Ссылается на:
- `uqr_FormID` → `dbo.LV_Form`(`frm_ID`)
- `uqr_UserID` → `dbo.LV_Users`(`usr_ID`)

## dbo.LV_UserRoles

Строк (оценка по sys.partitions): 11. Первичный ключ: `uro_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `uro_ID` | int | нет |  |
| `uro_UserID` | int | нет |  |
| `uro_CategoryID` | int | нет |  |
| `uro_DomainID` | int | нет |  |

Ссылается на:
- `uro_CategoryID` → `dbo.LV_UserCategory`(`usc_ID`)
- `uro_UserID` → `dbo.LV_Users`(`usr_ID`)

## dbo.LV_Users

Строк (оценка по sys.partitions): 10. Первичный ключ: `usr_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `usr_ID` | int | нет |  |
| `usr_Login` | varchar(20) | да |  |
| `usr_PersonID` | int | да |  |
| `usr_Password` | nvarchar(32) | да |  |
| `usr_LanguageID` | int | да |  |
| `usr_LogisticSiteID` | int | да |  |
| `usr_AllDepositorsLED` | int | да |  |
| `usr_AllLSLED` | int | да |  |
| `usr_DomainID` | int | нет |  |
| `usr_EncryptedLED` | int | да |  |
| `usr_PasswordChangedDate` | datetime | да |  |
| `usr_VoicePassword` | nvarchar(50) | да |  |
| `usr_AllVProfilesLED` | int | да |  |
| `usr_VoiceProfileVersionID` | int | да |  |
| `usr_Folder` | varchar(255) | да |  |
| `usr_RFFolder` | varchar(255) | да |  |
| `usr_FormFolder` | varchar(255) | да |  |
| `usr_AllowFormModificationLED` | int | да |  |
| `usr_UserValidationType` | int | да |  |
| `usr_LogisticUnitID` | int | да |  |
| `usr_IdleTimeLimit` | int | да |  |
| `usr_IdleTimeoutAction` | int | да |  |
| `usr_logErrorsLED` | int | да |  |
| `usr_InactiveLED` | int | да |  |
| `usr_AllDashboardsLED` | int | да |  |
| `usr_UserTypeID` | int | да |  |

Ссылается на:
- `usr_LanguageID` → `dbo.LV_Languages`(`lan_ID`)
- `usr_LogisticSiteID` → `dbo.COM_LogisticSite`(`los_ID`)
- `usr_PersonID` → `dbo.COM_Person`(`per_ID`)

На неё ссылаются:
- `dbo.BI_PriceList`(`pcl_CreateUserID`) → `usr_ID`
- `dbo.BI_PriceList`(`pcl_LastUpdateUserID`) → `usr_ID`
- `dbo.BI_ServiceContract`(`svc_CreateUserID`) → `usr_ID`
- `dbo.BI_ServiceContract`(`svc_LastUpdateUserID`) → `usr_ID`
- `dbo.BI_WorkOrder`(`woo_CreateUserID`) → `usr_ID`
- `dbo.BI_WorkOrder`(`woo_LastUpdateUserID`) → `usr_ID`
- `dbo.COM_LSUserAccess`(`lua_UserID`) → `usr_ID`
- `dbo.CT_CargoOrder`(`cor_InsertUserID`) → `usr_ID`
- `dbo.CT_CargoOrder`(`cor_UpdateUserID`) → `usr_ID`
- `dbo.CT_CargoReceipt`(`cro_InsertUserID`) → `usr_ID`
- `dbo.CT_CargoReceipt`(`cro_LastUpdateUserID`) → `usr_ID`
- `dbo.CT_SuspendedContainer`(`suc_InsertUserID`) → `usr_ID`
- `dbo.FSM_ControlPoint`(`cpp_ApprovedByID`) → `usr_ID`
- `dbo.FSM_ControlPoint`(`cpp_GeneratedByID`) → `usr_ID`
- `dbo.FSM_ControlPoint`(`cpp_ModifiedByID`) → `usr_ID`
- `dbo.FSM_PRP_JobCheckValue`(`jcv_ValueUpdate_UserID`) → `usr_ID`
- `dbo.FSM_TestCharacteristicValue`(`tcv_ValueUpdate_UserID`) → `usr_ID`
- `dbo.GT_LogBookStatement`(`lbs_InsertUserID`) → `usr_ID`
- `dbo.GT_LogBookStatement`(`lbs_LastUpdateUserID`) → `usr_ID`
- `dbo.GT_PassageNote`(`pgn_CancelUserID`) → `usr_ID`
- `dbo.GT_PassageNote`(`pgn_ConfirmEntryUserID`) → `usr_ID`
- `dbo.GT_PassageNote`(`pgn_ConfirmExitUserID`) → `usr_ID`
- `dbo.GT_PassageNote`(`pgn_InsertUserID`) → `usr_ID`
- `dbo.GT_PassageNote`(`pgn_LastUpdateUserID`) → `usr_ID`
- `dbo.GT_ServiceOrder`(`gso_InsertUserID`) → `usr_ID`
- `dbo.GT_ServiceOrder`(`gso_LastUpdateUserID`) → `usr_ID`
- `dbo.LV_ABCChangeLog`(`abl_UserID`) → `usr_ID`
- `dbo.LV_ABCResult`(`abr_UserID`) → `usr_ID`
- `dbo.LV_CountPlanUser`(`cpu_UserID`) → `usr_ID`
- `dbo.LV_DeliveryActivity`(`dac_UserID`) → `usr_ID`
- `dbo.LV_ImpLogFile`(`ilf_UserID`) → `usr_ID`
- `dbo.LV_OrderWave`(`orw_CreateUserID`) → `usr_ID`
- `dbo.LV_Order`(`ord_CreateUserID`) → `usr_ID`
- `dbo.LV_ShipmentStop`(`sst_UserID`) → `usr_ID`
- `dbo.LV_TaskList`(`tkl_CreateUserID`) → `usr_ID`
- `dbo.LV_TaskReceive`(`tkr_ActUserID`) → `usr_ID`
- `dbo.LV_TaskReceive`(`tkr_ExpUserID`) → `usr_ID`
- `dbo.LV_Task`(`tsk_CreateUserID`) → `usr_ID`
- `dbo.LV_Truck`(`trk_RoutingUserID`) → `usr_ID`
- `dbo.LV_UserDBoardRights`(`ubr_UserID`) → `usr_ID`
- `dbo.LV_UserDepositor`(`usd_UserID`) → `usr_ID`
- `dbo.LV_UserFavoriteRecord`(`urc_UserID`) → `usr_ID`
- `dbo.LV_UserFavoritesFolder`(`uff_UserID`) → `usr_ID`
- `dbo.LV_UserListFormat`(`ulf_UserID`) → `usr_ID`
- `dbo.LV_UserOrderTemplate`(`uot_UserID`) → `usr_ID`
- `dbo.LV_UserQuery`(`uqr_UserID`) → `usr_ID`
- `dbo.LV_UserRoles`(`uro_UserID`) → `usr_ID`
- `dbo.LV_UserVoiceProfiles`(`usv_UserID`) → `usr_ID`
- `dbo.PRO_InventoryLogProduction`(`ilp_UserID`) → `usr_ID`
- `dbo.PRO_MaterialsByPS`(`bol_ApprovedBy`) → `usr_ID`
- `dbo.PRO_MaterialsByPS`(`bol_ApprovedBy`) → `usr_ID`
- `dbo.PRO_MaterialsByPS`(`bol_CreatedBy`) → `usr_ID`
- `dbo.PRO_MaterialsByPS`(`bol_CreatedBy`) → `usr_ID`
- `dbo.PRO_ProductionSpecification`(`psp_CreatedBy`) → `usr_ID`
- `dbo.PRO_ProductionSpecification`(`psp_CreatedBy`) → `usr_ID`
- `dbo.PRO_ProductionSpecification`(`psp_ResponsibleID`) → `usr_ID`
- `dbo.ST_DocumentTrans`(`dtr_CreateUserID`) → `usr_ID`
- `dbo.ST_DocumentTrans`(`dtr_PrintUserID`) → `usr_ID`
- `dbo.SUM_SupportiveMeasure`(`sum_ApprovedByID`) → `usr_ID`
- `dbo.SUM_SupportiveMeasure`(`sum_GeneratedByID`) → `usr_ID`
- `dbo.TestManageDetail`(`tsd_UserID`) → `usr_ID`
