# Тема: product (создано tools/export_schema.py)

Шаблоны имён: `LV_Product*`, `LV_ItemUnit*`, `LV_Unit*`. Таблиц: 16. Данные не читались; только структура.

## dbo.LV_ItemUnit

Строк (оценка по sys.partitions): 15478. Первичный ключ: `itu_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `itu_ID` | int | нет |  |
| `itu_ProductID` | int | да |  |
| `itu_UnitID` | int | да |  |
| `itu_UseLevelID` | int | да |  |
| `itu_AlternateStockUnitLED` | int | да |  |
| `itu_RecordInTransTypeID` | int | да |  |
| `itu_RecordPerUnitLED` | int | да |  |
| `itu_ConsumerUnitLED` | int | да |  |
| `itu_OrderUnitLED` | int | да |  |
| `itu_ReceivingUnitLED` | int | да |  |
| `itu_MinReceivingUnitLED` | int | да |  |
| `itu_SaleUnitLED` | int | да |  |
| `itu_POrderUnitLED` | int | да |  |
| `itu_BalanceLED` | int | да |  |
| `itu_DomainID` | int | да |  |
| `itu_ExportRatio` | int | да |  |
| `itu_ExportUnit` | varchar(10) | да |  |
| `itu_PickWholeLED` | int | да |  |
| `itu_KeepProductID` | int | да |  |
| `itu_InputUnitLED` | int | да |  |
| `itu_PickFromStockLED` | int | да |  |
| `itu_StockControlLED` | int | да |  |
| `itu_VarUpperLimit` | numeric(18,3) | да |  |
| `itu_VarLowerLimit` | numeric(18,3) | да |  |
| `itu_VarPercentLED` | int | да |  |
| `itu_QtyNotDefaultedLED` | int | да |  |
| `itu_ExceedOrderLimit` | numeric(18,3) | да |  |
| `itu_UseAsNetWeightLED` | int | да |  |
| `itu_VariableDeadWeightLED` | int | да |  |

Ссылается на:
- `itu_ProductID` → `dbo.LV_Product`(`prd_ID`)
- `itu_UnitID` → `dbo.LV_Unit`(`unt_ID`)
- `itu_UseLevelID` → `dbo.LV_ItemUnitUseLevel`(`iuu_ID`)

На неё ссылаются:
- `dbo.COM_InventoryExt`(`invx_ItemUnitID`) → `itu_ID`
- `dbo.COM_Inventory`(`inv_ItemUnitID`) → `itu_ID`
- `dbo.COM_LotGenealogy`(`lge_FromLotUnitID`) → `itu_ID`
- `dbo.CT_CargoOrderProduct`(`cou_ItemUnitID`) → `itu_ID`
- `dbo.CT_CargoReceiptProduct`(`crp_ItemUnitID`) → `itu_ID`
- `dbo.LV_BonusPolicyItem`(`bpi_BonusItemUnitID`) → `itu_ID`
- `dbo.LV_BonusPolicyItem`(`bpi_OrderItemUnitID`) → `itu_ID`
- `dbo.LV_ConsCargoItem`(`cai_ItemUnitID`) → `itu_ID`
- `dbo.LV_CountDetailStock`(`cds_AreaUnitID`) → `itu_ID`
- `dbo.LV_CountDetailStock`(`cds_CUItemUnitID`) → `itu_ID`
- `dbo.LV_CountDetailStock`(`cds_LengthUnitID`) → `itu_ID`
- `dbo.LV_CountDetailStock`(`cds_VolumeUnitID`) → `itu_ID`
- `dbo.LV_CountDetailStock`(`cds_WeightUnitID`) → `itu_ID`
- `dbo.LV_CountDtlStockDif`(`cdd_CUItemUnitID`) → `itu_ID`
- `dbo.LV_CountDtlStockDif`(`cdd_ItemUnitID`) → `itu_ID`
- `dbo.LV_CountDtlStockPackType`(`cpt_ItemUnitID`) → `itu_ID`
- `dbo.LV_CountStockDif`(`csd_ItemUnitID`) → `itu_ID`
- `dbo.LV_CountStock`(`csk_ItemUnitID`) → `itu_ID`
- `dbo.LV_CustomerQuota`(`cqt_MaxOrderItemUnitID`) → `itu_ID`
- `dbo.LV_CustomerQuota`(`cqt_MinOrderItemUnitID`) → `itu_ID`
- `dbo.LV_CustomerQuota`(`cqt_OrderGrainItemUnitID`) → `itu_ID`
- `dbo.LV_ERPInventory`(`eri_ItemUnitID`) → `itu_ID`
- `dbo.LV_ExpStockPackType`(`Ept_ItemUnitID`) → `itu_ID`
- `dbo.LV_ExpStock`(`Esk_CUItemUnitID`) → `itu_ID`
- `dbo.LV_ItemPackTypeHierarchy`(`iph_ChildItemUnitID`) → `itu_ID`
- `dbo.LV_ItemPackTypeHierarchy`(`iph_ParentItemUnitID`) → `itu_ID`
- `dbo.LV_ItemPackType`(`ipt_ItemUnitID`) → `itu_ID`
- `dbo.LV_ItemQuota`(`iqt_MaxOrderItemUnitID`) → `itu_ID`
- `dbo.LV_ItemQuota`(`iqt_MinOrderItemUnitID`) → `itu_ID`
- `dbo.LV_ItemQuota`(`iqt_OrderGrainItemUnitID`) → `itu_ID`
- `dbo.LV_ItemUnitPacking`(`iup_ItemUnitID`) → `itu_ID`
- `dbo.LV_MissingStockLog`(`msl_ItemUnitID`) → `itu_ID`
- `dbo.LV_OrderItem`(`ori_ItemUnitID`) → `itu_ID`
- `dbo.LV_OrderItem`(`ori_SUItemUnitID`) → `itu_ID`
- `dbo.LV_OrderShipGroupItemAnalysis`(`oga_ItemUnitID`) → `itu_ID`
- `dbo.LV_OrderShipGroupItem`(`ogi_SUItemUnitID`) → `itu_ID`
- `dbo.LV_OrderShipItemAnalysis`(`oia_ItemUnitID`) → `itu_ID`
- `dbo.LV_OrderShipItemProdItem`(`opi_ItemUnitID`) → `itu_ID`
- `dbo.LV_OrderShipItemShipStock`(`osk_SUItemUnitID`) → `itu_ID`
- `dbo.LV_OrderShipItemStock`(`oss_SUItemUnitID`) → `itu_ID`
- `dbo.LV_OverridenLocationLog`(`oll_ItemUnitID`) → `itu_ID`
- `dbo.LV_ProductBarcode`(`pbc_ItemUnitID`) → `itu_ID`
- `dbo.LV_ProductBond`(`pbd_ItemUnitID`) → `itu_ID`
- `dbo.LV_ProductLS`(`pls_CustValueItemUnitID`) → `itu_ID`
- `dbo.LV_ProductLS`(`pls_PrimCustItemUnitID`) → `itu_ID`
- `dbo.LV_ProductLS`(`pls_ReplItemUnitID`) → `itu_ID`
- `dbo.LV_PurchaseOrderItem`(`poi_ExpectedItemUnitID`) → `itu_ID`
- `dbo.LV_PurchaseOrderItem`(`poi_ReceiptItemUnitID`) → `itu_ID`
- `dbo.LV_ReceiptItemAllocation`(`ria_ItemUnitID`) → `itu_ID`
- `dbo.LV_ReceiptItem`(`rci_ActItemUnitID`) → `itu_ID`
- `dbo.LV_ReceiptItem`(`rci_DocItemUnitID`) → `itu_ID`
- `dbo.LV_ReceiptItem`(`rci_InputItemUnitID`) → `itu_ID`
- `dbo.LV_ReceiptProductPlan`(`rpp_ItemUnitID`) → `itu_ID`
- `dbo.LV_ReceiptStatistics`(`rst_InputItemUnitID`) → `itu_ID`
- `dbo.LV_ReceiptStatistics`(`rst_ReceiptItemUnitID`) → `itu_ID`
- `dbo.LV_ReplenishmentAdvice`(`rpa_CUItemUnitID`) → `itu_ID`
- `dbo.LV_ReplenishmentAdvice`(`rpa_POItemUnitID`) → `itu_ID`
- `dbo.LV_ReturnItem`(`rei_DocItemUnitID`) → `itu_ID`
- `dbo.LV_ReturnItem`(`rei_InputItemUnitID`) → `itu_ID`
- `dbo.LV_ReturnItem`(`rei_ItemUnitID`) → `itu_ID`
- `dbo.LV_ShipContainerCheck`(`sch_ItemUnitID`) → `itu_ID`
- `dbo.LV_ShipStockDelivery`(`ssd_ItemUnitID`) → `itu_ID`
- `dbo.LV_ShipStockPackType`(`ssp_ItemUnitID`) → `itu_ID`
- `dbo.LV_ShipStock`(`shs_AreaUnitID`) → `itu_ID`
- `dbo.LV_ShipStock`(`shs_CUItemUnitID`) → `itu_ID`
- `dbo.LV_ShipStock`(`shs_LengthUnitID`) → `itu_ID`
- `dbo.LV_ShipStock`(`shs_VolumeUnitID`) → `itu_ID`
- `dbo.LV_ShipStock`(`shs_WeightUnitID`) → `itu_ID`
- `dbo.LV_StockPackType`(`spt_ItemUnitID`) → `itu_ID`
- `dbo.LV_Stock`(`stk_AreaUnitID`) → `itu_ID`
- `dbo.LV_Stock`(`stk_CUItemUnitID`) → `itu_ID`
- `dbo.LV_Stock`(`stk_LengthUnitID`) → `itu_ID`
- `dbo.LV_Stock`(`stk_VolumeUnitID`) → `itu_ID`
- `dbo.LV_Stock`(`stk_WeightUnitID`) → `itu_ID`
- `dbo.LV_TaskPackType`(`tpt_ItemUnitID`) → `itu_ID`
- `dbo.LV_Task`(`tsk_ItemUnitID`) → `itu_ID`
- `dbo.PRO_IntItemsFlowByPS`(`sif_ItemCUnitID`) → `itu_ID`
- `dbo.PRO_IntItemsFlowByPS`(`sif_ItemUnitID`) → `itu_ID`
- `dbo.PRO_IntItemsFlowByProdOrder`(`pif_ItemCUnitID`) → `itu_ID`
- `dbo.PRO_IntItemsFlowByProdOrder`(`pif_ItemUnitID`) → `itu_ID`
- `dbo.PRO_InventoryLogProduction`(`ilp_CUUnitID`) → `itu_ID`
- `dbo.PRO_InventoryLogProduction`(`ilp_IssueItemUnitID`) → `itu_ID`
- `dbo.PRO_InventoryLogProduction`(`ilp_ReceiptItemUnitID`) → `itu_ID`
- `dbo.PRO_MaterialsByPS`(`bol_ReqNetQtyItemCUnitID`) → `itu_ID`
- `dbo.PRO_MaterialsByPS`(`bol_ReqNetQtyItemUnitID`) → `itu_ID`
- `dbo.PRO_MaterialsByProdOrder`(`pol_ItemCUnitID`) → `itu_ID`
- `dbo.PRO_MaterialsByProdOrder`(`pol_ItemUnitID`) → `itu_ID`
- `dbo.PRO_ProdItemsByPS`(`spi_ItemCUnitID`) → `itu_ID`
- `dbo.PRO_ProdItemsByPS`(`spi_ItemUnitID`) → `itu_ID`
- `dbo.PRO_ProdItemsByProdOrder`(`ppi_ItemCUnitID`) → `itu_ID`
- `dbo.PRO_ProdItemsByProdOrder`(`ppi_ItemUnitID`) → `itu_ID`
- `dbo.PRO_ProductionOrder`(`pod_RefItemCUnitID`) → `itu_ID`
- `dbo.PRO_ProductionOrder`(`pod_RefItemUnitID`) → `itu_ID`
- `dbo.PRO_ProductionSpecification`(`psp_RefItemCUnitID`) → `itu_ID`
- `dbo.PRO_ProductionSpecification`(`psp_RefItemUnitID`) → `itu_ID`
- `dbo.ST_DocumentTransItemQTY`(`Dtq_ItemUnitID`) → `itu_ID`
- `dbo.ST_DocumentTransItem`(`dti_AUItemUnitID`) → `itu_ID`

## dbo.LV_ItemUnitConversion

Строк (оценка по sys.partitions): 2. Первичный ключ: `iuc_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `iuc_ID` | int | нет |  |
| `iuc_ProductID` | int | да |  |
| `iuc_ConvertedUnitID` | int | да |  |
| `iuc_ReferenceUnitID` | int | да |  |
| `iuc_Conversion` | numeric(18,6) | да |  |
| `iuc_ConvExponent` | int | да |  |
| `iuc_InvConversion` | numeric(18,6) | да |  |
| `iuc_InvConvExponent` | int | да |  |
| `iuc_DomainID` | int | да |  |

