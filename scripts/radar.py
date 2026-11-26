"""Robô semanal do Orienta EAD.

Percorre, uma a uma, as instituições de data/fontes.json: abre a página
inicial, localiza o núcleo de EaD/UAB (NEaD, CEAD, SEaD, DEAD, CREAD, CEFOR,
campus virtual, coordenação UAB...) e as páginas de editais, e registra links
cujo texto indica seleção de docência EaD ou ingresso de estudantes EaD.
Também lê os portais de descoberta e as listas-mestras (ABRUEM e CAPES/UAB).

O que o robô encontra vai para data/radar.json como "não confirmado". Só
entra em data/docentes.json ou data/estudantes.json depois da leitura do
edital na fonte oficial (rodada de conferência).

Uso: python scripts/radar.py [--limite N]
"""
from __future__ import annotations

import argparse, csv, datetime as dt, io, json, pathlib, re, sys, unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlparse

import requests
import urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings()
ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TZ = dt.timezone(dt.timedelta(hours=-3))
HOJE = dt.datetime.now(TZ).date().isoformat()
UA = "OrientaEAD-radar/1.0 (+https://pablojacinto.github.io/oportunidades-ead/; leitura semanal de editais públicos)"
S = requests.Session()
S.headers.update({"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9"})


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t).strip().lower()


RE_EAD_LINK = re.compile(r"\b(n?ead|cead|sead|dead|cread|cefor|uab|dted|sedis|sate|nitae|niead|ead\w*|campus virtual|educacao a distancia|educacao aberta)\b")
RE_EDITAIS = re.compile(r"(edita(l|is)|processos? seletivos?|selecao|selecoes|chamadas? publicas?|bolsistas?|trabalhe conosco|oportunidades)")
DOCENTE = {
    "orientador_tcc": r"orientador(a)?( de)? (tcc|trabalho de conclusao)|orientacao de tcc",
    "formador_regente": r"professor(a)?(es)? (formador|regente)|professores? formadores|professores? regentes",
    "conteudista": r"conteudista",
    "tutor_mediador": r"\btutor(a|es)?\b|mediador(a|es)? pedagogic",
    "outro": r"bolsistas? (uab|capes)|edital uab|selecao de bolsistas|equipe multidisciplinar|assistente pedagogic",
}
ESTUDANTE = {
    "especializacao": r"especializac|pos-graduacao lato|lato sensu|selecao de cursistas|cursistas",
    "graduacao": r"graduacao a distancia|graduacao ead|vestibular (ead|uab)|processo seletivo (ead|uab)|licenciatura.*(ead|distancia)",
    "mestrado": r"mestrado.*(distancia|ead)|(distancia|ead).*mestrado",
}
RE_ANO = re.compile(r"20(2[6-9])")


def get(url: str, timeout=20):
    try:
        r = S.get(url, timeout=timeout, allow_redirects=True)
    except requests.exceptions.SSLError:
        try:
            r = S.get(url, timeout=timeout, allow_redirects=True, verify=False)
        except Exception as e:  # noqa: BLE001
            return None, f"certificado/SSL: {type(e).__name__}"
    except Exception as e:  # noqa: BLE001
        return None, type(e).__name__
    if r.status_code >= 400:
        return None, f"HTTP {r.status_code}"
    ctype = r.headers.get("content-type", "")
    if "html" not in ctype and "xml" not in ctype:
        return None, f"não é HTML ({ctype.split(';')[0]})"
    r.encoding = r.apparent_encoding or r.encoding
    return r, None


def dominio_base(host: str) -> str:
    parts = host.lower().split(".")
    if parts[-1] == "br" and len(parts) >= 3:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def links(html: str, base: str):
    soup = BeautifulSoup(html, "html.parser")
    for a in soup.find_all("a", href=True):
        href = urljoin(base, a["href"].strip())
        if href.startswith(("mailto:", "javascript:", "tel:")):
            continue
        texto = " ".join(a.get_text(" ").split())
        if not texto:
            texto = a.get("title", "") or href.rsplit("/", 1)[-1]
        yield texto[:300], href.split("#")[0]


def classificar(texto: str, href: str):
    t = norm(texto + " " + href.replace("-", " ").replace("_", " "))
    for k, pat in DOCENTE.items():
        if re.search(pat, t):
            return "docente", k
    for k, pat in ESTUDANTE.items():
        if re.search(pat, t):
            return "estudante", k
    return None, None


