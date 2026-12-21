# Тема: stock (создано tools/export_schema.py)

Шаблоны имён: `LV_Stock*`, `LV_Log*`, `LV_Location*`, `LV_Zone*`, `LV_LocZone*`. Таблиц: 15. Данные не читались; только структура.

## dbo.LV_Location

Строк (оценка по sys.partitions): 2938. Первичный ключ: `loc_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `loc_ID` | int | нет |  |
| `loc_Code` | varchar(32) | да |  |
| `loc_StorageSystemID` | int | да |  |
| `loc_BuildingID` | int | да |  |
| `loc_SectorCode` | varchar(5) | да |  |
| `loc_Sector` | int | да |  |
| `loc_ColumnCode` | varchar(4) | да |  |
| `loc_Column` | int | да |  |
| `loc_Side` | int | да |  |
| `loc_LevelCode` | varchar(4) | да |  |
| `loc_Level` | int | да |  |
| `loc_SubLevelCode` | varchar(4) | да |  |
| `loc_SubColumnCode` | varchar(4) | да |  |
| `loc_SubPositionCode` | varchar(4) | да |  |
| `loc_Width` | numeric(10,3) | да |  |
| `loc_Height` | numeric(10,3) | да |  |
| `loc_Length` | numeric(10,3) | да |  |
| `loc_LengthUnitID` | int | да |  |
| `loc_Volume` | numeric(10,3) | да |  |
| `loc_VolumeUnitID` | int | да |  |
| `loc_MaxWeight` | numeric(10,3) | да |  |
| `loc_WeightUnitID` | int | да |  |
| `loc_BalanceLED` | int | да |  |
| `loc_PickingTypeID` | int | да |  |
| `loc_ERPStoreID` | int | да |  |
| `loc_CapacityStatusID` | int | да |  |
| `loc_ExpCapacityStatusID` | int | да |  |
| `loc_LockLED` | int | да |  |
| `loc_LockReasonID` | int | да |  |
| `loc_DepositorID` | int | да |  |
| `loc_StockControlLED` | int | да |  |
| `loc_ReceivingLED` | int | да |  |
| `loc_SendingLED` | int | да |  |
| `loc_DamagedLED` | int | да |  |
| `loc_ReturnsLED` | int | да |  |
| `loc_PackingLED` | int | да |  |
| `loc_SortingLED` | int | да |  |
| `loc_PickingLED` | int | да |  |
| `loc_RepackingLED` | int | да |  |
| `loc_VANReturnsLED` | int | да |  |
| `loc_ReplenishSourceLED` | int | да |  |
| `loc_ReplenishTargetLED` | int | да |  |
| `loc_Counter` | int | да |  |
| `loc_InboundPriority` | int | да |  |
| `loc_OutboundPriority` | int | да |  |
| `loc_LogisticUnitID` | int | нет |  |
| `loc_NoStockMergeLED` | int | да |  |
| `loc_DynamicConstraintLED` | int | да |  |
| `Loc_CombinationMeasureID` | int | да |  |
| `loc_DomainID` | int | да |  |
| `loc_CountDate` | datetime | да |  |
| `loc_Description` | varchar(64) | да |  |
| `loc_CheckDigits` | varchar(4) | да |  |
| `loc_ReplWholeContainerLED` | int | да |  |
| `loc_TransitLED` | int | да |  |
| `loc_LevelMaxWeight` | numeric(18,6) | да |  |
| `loc_ColumnMaxWeight` | numeric(18,6) | да |  |
| `loc_SingleProductLED` | int | да |  |
| `loc_SinglePackTypeLED` | int | да |  |
| `loc_TypicalLevel` | int | да |  |
| `loc_UnsuitabilityReasonID` | int | да |  |
| `loc_ReserveReasonID` | int | да |  |
| `loc_SingleDepositorLED` | int | да |  |
| `Loc_CapacityAttributeID` | int | да |  |
| `loc_RejectReserveReasonLED` | int | да |  |
| `loc_RejectUnsuitReasonLED` | int | да |  |

Ссылается на:
- `Loc_CapacityAttributeID` → `dbo.LV_ProductAttributes`(`pat_ID`)
- `Loc_CombinationMeasureID` → `dbo.SYS_MeasureByDim`(`mbd_ID`)
- `loc_BuildingID` → `dbo.LV_LocBuildings`(`lcb_ID`)
- `loc_DepositorID` → `dbo.LV_Depositor`(`dep_ID`)
- `loc_ERPStoreID` → `dbo.LV_ERPStore`(`est_ID`)
- `loc_ExpCapacityStatusID` → `dbo.LV_CapacityStatus`(`cst_ID`)
- `loc_LengthUnitID` → `dbo.LV_Unit`(`unt_ID`)
- `loc_LockReasonID` → `dbo.LV_LocLockReason`(`llr_ID`)
- `loc_LogisticUnitID` → `dbo.COM_LogisticUnit`(`lou_ID`)
- `loc_PickingTypeID` → `dbo.LV_LocPickingType`(`lpk_ID`)
- `loc_ReserveReasonID` → `dbo.LV_StockReserveReason`(`srr_ID`)
- `loc_StorageSystemID` → `dbo.LV_StorageSystems`(`sts_ID`)
- `loc_UnsuitabilityReasonID` → `dbo.LV_UnsuitabilityReason`(`unr_ID`)
- `loc_VolumeUnitID` → `dbo.LV_Unit`(`unt_ID`)
- `loc_WeightUnitID` → `dbo.LV_Unit`(`unt_ID`)

На неё ссылаются:
- `dbo.COM_STO_ResourceDataByLU`(`ust_ProductionReceiptLocID`) → `loc_ID`
- `dbo.CT_Container`(`con_LocationID`) → `loc_ID`
- `dbo.FSM_ControlObject`(`cob_LocationID`) → `loc_ID`
- `dbo.LV_CountDetailStock`(`cds_LocationID`) → `loc_ID`
- `dbo.LV_CountDtlStockContainer`(`csc_LocationID`) → `loc_ID`
- `dbo.LV_CountPlanLocation`(`clc_LocationID`) → `loc_ID`
- `dbo.LV_CountSN`(`csn_LocationID`) → `loc_ID`
- `dbo.LV_DepositorParameterLS`(`dpl_PickingLocationID`) → `loc_ID`
- `dbo.LV_DepositorParameterLS`(`dpl_ReceiptLocationID`) → `loc_ID`
- `dbo.LV_DepositorParameterLS`(`dpl_ReturnLocationID`) → `loc_ID`
- `dbo.LV_LocAttrCapacity`(`lcp_LocationID`) → `loc_ID`
- `dbo.LV_LocAttrCoexist`(`lac_LocationID`) → `loc_ID`
- `dbo.LV_LocAttrConstraint`(`lco_LocationID`) → `loc_ID`
- `dbo.LV_LocBuildings`(`lcb_InBufferLocationID`) → `loc_ID`
- `dbo.LV_LocDimCombo`(`ldc_LocationID`) → `loc_ID`
- `dbo.LV_LocPTL`(`ptl_locationID`) → `loc_ID`
- `dbo.LV_LocPackType`(`lpt_LocationID`) → `loc_ID`
- `dbo.LV_LocPrinter`(`lpr_LocationID`) → `loc_ID`
- `dbo.LV_LocProdAttrValue`(`lpv_LocationID`) → `loc_ID`
- `dbo.LV_LocProdConstraint`(`lpc_LocationID`) → `loc_ID`
- `dbo.LV_LocPutSuggestion`(`lps_LocationID`) → `loc_ID`
- `dbo.LV_LocReplLoc`(`lrl_SourceLocationID`) → `loc_ID`
- `dbo.LV_LocReplLoc`(`lrl_TargetLocationID`) → `loc_ID`
- `dbo.LV_LocStockAttrValue`(`lsv_LocationID`) → `loc_ID`
- `dbo.LV_LocTransactionType`(`ltr_LocationID`) → `loc_ID`
- `dbo.LV_LocZone`(`lzn_LocationID`) → `loc_ID`
- `dbo.LV_LocationBuffer`(`lob_InLocationID`) → `loc_ID`
- `dbo.LV_LocationBuffer`(`lob_LocationID`) → `loc_ID`
- `dbo.LV_LocationBuffer`(`lob_OutLocationID`) → `loc_ID`
- `dbo.LV_Machine`(`mch_LocationID`) → `loc_ID`
- `dbo.LV_MissingStockLog`(`msl_LocationID`) → `loc_ID`
- `dbo.LV_OrderType`(`ort_PickingLocationID`) → `loc_ID`
- `dbo.LV_P2LLocation`(`p2l_LocationID`) → `loc_ID`
- `dbo.LV_ReceiptExpectLocation`(`rel_locationID`) → `loc_ID`
- `dbo.LV_ReceiptLocation`(`rcl_LocationID`) → `loc_ID`
- `dbo.LV_ReceiptProductPlan`(`rpp_LocationID`) → `loc_ID`
- `dbo.LV_ReceiptStep`(`rsp_LocationID`) → `loc_ID`
- `dbo.LV_Shipment`(`shp_LocationID`) → `loc_ID`
- `dbo.LV_StockContainer`(`stc_LocationID`) → `loc_ID`
- `dbo.LV_Stock`(`stk_LocationID`) → `loc_ID`
- `dbo.LV_TaskReceive`(`tkr_ExpectLocationID`) → `loc_ID`
- `dbo.LV_Task`(`tsk_FromLocationID`) → `loc_ID`
- `dbo.LV_Task`(`tsk_ToLocationID`) → `loc_ID`
- `dbo.LV_Truck`(`trk_ReturnsLocationID`) → `loc_ID`
- `dbo.TestManageTable`(`tst_LocationID`) → `loc_ID`

## dbo.LV_LocationBuffer

Строк (оценка по sys.partitions): 2820. Первичный ключ: `lob_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `lob_ID` | int | нет |  |
| `lob_LocationID` | int | да |  |
| `lob_InLocationID` | int | да |  |
| `lob_OutLocationID` | int | да |  |
| `lob_AisleCode` | varchar(20) | да |  |
| `lob_DomainID` | int | да |  |