Ссылается на:
- `iuc_ConvertedUnitID` → `dbo.LV_Unit`(`unt_ID`)
- `iuc_ProductID` → `dbo.LV_Product`(`prd_ID`)
- `iuc_ReferenceUnitID` → `dbo.LV_Unit`(`unt_ID`)

## dbo.LV_ItemUnitUseLevel

Строк (оценка по sys.partitions): 4. Первичный ключ: `iuu_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `iuu_ID` | int | нет |  |
| `iuu_Code` | int | да |  |
| `iuu_Message_Code` | varchar(64) | да |  |
| `iuu_DomainID` | int | да |  |

На неё ссылаются:
- `dbo.LV_ItemUnit`(`itu_UseLevelID`) → `iuu_ID`

## dbo.LV_Product

Строк (оценка по sys.partitions): 15476. Первичный ключ: `prd_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `prd_ID` | int | нет |  |
| `prd_PrimaryCode` | varchar(40) | да |  |
| `prd_SecondaryCode` | varchar(50) | да |  |
| `prd_TemplateID` | int | да |  |
| `prd_InactiveLED` | int | да |  |
| `prd_TemplateLED` | int | да |  |
| `prd_BondLED` | int | да |  |
| `prd_ItemTypeID` | int | да |  |
| `prd_PhantomLED` | int | да |  |
| `prd_VariantSeq` | int | да |  |
| `prd_VarCodeGenerateLED` | int | да |  |
| `prd_LotControlledLED` | int | да |  |
| `prd_VariantControlledLED` | int | да |  |
| `prd_UseExtInvLED` | int | да |  |
| `prd_AllocateQCStockLED` | int | да |  |
| `prd_Validation` | varchar(4000) | да |  |
| `prd_UseLocalValidationLED` | int | да |  |
| `prd_NoInventoryLED` | int | да |  |
| `prd_DomainID` | int | да |  |
| `prd_LotSeq` | int | да |  |
| `prd_LotFormula` | varchar(128) | да |  |
| `prd_LotLastSeqRefVal` | varchar(64) | да |  |
| `prd_KeepPickTasksInSULED` | int | да |  |
| `prd_UseWholeUnitLED` | int | да |  |
| `prd_ReceiptReserveReasonID` | int | да |  |
| `prd_PackingMaterialLED` | int | да |  |
| `prd_PutByFIFOLED` | int | да |  |
| `prd_KeepKitInvLED` | int | да |  |
| `prd_TryPutInPickingSectorLED` | int | да |  |
| `prd_MergeDifAltQtyLED` | int | да |  |
| `prd_QtyPerOrderLabel` | numeric(18,3) | да |  |
| `prd_AllowFreeStockAttrLED` | int | да |  |
| `prd_NoAccountStockLED` | int | да |  |
| `prd_LastUpdateTime` | datetime | да |  |
| `prd_AlcoholLED` | int | да |  |
| `prd_HZMTypeID` | int | да |  |
| `prd_BatteryInContentTypeID` | int | да |  |
| `prd_BatteryMaterialTypeID` | int | да |  |
| `prd_OriginCountryID` | int | да |  |
| `prd_ProducerCompanyID` | int | да |  |
| `prd_NAFTAProducerTypeID` | int | да |  |
| `prd_NAFTANetCostMethodID` | int | да |  |
| `prd_NAFTAPreferenceCriterionID` | int | да |  |
| `prd_NAFTANetCostFromDate` | datetime | да |  |
| `prd_NAFTANetCostToDate` | datetime | да |  |

