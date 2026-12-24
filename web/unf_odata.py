import base64
import datetime
import json
import os
import pathlib
import urllib.error
import urllib.parse
import urllib.request


def _load_env() -> dict[str, str]:
    env = dict(os.environ)
    env_path = pathlib.Path(__file__).resolve().parent.parent / ".env"
    if env_path.exists():
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env.setdefault(k.strip(), v.strip())
    return env


def _request(method: str, entity: str, params: dict | None = None, payload: dict | None = None) -> dict:
    env = _load_env()
    base = env["UNF_ODATA_URL"].rstrip("/")
    user = env["UNF_ODATA_USER"]
    pw = env["UNF_ODATA_PASS"]
    auth = base64.b64encode(f"{user}:{pw}".encode("utf-8")).decode("ascii")

    query = dict(params or {})
    query["$format"] = "json"
    url = f"{base}/{urllib.parse.quote(entity, safe='')}?{urllib.parse.urlencode(query, quote_via=urllib.parse.quote)}"

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    headers = {"Authorization": f"Basic {auth}"}
    if body is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"

    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"1C UNF OData HTTP {exc.code}: {detail}") from exc


def _escape_odata(value: str) -> str:
    return value.replace("'", "''")


def get_or_create_counterparty(name: str, inn: str = "") -> str:
    clean_name = (name or "Клиент Dani Systems").strip()[:100]
    clean_inn = "".join(ch for ch in (inn or "") if ch.isdigit())

    if clean_inn:
        res = _request(
            "GET",
            "Catalog_Контрагенты",
            params={"$filter": f"ИНН eq '{clean_inn}' and DeletionMark eq false", "$top": "1"},
        )
        if res.get("value"):
            return res["value"][0]["Ref_Key"]

    res = _request(
        "GET",
        "Catalog_Контрагенты",
        params={"$filter": f"Description eq '{_escape_odata(clean_name)}' and DeletionMark eq false", "$top": "1"},
    )
    if res.get("value"):
        return res["value"][0]["Ref_Key"]

    payload = {"Description": clean_name}
    if clean_inn:
        payload["ИНН"] = clean_inn
    created = _request("POST", "Catalog_Контрагенты", payload=payload)
    return created["Ref_Key"]


def get_or_create_item(title: str) -> str:
    env = _load_env()
    clean_title = title.strip()[:100]
    res = _request(
        "GET",
        "Catalog_Номенклатура",
        params={"$filter": f"Description eq '{_escape_odata(clean_title)}' and DeletionMark eq false", "$top": "1"},
    )
    if res.get("value"):
        return res["value"][0]["Ref_Key"]

    created = _request(
        "POST",
        "Catalog_Номенклатура",
        payload={
            "Description": clean_title,
            "ЕдиницаИзмерения_Key": env["UNF_UNIT_PCS_KEY"],
            "СтавкаНДС_Key": env["UNF_VAT_NONE_KEY"],
        },
    )
    return created["Ref_Key"]


def get_or_create_contract(cp_key: str, client_inn: str = "", title: str = "Основной договор (оферта Dani Systems)") -> str:
    env = _load_env()
    clean_title = title.strip()[:100]
    res = _request(
        "GET",
        "Catalog_ДоговорыКонтрагентов",
        params={
            "$filter": (
                f"Owner eq cast(guid'{cp_key}', 'Catalog_Контрагенты') "
                f"and Description eq '{_escape_odata(clean_title)}' "
                f"and DeletionMark eq false"
            ),
            "$top": "1",
        },
    )
    if res.get("value"):
        return res["value"][0]["Ref_Key"]

    created = _request(
        "POST",
        "Catalog_ДоговорыКонтрагентов",
        payload={
            "Description": clean_title,
            "НомерДоговора": f"ОФ-{''.join(ch for ch in (client_inn or '') if ch.isdigit())}" if any(ch.isdigit() for ch in (client_inn or "")) else "ОФ-БН",
            "Owner": cp_key,
            "Owner_Type": "StandardODATA.Catalog_Контрагенты",
            "Организация_Key": env["UNF_ORG_KEY"],
            "БанковскийСчетПоУмолчанию_Key": env["UNF_BANK_KEY"],
            "ВидДоговора": "СПокупателем",
            "ДатаДоговора": datetime.datetime.now().strftime("%Y-%m-%dT00:00:00"),
            "ДоговорПодписан": True,
            "СпособРазнесенияОплатыПоУмолчанию": "Автоматически",
            "СпособЗачетаПредоплатыПоУмолчанию": "Автоматически",
        },
    )
    return created["Ref_Key"]

def create_unf_invoice(
    client_name: str,
    items: list[tuple[str, int | float]],
    client_inn: str = "",
    comment: str = "",
    posted: bool = False,
) -> dict:
    """
    items: список кортежей (наименование_строки, сумма_в_рублях),
    подписка 1С:Фреш и услуги Dani Systems передаются отдельными элементами.
    """
    env = _load_env()
    cp_key = get_or_create_counterparty(client_name, inn=client_inn)
    contract_key = get_or_create_contract(cp_key, client_inn=client_inn)
    vat_none = env["UNF_VAT_NONE_KEY"]

    rows = []
    for idx, (title, amount) in enumerate(items, start=1):
        price = round(float(amount), 2)
        if price <= 0:
            continue
        item_key = get_or_create_item(title)
        rows.append({
            "LineNumber": str(idx),
            "Номенклатура_Key": item_key,
            "Содержание": title.strip(),
            "Количество": 1,
            "Цена": price,
            "Сумма": price,
            "СтавкаНДС_Key": vat_none,
            "СуммаНДС": 0,
            "Всего": price,
        })

    if not rows:
        raise ValueError("Нет позиций с положительной суммой для выставления счёта в УНФ")

    doc = _request(
        "POST",
        "Document_СчетНаОплату",
        payload={
            "Date": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            "Posted": posted,
            "Организация_Key": env["UNF_ORG_KEY"],
            "БанковскийСчет_Key": env["UNF_BANK_KEY"],
            "Контрагент_Key": cp_key,
            "Договор_Key": contract_key,
            "Комментарий": comment.strip(),
            "Запасы": rows,
        },
    )
    return {
        "ref_key": doc.get("Ref_Key", ""),
        "number": doc.get("Number", ""),
        "total": doc.get("СуммаДокумента", 0),
    }