Ссылается на:
- `lob_InLocationID` → `dbo.LV_Location`(`loc_ID`)
- `lob_LocationID` → `dbo.LV_Location`(`loc_ID`)
- `lob_OutLocationID` → `dbo.LV_Location`(`loc_ID`)

## dbo.LV_LocZone

Строк (оценка по sys.partitions): 2933. Первичный ключ: `lzn_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `lzn_ID` | int | нет |  |
| `lzn_LocationID` | int | да |  |
| `lzn_ZoneID` | int | да |  |
| `lzn_DomainID` | int | да |  |

Ссылается на:
- `lzn_LocationID` → `dbo.LV_Location`(`loc_ID`)
- `lzn_ZoneID` → `dbo.LV_Zone`(`zon_ID`)

## dbo.LV_Log

Строк (оценка по sys.partitions): 4394. Первичный ключ: `log_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `log_ID` | int | нет |  |
| `log_DateTime` | datetime | да |  |
| `log_UserID` | int | да |  |
| `log_SessionID` | int | да |  |
| `log_TransactionTypeID` | int | да |  |
| `log_ReceiptID` | int | да |  |
| `log_ReceiptItemID` | int | да |  |
| `log_ReturnID` | int | да |  |
| `log_ReturnItemID` | int | да |  |
| `log_OrderShipmentID` | int | да |  |
| `log_OrderShipItemID` | int | да |  |
| `log_OrderShipmentGroupID` | int | да |  |
| `log_OrderShipGroupItemID` | int | да |  |
| `log_ProductionOrderID` | int | да |  |
| `log_ProdItemByProdOrderID` | int | да |  |
| `log_TaskCode` | varchar(32) | да |  |
| `log_ReasonCode` | varchar(32) | да |  |
| `log_DomainID` | int | да |  |
| `log_StartDateTime` | datetime | да |  |
| `log_DocumentCreatedLED` | int | да |  |
| `log_ExportedLED` | int | да |  |
| `log_TotalDuration` | numeric(18,0) | да |  |
| `log_UserDuration` | numeric(18,0) | да |  |
| `log_LogGroup` | varchar(50) | да |  |
| `log_TaskID` | int | да |  |