Ссылается на:
- `prd_ItemTypeID` → `dbo.SYS_ItemType`(`itt_ID`)
- `prd_ReceiptReserveReasonID` → `dbo.LV_StockReserveReason`(`srr_ID`)
- `prd_TemplateID` → `dbo.LV_ProductTemplate`(`ptn_ID`)

На неё ссылаются:
- `dbo.BI_ChargeItem`(`chi_ProductID`) → `prd_ID`
- `dbo.COM_InventoryExt`(`invx_ProductID`) → `prd_ID`
- `dbo.COM_Inventory`(`inv_ProductID`) → `prd_ID`
- `dbo.COM_Lot`(`lot_ProductID`) → `prd_ID`
- `dbo.COM_VariantStockAttrValues`(`vsv_ProductID`) → `prd_ID`
- `dbo.COM_Variant`(`var_ProductID`) → `prd_ID`
- `dbo.CT_CargoOrderProduct`(`cou_ProductID`) → `prd_ID`
- `dbo.CT_CargoReceiptProduct`(`crp_ProductID`) → `prd_ID`
- `dbo.FSM_ControlGroupProduct`(`cgp_ItemID`) → `prd_ID`
- `dbo.FSM_ControlObject`(`cob_ItemID`) → `prd_ID`
- `dbo.FSM_NutritionValues`(`nbt_ItemID`) → `prd_ID`
- `dbo.FSM_PRP_JobObject`(`joo_ItemID`) → `prd_ID`
- `dbo.FSM_TestOrderReference`(`tor_ItemID`) → `prd_ID`
- `dbo.LV_ABCChangeLog`(`abl_ProductID`) → `prd_ID`
- `dbo.LV_ABCRawData`(`ard_ProductID`) → `prd_ID`
- `dbo.LV_ABCResult`(`abr_ProductID`) → `prd_ID`
- `dbo.LV_BonusPolicyItem`(`bpi_BonusItemID`) → `prd_ID`
- `dbo.LV_BonusPolicyItem`(`bpi_OrderItemID`) → `prd_ID`
- `dbo.LV_ConsCargoItem`(`cai_ProductID`) → `prd_ID`
- `dbo.LV_CountDetailStock`(`cds_ProductID`) → `prd_ID`
- `dbo.LV_CountDtlStockDif`(`cdd_ProductID`) → `prd_ID`
- `dbo.LV_CountPlanItem`(`cpi_ProductID`) → `prd_ID`
- `dbo.LV_CountSN`(`csn_ProductID`) → `prd_ID`
- `dbo.LV_CountStockDif`(`csd_ProductID`) → `prd_ID`
- `dbo.LV_CountStock`(`csk_ProductID`) → `prd_ID`
- `dbo.LV_CustomerQuota`(`cqt_ProductID`) → `prd_ID`
- `dbo.LV_ERPInventory`(`eri_ProductID`) → `prd_ID`
- `dbo.LV_ItemQuota`(`iqt_ProductID`) → `prd_ID`
- `dbo.LV_ItemUnitConversion`(`iuc_ProductID`) → `prd_ID`
- `dbo.LV_ItemUnit`(`itu_ProductID`) → `prd_ID`
- `dbo.LV_LocAttrCoexist`(`lac_ProductID`) → `prd_ID`
- `dbo.LV_LocAttrConstraint`(`lco_ProductID`) → `prd_ID`
- `dbo.LV_LocProdConstraint`(`lpc_ProductID`) → `prd_ID`
- `dbo.LV_MissingStockLog`(`msl_ProductID`) → `prd_ID`
- `dbo.LV_OrderItem`(`ori_ProductID`) → `prd_ID`
- `dbo.LV_OrderShipGroupItem`(`ogi_ProductID`) → `prd_ID`
- `dbo.LV_OverridenLocationLog`(`oll_ProductID`) → `prd_ID`
- `dbo.LV_ProdStockAttrValRetain`(`psr_ProductID`) → `prd_ID`
- `dbo.LV_ProductAttributesValues`(`pav_ProductID`) → `prd_ID`
- `dbo.LV_ProductBarcode`(`pbc_ProductID`) → `prd_ID`
- `dbo.LV_ProductBond`(`pbd_BondProductID`) → `prd_ID`
- `dbo.LV_ProductBond`(`pbd_ProductID`) → `prd_ID`
- `dbo.LV_ProductDepositor`(`pdp_ProductID`) → `prd_ID`
- `dbo.LV_ProductLS`(`pls_ProductID`) → `prd_ID`
- `dbo.LV_ProductLang`(`prdl_ProductID`) → `prd_ID`
- `dbo.LV_ProductStockAttributes`(`psa_ProductID`) → `prd_ID`
- `dbo.LV_ProductStoreSys`(`pss_ProductID`) → `prd_ID`
- `dbo.LV_ProductSubstitute`(`psu_ProductID`) → `prd_ID`
- `dbo.LV_ProductSubstitute`(`psu_SubstProductID`) → `prd_ID`
- `dbo.LV_ProductSupplier`(`prs_ProductID`) → `prd_ID`
- `dbo.LV_ProductTemp`(`prdt_ProductID`) → `prd_ID`
- `dbo.LV_PurchaseOrderItem`(`poi_ProductID`) → `prd_ID`
- `dbo.LV_ReceiptItem`(`rci_ProductID`) → `prd_ID`
- `dbo.LV_ReceiptProductPlan`(`rpp_ProductID`) → `prd_ID`
- `dbo.LV_ReceiptStatistics`(`rst_ProductID`) → `prd_ID`
- `dbo.LV_ReplenishmentAdvice`(`rpa_ProductID`) → `prd_ID`
- `dbo.LV_SNSSCC`(`sns_ProductID`) → `prd_ID`
- `dbo.LV_SN`(`snr_ProductID`) → `prd_ID`
- `dbo.LV_ShipContainerCheck`(`sch_ProductID`) → `prd_ID`
- `dbo.LV_ShipStockDelivery`(`ssd_ProductID`) → `prd_ID`
- `dbo.LV_ShipStock`(`shs_ProductID`) → `prd_ID`
- `dbo.LV_StandardPackType`(`sdp_BondItemID`) → `prd_ID`
- `dbo.LV_Stock`(`stk_ProductID`) → `prd_ID`
- `dbo.LV_StoreSysAttrCoexist`(`ssc_ProductID`) → `prd_ID`
- `dbo.LV_Task`(`tsk_ProductID`) → `prd_ID`
- `dbo.PRO_IntItemsFlowByPS`(`sif_ItemID`) → `prd_ID`
- `dbo.PRO_IntItemsFlowByProdOrder`(`pif_ItemID`) → `prd_ID`
- `dbo.PRO_InventoryLogProduction`(`ilp_ItemID`) → `prd_ID`
- `dbo.PRO_InventoryLogProduction`(`ilp_RefItemID`) → `prd_ID`
- `dbo.PRO_MaterialsByPS`(`bol_ItemID`) → `prd_ID`
- `dbo.PRO_MaterialsByProdOrder`(`pol_ItemID`) → `prd_ID`
- `dbo.PRO_ProdItemsByPS`(`spi_ItemID`) → `prd_ID`
- `dbo.PRO_ProdItemsByProdOrder`(`ppi_ItemID`) → `prd_ID`
- `dbo.PRO_ProductionOrder`(`pod_RefItemID`) → `prd_ID`
- `dbo.PRO_ProductionSpecification`(`psp_RefItemID`) → `prd_ID`
- `dbo.ST_DocumentTransItem`(`dti_ProductID`) → `prd_ID`
- `dbo.ST_DocumentTransParameters`(`tpr_ContainerProductID`) → `prd_ID`
- `dbo.ST_DocumentTransTotalPeriod`(`tpo_ProductID`) → `prd_ID`
- `dbo.ST_DocumentTransTotalProduct`(`tot_ProductID`) → `prd_ID`
- `dbo.TestManageTable`(`tst_ProductID`) → `prd_ID`

