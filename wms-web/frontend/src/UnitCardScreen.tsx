import { useEffect, useRef, useState } from "react";
import {
  createUnit,
  deleteUnit,
  fetchUnitDictionaries,
  fetchUnitDetail,
  saveUnit,
  type DictionaryOption,
  UNITS_CHANGED_EVENT,
  type UnitConversionRow,
  type UnitDetail,
  type UnitDictionaries,
  type UnitGeneral,
  type UnitMeasureOption,
  type UnitPackType,
  type UnitSavePayload,
} from "./api";
import { Field, Flag, SelectField, errorText, toInteger, toNumber } from "./CardFields";
import {
  DeleteIcon,
  ExitIcon,
  HelpIcon,
  NewIcon,
  PrintIcon,
  ResetIcon,
} from "./ProductIcons";
import { Toast, ToastStack } from "./Toasts";

// «Единица - Управление» (021): карточка единицы измерения, три вкладки.
// Спецификация: docs/modules/02-unit.md.

type CardTab = "general" | "pack" | "attributes";

const CARD_TABS: Array<{ id: CardTab; label: string }> = [
  { id: "general", label: "Общие сведения" },
  { id: "pack", label: "Параметры типа упаковки" },
  { id: "attributes", label: "Атрибуты" },
];

function emptyPack(): UnitPackType {
  return {
    base_pack_type_id: null,
    geometry_id: null,
    length: null,
    width: null,
    height: null,
    length_unit_id: null,
    volume: null,
    volume_unit_id: null,
    dead_weight: null,
    weight_unit_id: null,
    max_weight: null,
    packing_volume: null,
    packing_height: null,
    packing_height_margin: null,
    weight_deviation: null,
    wdev_percent: false,
    bond_item_id: null,
    keep_empty_bond_in_loc: false,
    single_attr_per_item: null,
    sscc_code: null,
    empty_dimensions: false,
    container: false,
    single_content: false,
    retain_empty: false,
    mixed: false,
    packing_pack_type: false,
    multiple_billing_packs: false,
    transport_container: false,
    single_item: false,
  };
}

function emptyDetail(): UnitDetail {
  return {
    general: {
      unt_id: 0,
      code: null,
      description: null,
      short_description: null,
      type_id: null,
      dimension_id: null,
      conversion: null,
      conv_exponent: null,
      rounding: 0,
      is_base: false,
      variable_dead_weight: false,
      is_dimension_base: false,
      dimension_base_unit: null,
    },
    pack_type: emptyPack(),
    attributes: [],
    conversions: [],
  };
}

function measureOptions(list: UnitMeasureOption[]): DictionaryOption[] {
  return list.map(({ id, label }) => ({ id, label }));
}

// Коэффициент единицы к базовой: unt_Conversion × 10^unt_ConvExponent.
function measureFactor(unit: UnitMeasureOption | undefined): number {
  if (!unit || unit.is_base) return 1;
  return (unit.conversion ?? 1) * Math.pow(10, unit.conv_exponent ?? 0);
}

// Объем из габаритов и формы (021): прямоугольный — Д×Ш×В; цилиндрический —
// π×(Ш/2)²×В (ширина = диаметр, INFERRED). Пересчёт через коэффициенты единиц.
function computeVolume(
  pack: UnitPackType,
  dictionaries: UnitDictionaries | null,
): number | null {
  const { length, width, height, geometry_id, length_unit_id, volume_unit_id } = pack;
  if (!geometry_id || length === null || width === null || height === null) return null;
  const lengthFactor = measureFactor(
    dictionaries?.length_units.find((unit) => unit.id === length_unit_id),
  );
  const l = length * lengthFactor;
  const w = width * lengthFactor;
  const h = height * lengthFactor;
  const base = geometry_id === 2 ? Math.PI * (w / 2) ** 2 * h : l * w * h;
  const volumeFactor = measureFactor(
    dictionaries?.volume_units.find((unit) => unit.id === volume_unit_id),
  );
  const value = volumeFactor > 0 ? base / volumeFactor : base;
  return Math.round(value * 1e6) / 1e6;
}