## dbo.LV_LogStock

Строк (оценка по sys.partitions): 8828. Первичный ключ: `lsk_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `lsk_ID` | int | нет |  |
| `lsk_LogID` | int | да |  |
| `lsk_LogisticUnitID` | int | да |  |
| `lsk_ProductID` | int | да |  |
| `lsk_DepositorID` | int | да |  |
| `lsk_LocationID` | int | да |  |
| `lsk_FromContainerID` | int | да |  |
| `lsk_ToContainerID` | int | да |  |
| `lsk_FromStockID` | int | да |  |
| `lsk_ToStockID` | int | да |  |
| `lsk_UnsuitReasonID` | int | да |  |
| `lsk_ReserveReasonID` | int | да |  |
| `lsk_CUQuantity` | numeric(19,6) | да |  |
| `lsk_CUQuantityFree` | numeric(19,6) | да |  |
| `lsk_ItemUnitID` | int | да |  |
| `lsk_LengthQty` | numeric(19,6) | да |  |
| `lsk_LengthUnitID` | int | да |  |
| `lsk_AreaQty` | numeric(19,6) | да |  |
| `lsk_AreaUnitID` | int | да |  |
| `lsk_WeightQty` | numeric(19,6) | да |  |
| `lsk_WeightUnitID` | int | да |  |
| `lsk_VolumeQty` | numeric(19,6) | да |  |
| `lsk_VolumeUnitID` | int | да |  |
| `lsk_SplitStockOnCULED` | int | да |  |
| `lsk_DomainID` | int | да |  |
| `lsk_receiptItemID` | int | да |  |
| `lsk_returnItemID` | int | да |  |
| `lsk_OriginalLED` | int | да |  |
| `lsk_UnitDeadWeight` | numeric(18,6) | да |  |

## dbo.LV_LogStockAttrValue

Строк (оценка по sys.partitions): 18979. Первичный ключ: `lsa_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `lsa_ID` | int | нет |  |
| `lsa_LogStockID` | int | да |  |
| `lsa_AttributeID` | int | да |  |
| `lsa_Value` | varchar(64) | да |  |
| `lsa_DomainID` | int | да |  |