## dbo.LV_ProductAttributeList

Строк (оценка по sys.partitions): 304. Первичный ключ: `pal_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `pal_ID` | int | нет |  |
| `pal_AttributeID` | int | нет |  |
| `pal_Code` | varchar(32) | да |  |
| `pal_ParentListID` | int | да |  |
| `pal_DomainID` | int | да |  |

Ссылается на:
- `pal_AttributeID` → `dbo.LV_ProductAttributes`(`pat_ID`)

На неё ссылаются:
- `dbo.FSM_ControlGroupProduct`(`cgp_ProductAttributeValueID`) → `pal_ID`
- `dbo.FSM_HazardByCategory`(`hbz_PrdAttrListValueID`) → `pal_ID`
- `dbo.LV_AttributeListValue`(`all_PrdAttrListID`) → `pal_ID`
- `dbo.LV_StockAttrListFilter`(`saf_ProductAttrListID`) → `pal_ID`

## dbo.LV_ProductAttributes

Строк (оценка по sys.partitions): 12. Первичный ключ: `pat_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `pat_ID` | int | нет |  |
| `pat_Code` | varchar(32) | да |  |
| `pat_TypeID` | int | нет |  |
| `pat_GroupID` | int | да |  |
| `pat_DefaultValue` | varchar(256) | да |  |
| `pat_DefaultCode` | varchar(32) | да |  |
| `pat_ParentAttributeID` | int | да |  |
| `pat_ParentRequiredLED` | int | да |  |
| `pat_Comments` | varchar(256) | да |  |
| `pat_RequiredLED` | int | да |  |
| `pat_OrderCriterionLED` | int | да |  |
| `pat_OrderDetailLED` | int | да |  |
| `pat_DomainID` | int | да |  |
| `pat_RequiredPerDepositorLED` | int | да |  |
| `pat_FillOnKeyPressLED` | int | да |  |
| `pat_MISIndex` | int | да |  |
| `pat_ReadOnlyLED` | int | да |  |