def varrer_instituicao(inst: dict) -> dict:
    res = {"sigla": inst["sigla"], "uf": inst["uf"], "paginas_lidas": [], "paginas_ead": [],
           "erros": [], "candidatos": []}
    base_dom = dominio_base(urlparse(inst["url"]).hostname or "")
    fila = [(inst["url"], "inicial")]
    if inst.get("ead_url"):
        fila.insert(0, (inst["ead_url"], "ead"))
    vistos, ead_pages, edit_pages = set(), 0, 0
    while fila and len(res["paginas_lidas"]) < 14:
        url, tipo = fila.pop(0)
        if url in vistos:
            continue
        vistos.add(url)
        r, err = get(url)
        if err:
            res["erros"].append({"url": url, "erro": err})
            continue
        res["paginas_lidas"].append(url)
        if tipo in ("ead", "editais"):
            res["paginas_ead"].append(url)
        for texto, href in links(r.text, r.url):
            host = urlparse(href).hostname or ""
            mesmo = dominio_base(host) == base_dom
            nt = norm(texto + " " + urlparse(href).path)
            if mesmo and tipo == "inicial" and ead_pages < 6 and RE_EAD_LINK.search(nt):
                fila.append((href, "ead")); ead_pages += 1
            elif mesmo and tipo in ("ead", "inicial") and edit_pages < 6 and RE_EDITAIS.search(nt) and (tipo == "ead" or RE_EAD_LINK.search(nt)):
                fila.append((href, "editais")); edit_pages += 1
            publico, sub = classificar(texto, href)
            if not publico:
                continue
            contexto_ead = tipo in ("ead", "editais") or RE_EAD_LINK.search(nt)
            if not contexto_ead:
                continue
            if not (RE_ANO.search(texto) or RE_ANO.search(href) or tipo != "inicial"):
                continue
            res["candidatos"].append({"titulo": texto, "url": href, "pagina": r.url,
                                      "publico": publico, "categoria": sub})
    # remove duplicados
    uniq = {}
    for c in res["candidatos"]:
        uniq.setdefault(c["url"], c)
    res["candidatos"] = list(uniq.values())[:40]
    return res


def varrer_portal(p: dict) -> dict:
    r, err = get(p["url"])
    if err:
        return {"nome": p["nome"], "url": p["url"], "erro": err, "candidatos": []}
    cands = []
    for texto, href in links(r.text, r.url):
        if len(texto) < 25:
            continue
        nt = norm(texto)
        if not re.search(r"\b(ead|uab|a distancia|distancia)\b", nt):
            continue
        publico, sub = classificar(texto, href)
        if publico:
            cands.append({"titulo": texto, "url": href, "publico": publico, "categoria": sub})
    uniq = {c["url"]: c for c in cands}
    return {"nome": p["nome"], "url": p["url"], "erro": None, "candidatos": list(uniq.values())[:60]}


def lista_abruem(base_nomes: set[str]):
    r, err = get("https://abruem.org.br/afiliadas/")
    if err:
        return {"ok": False, "erro": err}
    soup = BeautifulSoup(r.text, "html.parser")
    nomes = set()
    for el in soup.find_all(["a", "h2", "h3", "h4", "strong", "li", "p"]):
        t = " ".join(el.get_text(" ").split())
        if 8 < len(t) < 140 and re.search(r"(universidade|faculdade|centro universitario|fundacao)", norm(t)):
            nomes.add(t)
    ausentes = sorted(n for n in nomes if not any(norm(b) in norm(n) or norm(n) in norm(b) for b in base_nomes))
    return {"ok": True, "total_lido": len(nomes), "ausentes_na_base": ausentes[:80]}