## dbo.LV_LogStockContainer

Строк (оценка по sys.partitions): 8834. Первичный ключ: `Lsc_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `Lsc_ID` | int | нет |  |
| `lsc_LogID` | int | да |  |
| `Lsc_SSCC` | varchar(26) | да |  |
| `Lsc_LocationID` | int | да |  |
| `Lsc_ReceiptID` | int | да |  |
| `Lsc_EntryDate` | datetime | да |  |
| `lsc_UnitID` | int | да |  |
| `Lsc_GrossWeight` | numeric(19,6) | да |  |
| `Lsc_NetWeight` | numeric(19,6) | да |  |
| `lsc_WeightUnitID` | int | да |  |
| `Lsc_Height` | numeric(19,6) | да |  |
| `Lsc_Length` | numeric(19,6) | да |  |
| `Lsc_Width` | numeric(19,6) | да |  |
| `Lsc_UOMDimensionID` | int | да |  |
| `lsc_LengthUnitID` | int | да |  |
| `Lsc_Volume` | numeric(19,6) | да |  |
| `lsc_VolumeUnitID` | int | да |  |
| `lsc_WeightNotDerivedLED` | int | да |  |
| `lsc_PrintedLabelLED` | int | да |  |
| `lsc_LocationSequence` | int | да |  |
| `Lsc_RetainLED` | int | да |  |
| `Lsc_ParentContainerID` | int | да |  |
| `Lsc_DomainID` | int | да |  |
| `lsc_Comments` | varchar(256) | да |  |
| `lsc_DeadWeight` | numeric(18,6) | да |  |
| `lsc_ReturnID` | int | да |  |

## dbo.LV_LogStockPackType

Строк (оценка по sys.partitions): 9283. Первичный ключ: `lsp_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `lsp_ID` | int | нет |  |
| `lsp_LogStockID` | int | да |  |
| `lsp_ItemUnitID` | int | да |  |
| `lsp_Quantity` | numeric(19,6) | да |  |
| `lsp_QuantityFree` | numeric(19,6) | да |  |
| `lsp_PackTypeRatio` | numeric(18,6) | да |  |
| `lsp_ParentID` | int | да |  |
| `lsp_DomainID` | int | да |  |
| `lsp_receiptItemID` | int | да |  |
| `lsp_returnItemID` | int | да |  |
| `lsp_CUQuantity` | numeric(19,6) | да |  |