Ссылается на:
- `pat_GroupID` → `dbo.LV_AttributeGroup`(`atg_ID`)
- `pat_TypeID` → `dbo.LV_AttributeTypes`(`att_ID`)

На неё ссылаются:
- `dbo.COM_LSPackSingleAttribute`(`lpa_ProdAttrID`) → `pat_ID`
- `dbo.COM_LSParameters`(`lpm_HSProductAttributeID`) → `pat_ID`
- `dbo.COM_LSParameters`(`lpm_HTSProductAttributeID`) → `pat_ID`
- `dbo.FSM_ControlGroupProduct`(`cgp_ProductAttributeID`) → `pat_ID`
- `dbo.FSM_HazardByCategory`(`hbz_ProductAttributeID`) → `pat_ID`
- `dbo.LV_ABCClassification`(`acl_AttributeID`) → `pat_ID`
- `dbo.LV_AttributeLabel`(`atl_PrdAttrID`) → `pat_ID`
- `dbo.LV_BonusPolicyItem`(`bpi_OrderItemAttrID`) → `pat_ID`
- `dbo.LV_DepReqProdAttr`(`drq_ProductAttributeID`) → `pat_ID`
- `dbo.LV_DepositorFSAttribute`(`dfa_ProductAttributeID`) → `pat_ID`
- `dbo.LV_LocAttrCoexist`(`lac_ProductAttributeID`) → `pat_ID`
- `dbo.LV_LocDimCombo`(`ldc_ProdAttrID`) → `pat_ID`
- `dbo.LV_LocProdAttrValue`(`lpv_ProductAttributeID`) → `pat_ID`
- `dbo.LV_Location`(`Loc_CapacityAttributeID`) → `pat_ID`
- `dbo.LV_PackProdAttrValue`(`ppv_ProductAttributeID`) → `pat_ID`
- `dbo.LV_PrintLabel`(`prl_ProductAttributeID`) → `pat_ID`
- `dbo.LV_ProductAttributeList`(`pal_AttributeID`) → `pat_ID`
- `dbo.LV_ProductAttributesValues`(`pav_attributeID`) → `pat_ID`
- `dbo.LV_SCRuleProdAttrValues`(`scv_ProductAttributeID`) → `pat_ID`
- `dbo.LV_StockAttrListFilter`(`saf_ProductAttributeID`) → `pat_ID`
- `dbo.LV_StockAttributes`(`sat_ProductAttributeID`) → `pat_ID`
- `dbo.LV_StoreSysAttrCoexist`(`ssc_ProductAttributeID`) → `pat_ID`
- `dbo.LV_StoreSysUniqueProdAttr`(`sup_ProductAttributeID`) → `pat_ID`
- `dbo.LV_TruckProdAttrValue`(`tpv_ProductAttributeID`) → `pat_ID`

## dbo.LV_ProductAttributesValues

Строк (оценка по sys.partitions): 112150. Первичный ключ: `pav_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `pav_ID` | int | нет |  |
| `pav_ProductID` | int | да |  |
| `pav_attributeID` | int | да |  |
| `pav_Value` | varchar(256) | да |  |
| `pav_Order` | int | да |  |
| `pav_RequiredForStorageLed` | int | да |  |
| `pav_DomainID` | int | да |  |
| `pav_NotForPuttingLED` | int | да |  |
| `pav_LogisticSiteID` | int | да |  |

Ссылается на:
- `pav_ProductID` → `dbo.LV_Product`(`prd_ID`)
- `pav_attributeID` → `dbo.LV_ProductAttributes`(`pat_ID`)

## dbo.LV_ProductBarcode

Строк (оценка по sys.partitions): 3682. Первичный ключ: `pbc_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `pbc_ID` | int | нет |  |
| `pbc_ProductID` | int | да |  |
| `pbc_String` | varchar(40) | да |  |
| `pbc_ItemUnitID` | int | да |  |
| `pbc_BarcodeTypeID` | int | да |  |
| `pbc_Multiplier` | int | да |  |
| `pbc_DomainID` | int | да |  |
| `pbc_UseInContLabelLED` | int | да |  |
| `pbc_Memo` | nvarchar(256) | да |  |

Ссылается на:
- `pbc_ItemUnitID` → `dbo.LV_ItemUnit`(`itu_ID`)
- `pbc_ProductID` → `dbo.LV_Product`(`prd_ID`)

На неё ссылаются:
- `dbo.LV_BarcodeAttributeValues`(`bav_ProductBarcodeID`) → `pbc_ID`

## dbo.LV_ProductDepositor

Строк (оценка по sys.partitions): 15476. Первичный ключ: `pdp_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `pdp_ID` | int | нет |  |
| `pdp_ProductID` | int | да |  |
| `pdp_DepositorID` | int | да |  |
| `pdp_DomainID` | int | да |  |

Ссылается на:
- `pdp_DepositorID` → `dbo.LV_Depositor`(`dep_ID`)
- `pdp_ProductID` → `dbo.LV_Product`(`prd_ID`)

## dbo.LV_ProductLang

Строк (оценка по sys.partitions): 30952. Первичный ключ: `prdl_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `prdl_ID` | int | нет |  |
| `prdl_ProductID` | int | да |  |
| `prdl_Description` | nvarchar(256) | да |  |
| `prdl_ShortDescription` | nvarchar(50) | да |  |
| `prdl_LanguageID` | int | да |  |
| `prdl_DomainID` | int | да |  |

Ссылается на:
- `prdl_ProductID` → `dbo.LV_Product`(`prd_ID`)

## dbo.LV_ProductLS