def lista_uab(base_siglas: set[str]):
    api = "https://dadosabertos.capes.gov.br/api/3/action/package_show?id=2023-a-2025-programa-universidade-aberta-do-brasil-uab"
    try:
        pkg = S.get(api, timeout=30).json()["result"]
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "erro": type(e).__name__}
    siglas, nomes, lidos = set(), {}, []
    for res in pkg.get("resources", []):
        url = res.get("url", "")
        if not url.lower().endswith(".csv"):
            continue
        try:
            raw = S.get(url, timeout=60).content
        except Exception:  # noqa: BLE001
            continue
        txt = raw.decode("latin-1", errors="ignore")
        dialect = ";" if txt[:2000].count(";") > txt[:2000].count(",") else ","
        rd = csv.DictReader(io.StringIO(txt), delimiter=dialect)
        for row in rd:
            sg = next((row[k] for k in row if k and k.upper() in ("SG_IES", "SIGLA_IES", "SG_ENTIDADE_ENSINO")), None)
            nm = next((row[k] for k in row if k and k.upper() in ("NM_IES", "NOME_IES", "NM_ENTIDADE_ENSINO")), None)
            if sg:
                siglas.add(sg.strip()); nomes[sg.strip()] = (nm or "").strip()
        lidos.append(res.get("name") or url)
        if len(lidos) >= 3:
            break
    base_n = {norm(s) for s in base_siglas}
    ausentes = sorted(s for s in siglas if norm(s) not in base_n)
    return {"ok": bool(siglas), "arquivos": lidos, "ies_na_lista": len(siglas),
            "ausentes_na_base": [{"sigla": s, "nome": nomes.get(s, "")} for s in ausentes][:120]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limite", type=int, default=0)
    a = ap.parse_args()
    fontes = json.loads((DATA / "fontes.json").read_text())
    insts = fontes["instituicoes"][: a.limite or None]

    resultados = []
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(varrer_instituicao, i): i for i in insts}
        for f in as_completed(futs):
            i = futs[f]
            try:
                resultados.append(f.result())
            except Exception as e:  # noqa: BLE001
                resultados.append({"sigla": i["sigla"], "uf": i["uf"], "paginas_lidas": [], "paginas_ead": [],
                                   "erros": [{"url": i["url"], "erro": type(e).__name__}], "candidatos": []})
            print(f"  {i['sigla']}: ok", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=6) as ex:
        portais = list(ex.map(varrer_portal, fontes["portais"]))

    abruem = lista_abruem({i["nome"] for i in fontes["instituicoes"]})
    uab = lista_uab({i["sigla"] for i in fontes["instituicoes"]})

    # histórico de candidatos: preserva a primeira data em que apareceu
    antigo = {}
    p = DATA / "radar.json"
    if p.exists():
        for c in json.loads(p.read_text()).get("candidatos", []):
            antigo[c["url"]] = c
    nomes = {i["sigla"]: i["nome"] for i in fontes["instituicoes"]}
    cands, novos = [], 0
    for r in resultados:
        for c in r["candidatos"]:
            prev = antigo.get(c["url"])
            if not prev:
                novos += 1
            cands.append({**c, "sigla": r["sigla"], "instituicao": nomes.get(r["sigla"]), "uf": r["uf"],
                          "origem": "instituicao", "primeira_vez": prev["primeira_vez"] if prev else HOJE, "ultima_vez": HOJE})
    for pr in portais:
        for c in pr["candidatos"]:
            prev = antigo.get(c["url"])
            if not prev:
                novos += 1
            cands.append({**c, "sigla": None, "instituicao": None, "uf": None, "origem": "portal:" + pr["nome"],
                          "primeira_vez": prev["primeira_vez"] if prev else HOJE, "ultima_vez": HOJE})
    cands.sort(key=lambda c: (c["primeira_vez"], c.get("sigla") or ""), reverse=True)

    (DATA / "radar.json").write_text(json.dumps({"gerado_em": HOJE, "candidatos": cands}, ensure_ascii=False, indent=1))

    inacess = [{"sigla": r["sigla"], "uf": r["uf"], "erros": r["erros"][:3]} for r in resultados if not r["paginas_lidas"]]
    sem_ead = [r["sigla"] for r in resultados if r["paginas_lidas"] and not r["paginas_ead"]]
    rodada = {
        "data": HOJE, "tipo": "automática",
        "instituicoes_na_base": len(fontes["instituicoes"]), "instituicoes_percorridas": len(resultados),
        "instituicoes_lidas": sum(1 for r in resultados if r["paginas_lidas"]),
        "com_pagina_ead_localizada": sum(1 for r in resultados if r["paginas_ead"]),
        "paginas_lidas": sum(len(r["paginas_lidas"]) for r in resultados),
        "inacessiveis": sorted(inacess, key=lambda x: x["sigla"]),
        "sem_pagina_ead_localizada": sorted(sem_ead),
        "portais": [{"nome": p["nome"], "erro": p["erro"], "achados": len(p["candidatos"])} for p in portais],
        "candidatos": len(cands), "candidatos_novos": novos,
        "listas_mestras": {"abruem": abruem, "capes_uab": uab,
                           "emec": {"ok": False, "erro": "sem interface de dados aberta estável; conferência manual"}},
        "paginas_por_instituicao": {r["sigla"]: r["paginas_ead"][:8] for r in resultados},
    }
    hist_p = DATA / "rodadas.json"
    hist = json.loads(hist_p.read_text()) if hist_p.exists() else []
    hist = [h for h in hist if not (h.get("data") == HOJE and h.get("tipo") == "automática")]
    resumo = {k: v for k, v in rodada.items() if k != "paginas_por_instituicao"}
    hist.insert(0, resumo)
    hist_p.write_text(json.dumps(hist[:60], ensure_ascii=False, indent=1))
    (DATA / "rodada_atual.json").write_text(json.dumps(rodada, ensure_ascii=False, indent=1))

    meta_p = DATA / "meta.json"
    meta = json.loads(meta_p.read_text()) if meta_p.exists() else {}
    meta["ultima_rodada_automatica"] = HOJE
    meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"{rodada['instituicoes_lidas']}/{len(resultados)} instituições lidas; {len(cands)} candidatos ({novos} novos)")


if __name__ == "__main__":
    main()