## dbo.LV_Stock

Строк (оценка по sys.partitions): 399. Первичный ключ: `stk_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `stk_ID` | int | нет |  |
| `stk_LocationID` | int | да |  |
| `stk_ProductID` | int | да |  |
| `stk_DepositorID` | int | да |  |
| `stk_ContainerID` | int | да |  |
| `stk_CUItemUnitID` | int | да |  |
| `stk_CUQuantity` | numeric(19,6) | да |  |
| `stk_CUQuantityFree` | numeric(19,6) | да |  |
| `stk_UnsuitReasonID` | int | да |  |
| `stk_ReserveReasonID` | int | да |  |
| `stk_Timestamp` | timestamp | да |  |
| `stk_LockedForDAFALED` | int | да |  |
| `stk_LengthQty` | numeric(19,6) | да |  |
| `stk_LengthUnitID` | int | да |  |
| `stk_AreaQty` | numeric(19,6) | да |  |
| `stk_AreaUnitID` | int | да |  |
| `stk_VolumeQty` | numeric(19,6) | да |  |
| `stk_VolumeUnitID` | int | да |  |
| `stk_WeightQty` | numeric(19,6) | да |  |
| `stk_WeightUnitID` | int | да |  |
| `stk_SplitStockInCUsLED` | int | да |  |
| `stk_LocationSequence` | int | да |  |
| `stk_LogisticUnitID` | int | нет |  |
| `stk_DomainID` | int | да |  |
| `stk_UnitDeadWeight` | numeric(18,6) | да |  |

Ссылается на:
- `stk_AreaUnitID` → `dbo.LV_ItemUnit`(`itu_ID`)
- `stk_CUItemUnitID` → `dbo.LV_ItemUnit`(`itu_ID`)
- `stk_ContainerID` → `dbo.LV_StockContainer`(`stc_ID`)
- `stk_DepositorID` → `dbo.LV_Depositor`(`dep_ID`)
- `stk_LengthUnitID` → `dbo.LV_ItemUnit`(`itu_ID`)
- `stk_LocationID` → `dbo.LV_Location`(`loc_ID`)
- `stk_LogisticUnitID` → `dbo.COM_LogisticUnit`(`lou_ID`)
- `stk_ProductID` → `dbo.LV_Product`(`prd_ID`)
- `stk_ReserveReasonID` → `dbo.LV_StockReserveReason`(`srr_ID`)
- `stk_UnsuitReasonID` → `dbo.LV_UnsuitabilityReason`(`unr_ID`)
- `stk_VolumeUnitID` → `dbo.LV_ItemUnit`(`itu_ID`)
- `stk_WeightUnitID` → `dbo.LV_ItemUnit`(`itu_ID`)

На неё ссылаются:
- `dbo.LV_StockAttributesValuesEx`(`sax_StockID`) → `stk_ID`
- `dbo.LV_StockAttributesValues`(`sav_StockID`) → `stk_ID`
- `dbo.LV_StockPackType`(`spt_StockID`) → `stk_ID`
- `dbo.LV_TaskStock`(`tks_StockID`) → `stk_ID`

## dbo.LV_StockAttributes

Строк (оценка по sys.partitions): 3. Первичный ключ: `sat_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `sat_ID` | int | нет |  |
| `sat_Code` | varchar(32) | да |  |
| `sat_TypeID` | int | нет |  |
| `sat_GroupID` | int | да |  |
| `sat_DefaultValue` | varchar(64) | да |  |
| `sat_DefaultCode` | varchar(10) | да |  |
| `sat_IdentifierID` | int | да |  |
| `sat_ProductAttributeID` | int | да |  |
| `sat_Formula` | varchar(512) | да |  |
| `sat_Counter` | int | да |  |
| `sat_LastCounterRefValue` | varchar(64) | да |  |
| `sat_MultipleValuesLED` | int | да |  |
| `sat_UniquePerCULED` | int | да |  |
| `sat_UseInVariantLED` | int | да |  |
| `sat_UseInLotLED` | int | да |  |
| `sat_Comments` | varchar(256) | да |  |
| `sat_DomainID` | int | да |  |
| `sat_DisplayOrder` | int | да |  |
| `sat_Transformation` | varchar(256) | да |  |
| `sat_FillOnKeyPressLED` | int | да |  |
| `sat_MISIndex` | int | да |  |
| `sat_ValueListSQL` | varchar(1024) | да |  |