Строк (оценка по sys.partitions): 15476. Первичный ключ: `pls_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `pls_ID` | int | нет |  |
| `pls_ProductID` | int | да |  |
| `pls_SafetyStock` | numeric(18,6) | да |  |
| `pls_SNLED` | int | да |  |
| `pls_RetentionPercentage` | numeric(6,3) | да |  |
| `pls_SUValue` | numeric(18,3) | да |  |
| `pls_LogisticSiteID` | int | да |  |
| `pls_DefaultLUID` | int | да |  |
| `pls_DomainID` | int | да |  |
| `pls_CountPeriod` | int | да |  |
| `pls_CountDate` | datetime | да |  |
| `pls_ReorderReviewPeriod` | int | да |  |
| `pls_POLeadTime` | int | да |  |
| `pls_TopQtySNLED` | int | да |  |
| `pls_MinReplQty` | numeric(18,6) | да |  |
| `pls_ReplItemUnitID` | int | да |  |
| `pls_PrimCustItemUnitID` | int | да |  |
| `pls_CustValueItemUnitID` | int | да |  |
| `pls_CustomsUnitPrice` | numeric(18,3) | да |  |
| `pls_SNPerSSCCLED` | int | да |  |

Ссылается на:
- `pls_CustValueItemUnitID` → `dbo.LV_ItemUnit`(`itu_ID`)
- `pls_DefaultLUID` → `dbo.COM_LogisticUnit`(`lou_ID`)
- `pls_LogisticSiteID` → `dbo.COM_LogisticSite`(`los_ID`)
- `pls_PrimCustItemUnitID` → `dbo.LV_ItemUnit`(`itu_ID`)
- `pls_ProductID` → `dbo.LV_Product`(`prd_ID`)
- `pls_ReplItemUnitID` → `dbo.LV_ItemUnit`(`itu_ID`)

## dbo.LV_ProductStockAttributes

Строк (оценка по sys.partitions): 32016. Первичный ключ: `psa_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `psa_ID` | int | нет |  |
| `psa_ProductID` | int | да |  |
| `psa_AttributeID` | int | да |  |
| `psa_MultipleValuesLED` | int | да |  |
| `psa_UniquePerCULED` | int | да |  |
| `psa_AutoValueOverrideID` | int | да |  |
| `psa_UseInVariantLED` | int | да |  |
| `psa_UseInLotLED` | int | да |  |
| `psa_OutboundPolicyID` | int | да |  |
| `psa_PolicyPriority` | int | да |  |
| `psa_UseInInvLED` | int | да |  |
| `psa_UseInInvExtLED` | int | да |  |
| `psa_Counter` | int | да |  |
| `psa_DomainID` | int | да |  |
| `psa_OrderPreferenceLED` | int | да |  |
| `psa_DriverLED` | int | да |  |
| `psa_SeriesLED` | int | да |  |

Ссылается на:
- `psa_AttributeID` → `dbo.LV_StockAttributes`(`sat_ID`)
- `psa_OutboundPolicyID` → `dbo.SYS_OutboundPolicy`(`obp_ID`)
- `psa_ProductID` → `dbo.LV_Product`(`prd_ID`)

## dbo.LV_ProductTemplate

Строк (оценка по sys.partitions): 15. Первичный ключ: `ptn_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `ptn_ID` | int | нет |  |
| `ptn_ProductID` | int | да |  |
| `ptn_Description` | varchar(64) | да |  |
| `ptn_DomainID` | int | да |  |

На неё ссылаются:
- `dbo.LV_Product`(`prd_TemplateID`) → `ptn_ID`

## dbo.LV_Unit

Строк (оценка по sys.partitions): 28. Первичный ключ: `unt_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `unt_ID` | int | нет |  |
| `unt_Code` | varchar(50) | да |  |
| `unt_TypeID` | int | да |  |
| `unt_DimensionID` | int | да |  |
| `unt_DefaultLED` | int | да |  |
| `unt_Conversion` | numeric(18,6) | да |  |
| `unt_ConvExponent` | int | да |  |
| `unt_Rounding` | int | да |  |
| `unt_DomainID` | int | да |  |
| `unt_VariableDeadWeightLED` | int | да |  |

Ссылается на:
- `unt_DimensionID` → `dbo.LV_Dimension`(`dim_ID`)
- `unt_TypeID` → `dbo.LV_UnitType`(`utp_ID`)