function payloadFrom(detail: UnitDetail): UnitSavePayload {
  const g = detail.general;
  return {
    code: (g.code ?? "").trim(),
    description: g.description?.trim() || null,
    short_description: g.short_description?.trim() || null,
    type_id: g.type_id ?? 0,
    dimension_id: g.dimension_id ?? 0,
    conversion: g.conversion,
    conv_exponent: g.conv_exponent,
    rounding: g.rounding ?? 0,
    is_base: g.is_base,
    variable_dead_weight: g.variable_dead_weight,
    pack_type: detail.pack_type,
    attributes: detail.attributes
      .filter((row) => row.attribute_id !== null && row.attribute_id > 0)
      .map((row) => ({
        attribute_id: row.attribute_id as number,
        value: (row.value ?? "").trim(),
      })),
    conversions: detail.conversions
      .filter((row) => row.reference_unit_id !== null && row.reference_unit_id > 0)
      .map((row) => ({
        reference_unit_id: row.reference_unit_id as number,
        conversion: row.conversion as number,
        conv_exponent: row.conv_exponent ?? 0,
      })),
  };
}

export default function UnitCardScreen({
  unitId,
  onClose,
  onOpenSearch,
}: {
  unitId: number;
  onClose: () => void;
  onOpenSearch?: () => void;
}) {
  const [activeTab, setActiveTab] = useState<CardTab>("general");
  const [detail, setDetail] = useState<UnitDetail | null>(null);
  const [dictionaries, setDictionaries] = useState<UnitDictionaries | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);
  const [noChangesAsk, setNoChangesAsk] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [dirtyNotice, setDirtyNotice] = useState(false);
  const [activeAttrKey, setActiveAttrKey] = useState<number | null>(null);
  const nextAttrKeyRef = useRef(-1);
  // Стрелки навигации листают справочник внутри окна (как в оригинале 021),
  // не трогая вкладку рабочей области.
  const [viewId, setViewId] = useState(unitId);

  useEffect(() => {
    setViewId(unitId);
  }, [unitId]);

  useEffect(() => {
    setDirtyNotice(dirty);
  }, [dirty]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    const cardPromise =
      viewId > 0 ? fetchUnitDetail(viewId) : Promise.resolve(emptyDetail());
    Promise.all([cardPromise, fetchUnitDictionaries()])
      .then(([card, dicts]) => {
        if (cancelled) return;
        setDetail(card);
        setDictionaries(dicts);
        setDirty(false);
      })
      .catch((err) => {
        if (!cancelled) setError(errorText(err, "Не удалось загрузить карточку единицы"));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [viewId, reloadKey]);

  function updateGeneral<K extends keyof UnitGeneral>(key: K, value: UnitGeneral[K]) {
    setDetail((current) =>
      current ? { ...current, general: { ...current.general, [key]: value } } : current,
    );
    setDirty(true);
  }

  function updatePack(patch: Partial<UnitPackType>) {
    setDetail((current) => {
      if (!current) return current;
      let next = { ...current.pack_type, ...patch };
      // Смена формы обнуляет габариты и объем (021).
      if (patch.geometry_id !== undefined && patch.geometry_id !== current.pack_type.geometry_id) {
        next = { ...next, length: null, width: null, height: null, volume: null };
      }
      const dimsChanged = (
        ["length", "width", "height", "length_unit_id", "volume_unit_id", "geometry_id"] as const
      ).some((key) => patch[key] !== undefined);
      if (dimsChanged) {
        next = { ...next, volume: computeVolume(next, dictionaries) };
      }
      return { ...current, pack_type: next };
    });
    setDirty(true);
  }

  function updateAttribute(index: number, patch: Partial<UnitDetail["attributes"][number]>) {
    setDetail((current) => {
      if (!current) return current;
      const rows = current.attributes.map((row, rowIndex) =>
        rowIndex === index ? { ...row, ...patch } : row,
      );
      return { ...current, attributes: rows };
    });
    setDirty(true);
  }

  function addAttribute() {
    const id = nextAttrKeyRef.current--;
    setDetail((current) =>
      current
        ? {
            ...current,
            attributes: [
              ...current.attributes,
              { id, attribute_id: null, attribute: null, value: "" },
            ],
          }
        : current,
    );
    setActiveAttrKey(id);
    setDirty(true);
  }

  function changeAttribute(index: number, attributeId: number | null) {
    const attribute = dictionaries?.product_attributes.find((item) => item.id === attributeId);
    updateAttribute(index, {
      attribute_id: attributeId,
      attribute: attribute?.label ?? null,
      value: "",
    });
  }

  function removeAttribute(index: number) {
    const removed = detail?.attributes[index];
    if (removed) {
      setActiveAttrKey((current) => (current === removed.id ? null : current));
    }
    setDetail((current) =>
      current
        ? { ...current, attributes: current.attributes.filter((_, rowIndex) => rowIndex !== index) }
        : current,
    );
    setDirty(true);
  }

  function updateConversion(index: number, patch: Partial<UnitConversionRow>) {
    setDetail((current) => {
      if (!current) return current;
      return {
        ...current,
        conversions: current.conversions.map((row, rowIndex) =>
          rowIndex === index ? { ...row, ...patch } : row,
        ),
      };
    });
    setDirty(true);
  }

  // Строка «*» внизу таблицы «Преобразование единиц»: коэффициент 1,
  // степень 10 = 0; базовую единицу пользователь выбирает из списка.
  function addConversion() {
    setDetail((current) =>
      current
        ? {
            ...current,
            conversions: [
              ...current.conversions,
              {
                id: -Date.now(),
                reference_unit_id: null,
                conversion: 1,
                conv_exponent: 0,
              },
            ],
          }
        : current,
    );
    setDirty(true);
  }

  function removeConversion(index: number) {
    setDetail((current) =>
      current
        ? { ...current, conversions: current.conversions.filter((_, rowIndex) => rowIndex !== index) }
        : current,
    );
    setDirty(true);
  }

  async function handleSave() {
    if (!detail) return;
    if (!dirty) {
      setNoChangesAsk(true);
      return;
    }
    await performSave();
  }

  async function performSave() {
    if (!detail) return;
    const payload = payloadFrom(detail);
    if (!payload.code) {
      setNotice("Укажите код единицы — без него сохранение невозможно");
      return;
    }
    if (!payload.type_id || !payload.dimension_id) {
      setNotice("Выберите тип и размеры единицы");
      return;
    }
    if (payload.attributes.some((row) => !row.value)) {
      setNotice("Укажите значение каждого атрибута или удалите пустую строку");
      return;
    }
    for (let index = 0; index < detail.conversions.length; index += 1) {
      const row = detail.conversions[index];
      if (!row.reference_unit_id) {
        setNotice(`Строка преобразования ${index + 1}: выберите базовую единицу`);
        return;
      }
      if (detail.general.unt_id > 0 && row.reference_unit_id === detail.general.unt_id) {
        setNotice("Единица не может преобразовываться сама в себя");
        return;
      }
      if (row.conversion === null || row.conversion <= 0) {
        setNotice(`Строка преобразования ${index + 1}: укажите коэффициент больше 0`);
        return;
      }
    }
    const refs = detail.conversions.map((row) => row.reference_unit_id);
    if (new Set(refs).size !== refs.length) {
      setNotice("Базовая единица повторяется в списке преобразований");
      return;
    }
    if (detail.general.unt_id <= 0) {
      try {
        const created = await createUnit(payload);
        setDetail(created);
        setViewId(created.general.unt_id);
        setNotice("Единица создана");
        setDirty(false);
        window.dispatchEvent(new Event(UNITS_CHANGED_EVENT));
      } catch (err) {
        setNotice(errorText(err, "Не удалось создать единицу"));
      }
      return;
    }
    try {
      const saved = await saveUnit(detail.general.unt_id, payload);
      setDetail(saved);
      setNotice("Карточка сохранена");
      setDirty(false);
      window.dispatchEvent(new Event(UNITS_CHANGED_EVENT));
    } catch (err) {
      setNotice(errorText(err, "Не удалось сохранить карточку"));
    }
  }

  async function handleDelete() {
    if (!detail) return;
    if (detail.general.unt_id <= 0) {
      onClose();
      return;
    }
    const label = detail.general.code ?? `#${detail.general.unt_id}`;
    if (!window.confirm(`Удалить единицу «${label}»?`)) return;
    try {
      await deleteUnit(detail.general.unt_id);
      window.dispatchEvent(new Event(UNITS_CHANGED_EVENT));
      onClose();
    } catch (err) {
      setNotice(errorText(err, "Не удалось удалить единицу"));
    }
  }

  function handleReset() {
    setReloadKey((key) => key + 1);
    setNotice(null);
  }

  const navUnits = dictionaries?.units ?? [];
  const navIndex = navUnits.findIndex((unit) => unit.id === (detail?.general.unt_id ?? 0));
  const canNavigate = navIndex >= 0 && navUnits.length > 1;

  function navigateTo(index: number) {
    if (!canNavigate || index < 0 || index >= navUnits.length || index === navIndex) return;
    if (dirty && !window.confirm("Закрыть карточку без сохранения?")) return;
    setViewId(navUnits[index].id);
  }

  function renderGeneral() {
    if (!detail) return null;
    const g = detail.general;
    const referenceUnits = (dictionaries?.units ?? []).filter(
      (unit) => unit.id !== g.unt_id,
    );
    return (
      <div className="pc-tab-body">
        <div className="pc-grid-3">
        <Field
          label="Код"
          value={g.code}
          onChange={(value) => updateGeneral("code", value)}
        />
        <Field
          label="Описание"
          value={g.description}
          onChange={(value) => updateGeneral("description", value)}
          suffix={
            <button
              type="button"
              className="pc-field__ellipsis"
              title="Открыть «Единица - Поиск»"
              onClick={onOpenSearch}
            >
              ...
            </button>
          }
        />
        <Field
          label="Краткое описание"
          value={g.short_description}
          onChange={(value) => updateGeneral("short_description", value)}
          hint="untl_ShortDescription — nvarchar(8)"
          suffix={
            <button
              type="button"
              className="pc-field__ellipsis"
              title="Открыть «Единица - Поиск»"
              onClick={onOpenSearch}
            >
              ...
            </button>
          }
        />
        <SelectField
          label="Тип"
          value={g.type_id}
          options={dictionaries?.unit_types ?? []}
          onChange={(value) => updateGeneral("type_id", value)}
        />
        <SelectField
          label="Размеры"
          value={g.dimension_id}
          options={dictionaries?.dimensions ?? []}
          onChange={(value) => updateGeneral("dimension_id", value)}
        />
        <div className="uc-coeff">
          <Field
            label="Коэффициент преобразования к опорной единице"
            value={g.conversion}
            onChange={(value) => updateGeneral("conversion", toNumber(value))}
            hint="Коэффициент к базовой единице размерности"
            suffix={
              g.dimension_base_unit ? (
                <span className="uc-basehint">{g.dimension_base_unit}</span>
              ) : undefined
            }
          />
        </div>
        <Field
          label="Степень 10"
          value={g.conv_exponent}
          onChange={(value) => updateGeneral("conv_exponent", toInteger(value))}
          hint="Замена коэффициента при многих нулях (мм³→м³: −9)"
        />
        <Field
          label="Округление"
          value={g.rounding}
          onChange={(value) => updateGeneral("rounding", toInteger(value))}
          hint="Число десятичных цифр (0–18)"
        />
        <div className="pc-field">
          <span className="ps-label">Признаки</span>
          <Flag
            label="Базовая единица"
            checked={g.is_dimension_base}
            disabled
            onChange={() => undefined}
            hint="Базовая единица размерности (LV_Dimension.dim_BaseUnitID) — только чтение"
          />
          <Flag
            label="Единица по умолчанию"
            checked={g.is_base}
            onChange={(checked) => updateGeneral("is_base", checked)}
            hint="unt_DefaultLED; при сохранении синхронизируется dim_BaseUnitID"
          />
        </div>
        </div>
        <div className="uc-conv">
          <div className="uc-conv__bar">Преобразование единиц</div>
          <div className="uc-conv__wrap">
            <table className="pc-table uc-conv__table" aria-label="Преобразование единиц">
              <colgroup>
                <col style={{ width: 22 }} />
                <col />
                <col style={{ width: 125 }} />
                <col style={{ width: 105 }} />
                <col style={{ width: 28 }} />
              </colgroup>
              <thead>
                <tr>
                  <th className="uc-conv__marker" aria-label="Маркер строки" />
                  <th>Базовая единица</th>
                  <th>Фактор преобр</th>
                  <th>Степень 10</th>
                  <th aria-label="Действия" />
                </tr>
              </thead>
              <tbody>
                {detail.conversions.map((row, index) => (
                  <tr key={row.id}>
                    <td className="uc-conv__marker" />
                    <td>
                      <select
                        className="ps-grid-select"
                        aria-label="Базовая единица"
                        value={row.reference_unit_id ?? ""}
                        onChange={(event) =>
                          updateConversion(index, {
                            reference_unit_id: event.target.value
                              ? Number(event.target.value)
                              : null,
                          })
                        }
                      >
                        <option value="" />
                        {referenceUnits.map((unit) => (
                          <option key={unit.id} value={unit.id}>
                            {unit.label}
                          </option>
                        ))}
                        {row.reference_unit_id !== null &&
                          !referenceUnits.some((unit) => unit.id === row.reference_unit_id) && (
                            <option value={row.reference_unit_id}>
                              #{row.reference_unit_id}
                            </option>
                          )}
                      </select>
                    </td>
                    <td>
                      <input
                        className="ps-grid-input uc-conv__num"
                        aria-label="Фактор преобразования"
                        inputMode="decimal"
                        value={row.conversion ?? ""}
                        onChange={(event) =>
                          updateConversion(index, { conversion: toNumber(event.target.value) })
                        }
                      />
                    </td>
                    <td>
                      <input
                        className="ps-grid-input uc-conv__num"
                        aria-label="Степень 10"
                        inputMode="numeric"
                        value={row.conv_exponent ?? ""}
                        onChange={(event) =>
                          updateConversion(index, { conv_exponent: toInteger(event.target.value) })
                        }
                      />
                    </td>
                    <td className="uc-conv__actions">
                      <button
                        type="button"
                        className="ps-grid-remove"
                        title="Удалить преобразование"
                        aria-label="Удалить преобразование"
                        onClick={() => removeConversion(index)}
                      >
                        ×
                      </button>
                    </td>
                  </tr>
                ))}
                <tr className="uc-conv__add-row" title="Добавить преобразование" onClick={addConversion}>
                  <td className="uc-conv__marker">
                    <button
                      type="button"
                      className="uc-conv__add"
                      title="Добавить преобразование"
                      aria-label="Добавить преобразование"
                      onClick={(event) => {
                        event.stopPropagation();
                        addConversion();
                      }}
                    >
                      *
                    </button>
                  </td>
                  <td colSpan={4} />
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  function renderPack() {
    if (!detail) return null;
    const p = detail.pack_type;
    const g = detail.general;
    const bondProducts = dictionaries?.bond_products ?? [];
    return (
      <div className="pc-tab-body uc-pack">
        <div className="uc-pack__top">
          <Field
            label="Длина"
            value={p.length}
            onChange={(value) => updatePack({ length: toNumber(value) })}
          />
          <Field
            label="Ширина"
            value={p.width}
            onChange={(value) => updatePack({ width: toNumber(value) })}
            width={95}
            hint="Для цилиндрической формы — диаметр"
          />
          <Field
            label="Высота"
            value={p.height}
            onChange={(value) => updatePack({ height: toNumber(value) })}
          />
          <SelectField
            label="Единица"
            value={p.length_unit_id}
            options={measureOptions(dictionaries?.length_units ?? [])}
            onChange={(value) => updatePack({ length_unit_id: value })}
            hint="Единица длины"
          />
          <Field
            label="Объем"
            value={p.volume}
            onChange={() => undefined}
            readOnly
            hint="Вычисляется из габаритов и формы: Д×Ш×В или π×(Ш/2)²×В"
          />
          <SelectField
            label="Единица"
            value={p.volume_unit_id}
            options={measureOptions(dictionaries?.volume_units ?? [])}
            onChange={(value) => updatePack({ volume_unit_id: value })}
            hint="Единица объема"
          />
          <div className="uc-pack__base-pack">
            <SelectField
              label="Базовый тип упаковки"
              value={p.base_pack_type_id}
              options={dictionaries?.base_pack_types ?? []}
              onChange={(value) => updatePack({ base_pack_type_id: value })}
            />
          </div>
          <Field
            label="Вес упаковки"
            value={p.dead_weight}
            onChange={(value) => updatePack({ dead_weight: toNumber(value) })}
          />
          <SelectField
            label="Единица"
            value={p.weight_unit_id}
            options={measureOptions(dictionaries?.weight_units ?? [])}
            onChange={(value) => updatePack({ weight_unit_id: value })}
            hint="Единица веса"
          />
          <div className="uc-pack__empty-dims">
            <Flag
              label="Размеры пустой упаковки"
              checked={p.empty_dimensions}
              onChange={(checked) => updatePack({ empty_dimensions: checked })}
            />
          </div>
          <div className="uc-pack__geometry">
            <SelectField
              label="Форма"
              value={p.geometry_id}
              options={dictionaries?.geometries ?? []}
              onChange={(value) => updatePack({ geometry_id: value })}
              hint="Смена формы обнуляет габариты и объем"
            />
          </div>
        </div>

        <div className="uc-pack__cols">
          <div className="uc-pack__col uc-pack__col--left">
            <div className="uc-pack__checks">
              <Flag
                label="Единица хранения"
                checked={p.container}
                onChange={(checked) => updatePack({ container: checked })}
              />
              <Flag
                label="Единое содержимое"
                checked={p.single_content}
                onChange={(checked) => updatePack({ single_content: checked })}
                disabled={!p.container}
              />
              <Flag
                label="Не удалять пустой"
                checked={p.retain_empty}
                onChange={(checked) => updatePack({ retain_empty: checked })}
                disabled={!p.container}
              />
              <Flag
                label="Разрешить смешанное содержимое"
                checked={p.mixed}
                onChange={(checked) => updatePack({ mixed: checked })}
              />
              <Flag
                label="Тип упаковки"
                checked={p.packing_pack_type}
                onChange={(checked) => updatePack({ packing_pack_type: checked })}
              />
              <Flag
                label="Множество биллинговых упаковок"
                checked={p.multiple_billing_packs}
                onChange={(checked) => updatePack({ multiple_billing_packs: checked })}
                disabled={!p.packing_pack_type}
              />
              <Flag
                label="Транспортировочный контейнер"
                checked={p.transport_container}
                onChange={(checked) => updatePack({ transport_container: checked })}
              />
              <Flag
                label="Хранение одного товара"
                checked={p.single_item}
                onChange={(checked) => updatePack({ single_item: checked })}
                disabled={!p.container}
              />
              <Flag
                label="Нестандартная тара"
                checked={g.variable_dead_weight}
                onChange={(checked) => updateGeneral("variable_dead_weight", checked)}
              />
            </div>
            <div className="uc-pack__sscc">
              <Field
                label="Номер SSCC"
                value={p.sscc_code}
                onChange={(value) => updatePack({ sscc_code: toInteger(value) })}
                width={218}
                disabled={!p.container}
                hint="Доступно только при признаке «Единица хранения»"
              />
            </div>
            <label
              className="uc-pack__single-attr"
              title="Единый атрибут для товара (sdp_SingleAttrPerItem)"
            >
              <span className="visually-hidden">Единый атрибут для товара</span>
              <input
                className="ps-input"
                aria-label="Единый атрибут для товара"
                value={p.single_attr_per_item ?? ""}
                maxLength={512}
                onChange={(event) => updatePack({ single_attr_per_item: event.target.value })}
              />
            </label>
          </div>

          <div className="uc-pack__col uc-pack__col--right">
            <div className="uc-pack__metrics">
              <Field
                label="Макс. Вес"
                value={p.max_weight}
                onChange={(value) => updatePack({ max_weight: toNumber(value) })}
              />
              <Field
                label="Максимальный объем"
                value={p.packing_volume}
                onChange={(value) => updatePack({ packing_volume: toNumber(value) })}
              />
              <Field
                label="Высота упаковки"
                value={p.packing_height}
                onChange={(value) => updatePack({ packing_height: toNumber(value) })}
              />
              <label
                className="pc-field uc-pack__margin"
                title="Диапазон отклонения высоты упаковки, %"
              >
                <span className="ps-label">Диапазон</span>
                <span className="uc-pack__margin-box">
                  <input
                    className="ps-input"
                    aria-label="Диапазон"
                    inputMode="decimal"
                    value={p.packing_height_margin ?? ""}
                    onChange={(event) =>
                      updatePack({ packing_height_margin: toNumber(event.target.value) })
                    }
                  />
                  <span className="uc-pack__percent" aria-hidden="true">
                    %
                  </span>
                </span>
              </label>
              <Field
                label="Лимит колебания веса"
                value={p.weight_deviation}
                onChange={(value) => updatePack({ weight_deviation: toNumber(value) })}
                hint="Допустимое отклонение веса (sdp_WeightDeviation)"
              />
              <label
                className="ps-check pc-flag uc-pack__wdev-check"
                title="Лимит колебания веса задан в процентах"
              >
                <input
                  type="checkbox"
                  checked={p.wdev_percent}
                  onChange={(event) => updatePack({ wdev_percent: event.target.checked })}
                />
                <span>в %</span>
              </label>
            </div>
            <label className="pc-field uc-pack__bond" title="Возвращаемый товар (sdp_BondItemID)">
              <span className="ps-label">Возвращаемый</span>
              <select
                className="ps-input ps-select"
                aria-label="Возвращаемый"
                value={p.bond_item_id ?? ""}
                onChange={(event) =>
                  updatePack({
                    bond_item_id: event.target.value ? Number(event.target.value) : null,
                  })
                }
              >
                <option value="" />
                {bondProducts.map((option) => (
                  <option key={option.id} value={option.id}>
                    {option.label}
                  </option>
                ))}
                {p.bond_item_id !== null &&
                  !bondProducts.some((option) => option.id === p.bond_item_id) && (
                    <option value={p.bond_item_id}>#{p.bond_item_id}</option>
                  )}
              </select>
            </label>
            <div className="uc-pack__monitor">
              <Flag
                label="Отслеживать пустую тару в ячейке"
                checked={p.keep_empty_bond_in_loc}
                onChange={(checked) => updatePack({ keep_empty_bond_in_loc: checked })}
              />
            </div>
          </div>
        </div>
      </div>
    );
  }

  function renderAttributes() {
    if (!detail) return null;
    const attributes = dictionaries?.product_attributes ?? [];
    return (
      <div className="uc-attr">
        <div className="ps-attr-wrap">
          <table className="ps-attr-grid" aria-label="Атрибуты упаковки единицы">
            <colgroup>
              <col style={{ width: "20px" }} />
              <col style={{ width: "220px" }} />
              <col style={{ width: "250px" }} />
              <col style={{ width: "170px" }} />
              <col style={{ width: "28px" }} />
              <col />
            </colgroup>
            <thead>
              <tr>
                <th className="ps-attr-grid__marker" aria-label="Текущая строка" />
                <th>Название атрибута</th>
                <th>Код</th>
                <th>Значение</th>
                <th className="ps-attr-grid__actions" aria-label="Действия" />
                <th className="ps-attr-grid__filler" aria-hidden="true" />
              </tr>
            </thead>
            <tbody>
              {detail.attributes.map((row, index) => {
                const dictionary = attributes.find((item) => item.id === row.attribute_id);
                const options = dictionary?.options ?? [];
                const value = row.value ?? "";
                const hasOption = options.some((option) => option.value === value);
                return (
                  <tr key={row.id} className="ps-attr-grid__row">
                    <td className="ps-attr-grid__marker">
                      {row.id === activeAttrKey ? "▶" : ""}
                    </td>
                    <td>
                      <select
                        className="ps-grid-select"
                        aria-label="Название атрибута"
                        value={row.attribute_id === null ? "" : String(row.attribute_id)}
                        onFocus={() => setActiveAttrKey(row.id)}
                        onChange={(event) =>
                          changeAttribute(
                            index,
                            event.target.value ? Number(event.target.value) : null,
                          )
                        }
                      >
                        <option value="" />
                        {attributes.map((item) => (
                          <option key={item.id} value={String(item.id)}>
                            {item.label}
                          </option>
                        ))}
                        {row.attribute_id !== null &&
                          !attributes.some((item) => item.id === row.attribute_id) && (
                            <option value={String(row.attribute_id)}>
                              {row.attribute ?? `#${row.attribute_id}`}
                            </option>
                          )}
                      </select>
                    </td>
                    <td>
                      {row.attribute_id === null ? null : options.length === 0 ? (
                        <span
                          className="ps-grid-muted"
                          title="Для атрибута нет списка значений — введите значение вручную"
                        >
                          —
                        </span>
                      ) : (
                        <select
                          className="ps-grid-select"
                          aria-label="Код атрибута"
                          value={hasOption ? value : ""}
                          onFocus={() => setActiveAttrKey(row.id)}
                          onChange={(event) =>
                            updateAttribute(index, { value: event.target.value })
                          }
                        >
                          <option value="">—</option>
                          {options.map((option, optionIndex) => (
                            <option key={`${option.value}-${optionIndex}`} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      )}
                    </td>
                    <td>
                      <input
                        className="ps-grid-input"
                        aria-label="Значение атрибута"
                        value={value}
                        maxLength={256}
                        onFocus={() => setActiveAttrKey(row.id)}
                        onChange={(event) =>
                          updateAttribute(index, { value: event.target.value })
                        }
                      />
                    </td>
                    <td className="ps-attr-grid__actions">
                      <button
                        type="button"
                        className="ps-grid-remove"
                        title="Удалить строку атрибута"
                        aria-label="Удалить строку атрибута"
                        onClick={() => removeAttribute(index)}
                      >
                        ×
                      </button>
                    </td>
                    <td className="ps-attr-grid__filler" aria-hidden="true" />
                  </tr>
                );
              })}
              <tr className="ps-attr-grid__add-row">
                <td className="ps-attr-grid__marker">
                  <button
                    type="button"
                    className="uc-attr__add"
                    title="Добавить строку атрибута"
                    aria-label="Добавить строку атрибута"
                    onClick={addAttribute}
                  >
                    *
                  </button>
                </td>
                <td colSpan={5} />
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  function renderTab() {
    if (loading && !detail) return <div className="pc-message">Загрузка…</div>;
    if (error) return <div className="pc-message pc-message--error">{error}</div>;
    if (!detail) return null;
    if (activeTab === "general") return renderGeneral();
    if (activeTab === "pack") return renderPack();
    return renderAttributes();
  }

  return (
    <section className="product-card" aria-label="Единица - Управление">
      <div className="ps-toolbar" role="toolbar" aria-label="Команды экрана Единица - Управление">
        <button type="button" className="ps-tool" onClick={handleSave}>
          <NewIcon />
          <span>Внести изменения</span>
        </button>
        <button type="button" className="ps-tool" onClick={handleReset}>
          <ResetIcon />
          <span>Сброс</span>
        </button>
        <button
          type="button"
          className="ps-tool"
          onClick={() => setNotice("Справка по справочнику единиц: docs/modules/02-unit.md")}
        >
          <HelpIcon />
          <span>Помощь</span>
        </button>
        <button type="button" className="ps-tool" onClick={onClose}>
          <ExitIcon />
          <span>Выход</span>
        </button>
        <button
          type="button"
          className="ps-tool ps-tool--icon"
          aria-label="Печать"
          title="Печать"
          onClick={() => window.print()}
        >
          <PrintIcon />
          <span className="ps-caret" aria-hidden="true" />
        </button>
        <button
          type="button"
          className="ps-tool ps-tool--icon"
          aria-label="Удалить"
          title="Удалить"
          onClick={handleDelete}
        >
          <DeleteIcon />
        </button>
        <div className="pu-nav" role="group" aria-label="Навигация по справочнику единиц">
          <button
            type="button"
            className="ps-tool pu-nav__btn"
            aria-label="Первая единица"
            disabled={!canNavigate || navIndex <= 0}
            onClick={() => navigateTo(0)}
          >
            |◀
          </button>
          <button
            type="button"
            className="ps-tool pu-nav__btn"
            aria-label="Предыдущая единица"
            disabled={!canNavigate || navIndex <= 0}
            onClick={() => navigateTo(navIndex - 1)}
          >
            ◀
          </button>
          <button
            type="button"
            className="ps-tool pu-nav__btn"
            aria-label="Следующая единица"
            disabled={!canNavigate || navIndex >= navUnits.length - 1}
            onClick={() => navigateTo(navIndex + 1)}
          >
            ▶
          </button>
          <button
            type="button"
            className="ps-tool pu-nav__btn"
            aria-label="Последняя единица"
            disabled={!canNavigate || navIndex >= navUnits.length - 1}
            onClick={() => navigateTo(navUnits.length - 1)}
          >
            ▶|
          </button>
        </div>
      </div>

      <ToastStack>
        {notice && <Toast text={notice} onClose={() => setNotice(null)} />}
        {dirtyNotice && (
          <Toast
            text="Есть несохранённые изменения."
            onClose={() => setDirtyNotice(false)}
          />
        )}
      </ToastStack>

      <div className="ps-tabs-row">
        <div className="ps-filter-tabs" role="tablist" aria-label="Разделы карточки единицы">
          {CARD_TABS.map((tab) => {
            const active = tab.id === activeTab;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={active}
                className={`ps-filter-tab${active ? " ps-filter-tab--active" : ""}`}
                onClick={() => setActiveTab(tab.id)}
              >
                {tab.label}
              </button>
            );
          })}
        </div>
      </div>

      <div className="pc-panel" role="tabpanel" aria-label="Раздел карточки единицы">
        {renderTab()}
      </div>

      {noChangesAsk && (
        <div className="ps-modal">
          <div
            className="ps-modal__dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="uc-nochanges-title"
          >
            <div className="ps-modal__title" id="uc-nochanges-title">
              Изменений не было
            </div>
            <p className="ps-modal__text">
              Запись не менялась. Сохранить без изменений или выйти?
            </p>
            <div className="ps-modal__actions">
              <button
                type="button"
                className="ps-modal__button ps-modal__button--yes"
                onClick={() => {
                  setNoChangesAsk(false);
                  void performSave();
                }}
              >
                Сохранить
              </button>
              <button
                type="button"
                className="ps-modal__button"
                onClick={() => {
                  setNoChangesAsk(false);
                  onClose();
                }}
              >
                Выйти
              </button>
              <button
                type="button"
                className="ps-modal__button"
                autoFocus
                onClick={() => setNoChangesAsk(false)}
              >
                Отмена
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