Ссылается на:
- `sat_GroupID` → `dbo.LV_AttributeGroup`(`atg_ID`)
- `sat_IdentifierID` → `dbo.LV_ApplicationIdentifier`(`api_ID`)
- `sat_ProductAttributeID` → `dbo.LV_ProductAttributes`(`pat_ID`)
- `sat_TypeID` → `dbo.LV_AttributeTypes`(`att_ID`)

На неё ссылаются:
- `dbo.COM_InvAttributesValues`(`iav_AttributeID`) → `sat_ID`
- `dbo.COM_InvxAttributesValues`(`iavx_AttributeID`) → `sat_ID`
- `dbo.COM_LotStockAttrValues`(`lsv_StockAttributeID`) → `sat_ID`
- `dbo.COM_VariantStockAttrValues`(`vsv_StockAttributeID`) → `sat_ID`
- `dbo.CT_CargoOrderProdAttrValues`(`gpv_AttributeID`) → `sat_ID`
- `dbo.CT_CargoRctProdAttrValues`(`cpv_AttributeID`) → `sat_ID`
- `dbo.LV_AttributeLabel`(`atl_StkAttrID`) → `sat_ID`
- `dbo.LV_BarcodeAttributeValues`(`bav_StockAttributeID`) → `sat_ID`
- `dbo.LV_BarcodeLayoutItem`(`bli_StockAttributeID`) → `sat_ID`
- `dbo.LV_CountDtlStockAttrValuesEx`(`clx_StockAttributeID`) → `sat_ID`
- `dbo.LV_CountDtlStockAttrValues`(`clv_StockAttributeID`) → `sat_ID`
- `dbo.LV_CountDtlStockDifAttrValues`(`csv_StockAttributeID`) → `sat_ID`
- `dbo.LV_CountStockAttrValues`(`cav_StockAttributeID`) → `sat_ID`
- `dbo.LV_CountStockDifAttrValues`(`cdv_CountAttributeID`) → `sat_ID`
- `dbo.LV_DepositorOrderAttribute`(`doa_StockAttributeID`) → `sat_ID`
- `dbo.LV_DepositorReceiptAttribute`(`dca_StockAttributeID`) → `sat_ID`
- `dbo.LV_DepositorReturnAttribute`(`dta_StockAttributeID`) → `sat_ID`
- `dbo.LV_DepositorStockAttribute`(`dsa_StockAttributeID`) → `sat_ID`
- `dbo.LV_ERPInvAttrValues`(`eiv_StockAttributeID`) → `sat_ID`
- `dbo.LV_LocAttrCoexist`(`lac_StockAttributeID`) → `sat_ID`
- `dbo.LV_LocAttrConstraint`(`lco_StockAttributeID`) → `sat_ID`
- `dbo.LV_LocStockAttrValue`(`lsv_StockAttributeID`) → `sat_ID`
- `dbo.LV_MissingStockAttrValue`(`msa_AttributeID`) → `sat_ID`
- `dbo.LV_OrderItemAttrValue`(`oiv_AttributeID`) → `sat_ID`
- `dbo.LV_OrderShipGroupItemAttrValue`(`ogv_AttributeID`) → `sat_ID`
- `dbo.LV_OrderType`(`ort_AttributeID`) → `sat_ID`
- `dbo.LV_POItemAttrValue`(`pov_AttributeID`) → `sat_ID`
- `dbo.LV_ProductStockAttributes`(`psa_AttributeID`) → `sat_ID`
- `dbo.LV_ReceiptItemAttrValue`(`riv_AttributeID`) → `sat_ID`
- `dbo.LV_ShipStockAttrValuesEx`(`ssx_attributeID`) → `sat_ID`
- `dbo.LV_ShipStockAttrValues`(`ssv_attributeID`) → `sat_ID`
- `dbo.LV_ShipStockDeliveryAttrValue`(`sdv_AttributeID`) → `sat_ID`
- `dbo.LV_StockAttrListFilter`(`saf_StockAttributeID`) → `sat_ID`
- `dbo.LV_StockAttributesList`(`sal_AttributeID`) → `sat_ID`
- `dbo.LV_StockAttributesValuesEx`(`sax_attributeID`) → `sat_ID`
- `dbo.LV_StockAttributesValues`(`sav_attributeID`) → `sat_ID`
- `dbo.LV_StoreSysAttrCoexist`(`ssc_StockAttributeID`) → `sat_ID`
- `dbo.LV_SystemParameters`(`sys_LotAttributeID`) → `sat_ID`
- `dbo.LV_SystemParameters`(`sys_VariantAttributeID`) → `sat_ID`
- `dbo.LV_TaskAttributesValuesEx`(`tax_AttributeID`) → `sat_ID`
- `dbo.LV_TaskAttributesValues`(`tav_AttributeID`) → `sat_ID`
- `dbo.ST_DocTransItemStockAttrValue`(`dis_StockAttributeID`) → `sat_ID`
- `dbo.ST_DocTransTotalPeriodAttrVal`(`drp_AttributeID`) → `sat_ID`
- `dbo.ST_DocTransTotalProductAttrVal`(`dpp_AttributeID`) → `sat_ID`
- `dbo.ST_DocumentTransParameters`(`tpr_ClearanceStockAttributeID`) → `sat_ID`
- `dbo.ST_DocumentTransParameters`(`tpr_TempAKLAStockAttributeID`) → `sat_ID`
- `dbo.ST_DocumentTransStockAttrDep`(`dsd_StockAttributeID`) → `sat_ID`