На неё ссылаются:
- `dbo.BI_WorkOrderContainer`(`woc_SizeUnitID`) → `unt_ID`
- `dbo.BI_WorkOrderContainer`(`woc_WeightUnitID`) → `unt_ID`
- `dbo.CT_CargoOrderContainer`(`coo_ContainerUnitID`) → `unt_ID`
- `dbo.CT_CargoOrderContainer`(`coo_ExplosiveWeightUnitID`) → `unt_ID`
- `dbo.CT_CargoOrderContainer`(`coo_VolumeUnitID`) → `unt_ID`
- `dbo.CT_CargoOrderContainer`(`coo_WeightUnitID`) → `unt_ID`
- `dbo.CT_CargoOrderProduct`(`cou_LengthUnitID`) → `unt_ID`
- `dbo.CT_CargoOrderProduct`(`cou_VolumeUnitID`) → `unt_ID`
- `dbo.CT_CargoOrderProduct`(`cou_WeightUnitID`) → `unt_ID`
- `dbo.CT_CargoOrder`(`cor_VolumeUnitID`) → `unt_ID`
- `dbo.CT_CargoOrder`(`cor_WeightUnitID`) → `unt_ID`
- `dbo.CT_CargoReceiptContainer`(`crc_CargoUnitID`) → `unt_ID`
- `dbo.CT_CargoReceiptContainer`(`crc_ContainerUnitID`) → `unt_ID`
- `dbo.CT_CargoReceiptContainer`(`crc_ExplosiveWeightUnitID`) → `unt_ID`
- `dbo.CT_CargoReceiptContainer`(`crc_LengthUnitID`) → `unt_ID`
- `dbo.CT_CargoReceiptContainer`(`crc_VolumeUnitID`) → `unt_ID`
- `dbo.CT_CargoReceiptContainer`(`crc_WeightUnitID`) → `unt_ID`
- `dbo.CT_CargoReceiptProduct`(`crp_LengthUnitID`) → `unt_ID`
- `dbo.CT_CargoReceiptProduct`(`crp_VolumeUnitID`) → `unt_ID`
- `dbo.CT_CargoReceiptProduct`(`crp_WeightUnitID`) → `unt_ID`
- `dbo.CT_CargoReceipt`(`cro_VolumeUnitID`) → `unt_ID`
- `dbo.CT_CargoReceipt`(`cro_WeightUnitID`) → `unt_ID`
- `dbo.CT_Container`(`con_CargoUnitID`) → `unt_ID`
- `dbo.CT_Container`(`con_ContainerUnitID`) → `unt_ID`
- `dbo.CT_Container`(`con_ExplosiveWeightUnitID`) → `unt_ID`
- `dbo.CT_Container`(`con_LengthUnitID`) → `unt_ID`
- `dbo.CT_Container`(`con_VolumeUnitID`) → `unt_ID`
- `dbo.CT_Container`(`con_WeightUnitID`) → `unt_ID`
- `dbo.FSM_CharacteristicValue`(`chv_CharacteristicUnitID`) → `unt_ID`
- `dbo.FSM_ControlSample`(`cos_SampleUnitID`) → `unt_ID`
- `dbo.FSM_Frequency`(`frq_FrequencyUnitID`) → `unt_ID`
- `dbo.FSM_NutritionTemplate`(`ntm_ReferenceUnitID`) → `unt_ID`
- `dbo.FSM_NutritionValues`(`nbt_NutrientUnitID`) → `unt_ID`
- `dbo.FSM_PRP_JobCheckValue`(`jcv_NumericCheckUnitID`) → `unt_ID`
- `dbo.FSM_TestCharacteristicValue`(`tcv_NumericTestUnit`) → `unt_ID`
- `dbo.FSM_TestOrder`(`tod_SampleUnitID`) → `unt_ID`
- `dbo.GT_ProvidedService`(`gps_UnitID`) → `unt_ID`
- `dbo.GT_TerminalLocation`(`gtl_LengthUnitID`) → `unt_ID`
- `dbo.LV_Activity`(`act_UnitID`) → `unt_ID`
- `dbo.LV_AgencyPack`(`agp_UnitID`) → `unt_ID`
- `dbo.LV_BarcodeLayoutItem`(`bli_AreaUnitID`) → `unt_ID`
- `dbo.LV_BarcodeLayoutItem`(`bli_LengthUnitID`) → `unt_ID`
- `dbo.LV_BarcodeLayoutItem`(`bli_VolumeUnitID`) → `unt_ID`
- `dbo.LV_BarcodeLayoutItem`(`bli_WeightUnitID`) → `unt_ID`
- `dbo.LV_ClarkModelPackType`(`cmp_UnitID`) → `unt_ID`
- `dbo.LV_ClarkModel`(`clm_WeightUnitID`) → `unt_ID`
- `dbo.LV_ConsCargoDetail`(`ccg_UnitID`) → `unt_ID`
- `dbo.LV_Consignment`(`cns_VolumeUnitID`) → `unt_ID`
- `dbo.LV_Consignment`(`cns_WeightUnitID`) → `unt_ID`
- `dbo.LV_CountDtlStockContainer`(`csc_LengthUnitID`) → `unt_ID`
- `dbo.LV_CountDtlStockContainer`(`csc_UnitID`) → `unt_ID`
- `dbo.LV_CountDtlStockContainer`(`csc_VolumeUnitID`) → `unt_ID`
- `dbo.LV_CountDtlStockContainer`(`csc_WeightUnitID`) → `unt_ID`
- `dbo.LV_CountDtlStockDif`(`cdd_ContUnitID`) → `unt_ID`
- `dbo.LV_CountDtlStockDif`(`cdd_ExtContUnitID`) → `unt_ID`
- `dbo.LV_CustomerBranch`(`cbr_HeightUnitID`) → `unt_ID`
- `dbo.LV_Customer`(`cus_HeightUnitID`) → `unt_ID`
- `dbo.LV_DeliveryActivity`(`dac_UnitID`) → `unt_ID`
- `dbo.LV_DepositorPack`(`dpk_UnitID`) → `unt_ID`
- `dbo.LV_Dimension`(`dim_BaseUnitID`) → `unt_ID`
- `dbo.LV_ExpStockContainer`(`Esc_LengthUnitID`) → `unt_ID`
- `dbo.LV_ExpStockContainer`(`Esc_UnitID`) → `unt_ID`
- `dbo.LV_ExpStockContainer`(`Esc_VolumeUnitID`) → `unt_ID`
- `dbo.LV_ExpStockContainer`(`Esc_WeightUnitID`) → `unt_ID`
- `dbo.LV_HZMTypeUnit`(`htu_UnitID`) → `unt_ID`
- `dbo.LV_HZMType`(`hzt_InnerContUnitID`) → `unt_ID`
- `dbo.LV_ItemPackType`(`ipt_LengthUnitID`) → `unt_ID`
- `dbo.LV_ItemPackType`(`ipt_VolumeUnitID`) → `unt_ID`
- `dbo.LV_ItemPackType`(`ipt_WeightUnitID`) → `unt_ID`
- `dbo.LV_ItemUnitConversion`(`iuc_ConvertedUnitID`) → `unt_ID`
- `dbo.LV_ItemUnitConversion`(`iuc_ReferenceUnitID`) → `unt_ID`
- `dbo.LV_ItemUnitPacking`(`iup_PackUnitID`) → `unt_ID`
- `dbo.LV_ItemUnit`(`itu_UnitID`) → `unt_ID`
- `dbo.LV_LSLoadUnit`(`llu_UnitID`) → `unt_ID`
- `dbo.LV_LoadPlan`(`lpl_VolumeUnitID`) → `unt_ID`
- `dbo.LV_LoadPlan`(`lpl_WeightUnitID`) → `unt_ID`
- `dbo.LV_LocAttrCapacity`(`lcp_UnitID`) → `unt_ID`
- `dbo.LV_LocDimCombo`(`ldc_UnitID`) → `unt_ID`
- `dbo.LV_LocPackType`(`lpt_UnitID`) → `unt_ID`
- `dbo.LV_LocProdConstraint`(`lpc_UnitID`) → `unt_ID`
- `dbo.LV_LocPutSuggestion`(`lps_VolumeUnitID`) → `unt_ID`
- `dbo.LV_LocPutSuggestion`(`lps_WeightUnitID`) → `unt_ID`
- `dbo.LV_Location`(`loc_LengthUnitID`) → `unt_ID`
- `dbo.LV_Location`(`loc_VolumeUnitID`) → `unt_ID`
- `dbo.LV_Location`(`loc_WeightUnitID`) → `unt_ID`
- `dbo.LV_ManifestCargoDetail`(`mcd_DimWeightUnitID`) → `unt_ID`
- `dbo.LV_MissingStockLog`(`msl_ContainerUnitID`) → `unt_ID`
- `dbo.LV_OrderItem`(`ori_VolumeUnitID`) → `unt_ID`
- `dbo.LV_OrderItem`(`ori_WeightUnitID`) → `unt_ID`
- `dbo.LV_OrderProfile`(`orp_VolumeUnitID`) → `unt_ID`
- `dbo.LV_OrderProfile`(`orp_WeightUnitID`) → `unt_ID`
- `dbo.LV_OrderShipGroupItem`(`ogi_VolumeUnitID`) → `unt_ID`
- `dbo.LV_OrderShipGroupItem`(`ogi_WeightUnitID`) → `unt_ID`
- `dbo.LV_OrderShipItem`(`osi_VolumeUnitID`) → `unt_ID`
- `dbo.LV_OrderShipItem`(`osi_WeightUnitID`) → `unt_ID`
- `dbo.LV_OrderShipmentLoadUnit`(`osu_UnitID`) → `unt_ID`
- `dbo.LV_OrderShipment`(`ost_VolumeUnitID`) → `unt_ID`
- `dbo.LV_OrderShipment`(`ost_WeightUnitID`) → `unt_ID`
- `dbo.LV_OrderTypePack`(`opk_UnitID`) → `unt_ID`
- `dbo.LV_OverridenLocationLog`(`oll_ContainerUnitID`) → `unt_ID`
- `dbo.LV_PrintLabel`(`prl_UnitID`) → `unt_ID`
- `dbo.LV_PurchaseOrderItem`(`poi_VolumeUnitID`) → `unt_ID`
- `dbo.LV_PurchaseOrderItem`(`poi_WeightUnitID`) → `unt_ID`
- `dbo.LV_PurchaseOrder`(`por_VolumeUnitID`) → `unt_ID`
- `dbo.LV_PurchaseOrder`(`por_WeightUnitID`) → `unt_ID`
- `dbo.LV_ReceiptItem`(`rci_VolumeUnitID`) → `unt_ID`
- `dbo.LV_ReceiptItem`(`rci_WeightUnitID`) → `unt_ID`
- `dbo.LV_ReceiptProductPlan`(`rpp_ContUnitID`) → `unt_ID`
- `dbo.LV_Receipt`(`rct_VolumeUnitID`) → `unt_ID`
- `dbo.LV_Receipt`(`rct_WeightUnitID`) → `unt_ID`
- `dbo.LV_ReturnItem`(`rei_VolumeUnitID`) → `unt_ID`
- `dbo.LV_ReturnItem`(`rei_WeightUnitID`) → `unt_ID`
- `dbo.LV_Return`(`ret_VolumeUnitID`) → `unt_ID`
- `dbo.LV_Return`(`ret_WeightUnitID`) → `unt_ID`
- `dbo.LV_ShipContainer`(`shc_LengthUnitID`) → `unt_ID`
- `dbo.LV_ShipContainer`(`shc_UnitID`) → `unt_ID`
- `dbo.LV_ShipContainer`(`shc_VolumeUnitID`) → `unt_ID`
- `dbo.LV_ShipContainer`(`shc_WeightUnitID`) → `unt_ID`
- `dbo.LV_Shipment`(`shp_VolumeUnitID`) → `unt_ID`
- `dbo.LV_Shipment`(`shp_WeightUnitID`) → `unt_ID`
- `dbo.LV_StandardPackType`(`sdp_LengthUnitID`) → `unt_ID`
- `dbo.LV_StandardPackType`(`sdp_UnitID`) → `unt_ID`
- `dbo.LV_StandardPackType`(`sdp_VolumeUnitID`) → `unt_ID`
- `dbo.LV_StandardPackType`(`sdp_WeightUnitID`) → `unt_ID`
- `dbo.LV_StockContainer`(`stc_LengthUnitID`) → `unt_ID`
- `dbo.LV_StockContainer`(`stc_UnitID`) → `unt_ID`
- `dbo.LV_StockContainer`(`stc_VolumeUnitID`) → `unt_ID`
- `dbo.LV_StockContainer`(`stc_WeightUnitID`) → `unt_ID`
- `dbo.LV_SupplierLayoutItem`(`sli_AreaUnitID`) → `unt_ID`
- `dbo.LV_SupplierLayoutItem`(`sli_LengthUnitID`) → `unt_ID`
- `dbo.LV_SupplierLayoutItem`(`sli_VolumeUnitID`) → `unt_ID`
- `dbo.LV_SupplierLayoutItem`(`sli_WeightUnitID`) → `unt_ID`
- `dbo.LV_Task`(`tsk_ContUnitID`) → `unt_ID`
- `dbo.LV_TruckModelCapacity`(`tmc_UnitID`) → `unt_ID`
- `dbo.LV_TruckModel`(`trm_LengthUnitID`) → `unt_ID`
- `dbo.LV_TruckModel`(`trm_VolumeUnitID`) → `unt_ID`
- `dbo.LV_TruckModel`(`trm_WeightUnitID`) → `unt_ID`
- `dbo.LV_UnitConversion`(`ucv_ConvertedUnitID`) → `unt_ID`
- `dbo.LV_UnitConversion`(`ucv_ReferenceUnitID`) → `unt_ID`
- `dbo.LV_UnitLang`(`untl_UnitID`) → `unt_ID`
- `dbo.ST_DocumentQtyColumnsUnit`(`Dqu_UnitID`) → `unt_ID`
- `dbo.ST_DocumentTransItem`(`dti_VolumeUnitID`) → `unt_ID`
- `dbo.ST_DocumentTransItem`(`dti_WeightUnitID`) → `unt_ID`
- `dbo.ST_DocumentTrans`(`dtr_VolumeUnitID`) → `unt_ID`
- `dbo.ST_DocumentTrans`(`dtr_WeightUnitID`) → `unt_ID`
- `dbo.ST_MyDataUnitUnit`(`muu_UnitID`) → `unt_ID`

## dbo.LV_UnitLang

Строк (оценка по sys.partitions): 56. Первичный ключ: `untl_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `untl_ID` | int | нет |  |
| `untl_UnitID` | int | да |  |
| `untl_Description` | nvarchar(64) | да |  |
| `untl_ShortDescription` | nvarchar(8) | да |  |
| `untl_LanguageID` | int | да |  |
| `untl_DomainID` | int | да |  |

Ссылается на:
- `untl_UnitID` → `dbo.LV_Unit`(`unt_ID`)

## dbo.LV_UnitType

Строк (оценка по sys.partitions): 2. Первичный ключ: `utp_ID`.

| Колонка | Тип | NULL | Примечание |
|---|---|---|---|
| `utp_ID` | int | нет |  |
| `utp_Code` | int | да |  |
| `utp_MessageCode` | varchar(64) | да |  |
| `utp_DomainID` | int | да |  |

На неё ссылаются:
- `dbo.LV_DimensionByType`(`udt_UnitTypeID`) → `utp_ID`
- `dbo.LV_Unit`(`unt_TypeID`) → `utp_ID`