## dbo.LV_StockAttributesValues

Строк (оценка по sys.partitions): 887. Первичный ключ: `sav_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `sav_ID` | int | нет |  |
| `sav_StockID` | int | да |  |
| `sav_attributeID` | int | да |  |
| `sav_Value` | varchar(64) | да |  |
| `sav_Timestamp` | timestamp | да |  |
| `sav_DomainID` | int | да |  |

Ссылается на:
- `sav_StockID` → `dbo.LV_Stock`(`stk_ID`)
- `sav_attributeID` → `dbo.LV_StockAttributes`(`sat_ID`)

## dbo.LV_StockContainer

Строк (оценка по sys.partitions): 255. Первичный ключ: `stc_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `stc_ID` | int | нет |  |
| `stc_SSCC` | varchar(26) | да |  |
| `stc_LocationID` | int | да |  |
| `stc_ReceiptID` | int | да |  |
| `stc_EntryDate` | datetime | да |  |
| `stc_UnitID` | int | да |  |
| `stc_GrossWeight` | numeric(19,6) | да |  |
| `stc_NetWeight` | numeric(19,6) | да |  |
| `stc_WeightUnitID` | int | да |  |
| `stc_WeightNotDerivedLED` | int | да |  |
| `stc_Height` | numeric(19,6) | да |  |
| `stc_Length` | numeric(19,6) | да |  |
| `stc_Width` | numeric(19,6) | да |  |
| `stc_LengthUnitID` | int | да |  |
| `stc_Volume` | numeric(19,6) | да |  |
| `stc_VolumeUnitID` | int | да |  |
| `stc_RetainLED` | int | да |  |
| `stc_PrintedLabelLED` | int | да |  |
| `stc_ParentContainerID` | int | да |  |
| `stc_LocationSequence` | int | да |  |
| `stc_Timestamp` | timestamp | да |  |
| `stc_DomainID` | int | да |  |
| `stc_ReturnID` | int | да |  |
| `stc_Comments` | varchar(256) | да |  |
| `stc_CountedLED` | int | да |  |
| `stc_LastCountDate` | datetime | да |  |
| `stc_DeadWeight` | numeric(18,6) | да |  |
| `stc_WeighedLED` | int | да |  |

Ссылается на:
- `stc_LengthUnitID` → `dbo.LV_Unit`(`unt_ID`)
- `stc_LocationID` → `dbo.LV_Location`(`loc_ID`)
- `stc_ParentContainerID` → `dbo.LV_StockContainer`(`stc_ID`)
- `stc_UnitID` → `dbo.LV_Unit`(`unt_ID`)
- `stc_VolumeUnitID` → `dbo.LV_Unit`(`unt_ID`)
- `stc_WeightUnitID` → `dbo.LV_Unit`(`unt_ID`)

На неё ссылаются:
- `dbo.LV_SNSSCC`(`sns_ContainerID`) → `stc_ID`
- `dbo.LV_StockContainer`(`stc_ParentContainerID`) → `stc_ID`
- `dbo.LV_Stock`(`stk_ContainerID`) → `stc_ID`
- `dbo.LV_Task`(`tsk_ContainerID`) → `stc_ID`

## dbo.LV_StockPackType

Строк (оценка по sys.partitions): 421. Первичный ключ: `spt_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `spt_ID` | int | нет |  |
| `spt_StockID` | int | да |  |
| `spt_ItemUnitID` | int | да |  |
| `spt_Quantity` | numeric(19,6) | да |  |
| `spt_QuantityFree` | numeric(19,6) | да |  |
| `spt_PackTypeRatio` | numeric(18,6) | да |  |
| `spt_ParentID` | int | да |  |
| `spt_CUQuantity` | numeric(19,6) | да |  |
| `spt_Timestamp` | timestamp | да |  |
| `spt_DomainID` | int | да |  |
| `spt_CUQuantityFree` | numeric(19,6) | да |  |

Ссылается на:
- `spt_ItemUnitID` → `dbo.LV_ItemUnit`(`itu_ID`)
- `spt_StockID` → `dbo.LV_Stock`(`stk_ID`)

На неё ссылаются:
- `dbo.LV_TaskStock`(`tks_PackTypeID`) → `spt_ID`

## dbo.LV_StockReserveReason

Строк (оценка по sys.partitions): 4. Первичный ключ: `srr_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `srr_ID` | int | нет |  |
| `srr_Code` | varchar(10) | да |  |
| `srr_Description` | varchar(64) | да |  |
| `srr_ReserveInvLED` | int | да |  |
| `srr_DomainID` | int | да |  |
| `srr_ApplyToAllocatedLED` | int | да |  |

На неё ссылаются:
- `dbo.LV_CountDetailStock`(`cds_ReserveReasonID`) → `srr_ID`
- `dbo.LV_CountDtlStockDif`(`cdd_ReserveReasonID`) → `srr_ID`
- `dbo.LV_Location`(`loc_ReserveReasonID`) → `srr_ID`
- `dbo.LV_Product`(`prd_ReceiptReserveReasonID`) → `srr_ID`
- `dbo.LV_ReceiptItem`(`rci_ReserveReasonID`) → `srr_ID`
- `dbo.LV_ReturnReason`(`rer_StockReserveReasonID`) → `srr_ID`
- `dbo.LV_RsrvRsnForbidTransType`(`rrt_ReserveReasonID`) → `srr_ID`
- `dbo.LV_Stock`(`stk_ReserveReasonID`) → `srr_ID`
- `dbo.LV_SystemParameters`(`sys_DefRetReserveReasonID`) → `srr_ID`
- `dbo.LV_Task`(`tsk_ReserveReasonID`) → `srr_ID`

## dbo.LV_Zone

Строк (оценка по sys.partitions): 15. Первичный ключ: `zon_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `zon_ID` | int | нет |  |
| `zon_code` | varchar(20) | да |  |
| `zon_Description` | varchar(64) | да |  |
| `zon_DomainID` | int | да |  |

На неё ссылаются:
- `dbo.LV_LocZone`(`lzn_ZoneID`) → `zon_ID`
