"""Robô quinzenal do Orienta EAD (dias 1 e 15 de cada mês).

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
UA = "OrientaEAD-radar/1.0 (+https://pablojacinto.github.io/oportunidades-ead/; leitura quinzenal de editais públicos)"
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
    "outro": r"bolsistas? (uab|capes)|edital uab|equipe multidisciplinar|assistente pedagogic",
}
ESTUDANTE = {
    "especializacao": r"especializac|pos-graduacao lato|lato sensu|selecao de cursistas|cursistas",
    "graduacao": r"graduacao a distancia|graduacao ead|vestibular (ead|uab)|processo seletivo (ead|uab)|licenciatura.*(ead|distancia)",
    "mestrado": r"mestrado.*(distancia|ead)|(distancia|ead).*mestrado",
}
RE_ANO = re.compile(r"20(2[6-9])")
RE_ANO_ANTIGO = re.compile(r"\b20(1\d|2[0-5])\b")


def antigo_demais(texto: str, href: str) -> bool:
    """Descarta links que citam só anos anteriores a 2026."""
    t = texto + " " + href
    return bool(RE_ANO_ANTIGO.search(t)) and not RE_ANO.search(t)


RE_SELECAO = re.compile(r"(edita(l|is)|selecao|seletiv|inscric|chamada|abre |abertas?|cadastro de reserva|convoca|resultado|retifica|bolsistas?)")

# Termos extras editáveis em data/termos.json ampliam a busca sem mexer no código.
_tp = DATA / "termos.json"
if _tp.exists():
    _t = json.loads(_tp.read_text())
    for _grupo, _alvo in (("docente", DOCENTE), ("estudante", ESTUDANTE)):
        for _cat, _lista in (_t.get(_grupo) or {}).items():
            _extra = "|".join(re.escape(norm(x)) for x in _lista if x.strip())
            if _extra:
                _alvo[_cat] = f"{_alvo[_cat]}|{_extra}" if _alvo.get(_cat) else _extra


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
    if parts[-1] == "br" and len(parts) >= 3 and parts[-2] in ("edu", "gov", "org", "com", "net", "g12", "art", "jus", "leg", "mil"):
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
    if re.search(r"coordenador|coordenacao de (curso|polo)", t):
        return None, None
    for k, pat in ESTUDANTE.items():
        if re.search(pat, t):
            return "estudante", k
    return None, None


SONDA_HOSTS = ["ead", "nead", "sead", "cead", "dead", "cread", "uab", "ead2", "nte", "nutead", "cefor", "virtual",
               "cied", "ced", "diread", "dired", "ntead", "uaberta", "sedis", "aedi", "cipead", "setec", "editais", "documentos", "qselecao", "concursos", "seletivos", "selecoes.ead"]
SONDA_PATHS = ["/ead", "/ead/", "/nead", "/sead", "/cead", "/dead", "/uab", "/cread", "/diread", "/educacao-a-distancia",
               "/portal/ead", "/institucional/ead", "/editais-cead", "/ead-editais", "/iead", "/dted/editais", "/editais-de-concursos-e-processos-seletivos", "/selecoes"]
RE_PAG_EAD = re.compile(r"educacao (aberta e )?a distancia|\bead\b|\buab\b|universidade aberta|ensino a distancia")


def sondar_unidades(inst: dict) -> list[str]:
    """Testa endereços típicos de unidades de EaD (ead.dominio, dominio/ead etc.) e devolve os que respondem
    com página de EaD da própria instituição."""
    host = urlparse(inst["url"]).hostname or ""
    base = dominio_base(host)
    alvos = [f"https://{h}.{base}/" for h in SONDA_HOSTS] + [f"https://{host}{pth}" for pth in SONDA_PATHS]
    alvos += [f"https://www2.{base}/ead/"] if not host.startswith("www2.") else []
    home = inst["url"].rstrip("/")

    def teste(u):
        r, err = get(u, timeout=8)
        if err:
            return None
        final = r.url.rstrip("/")
        pf = urlparse(final)
        chave = lambda u: (urlparse(u).hostname or "").removeprefix("www.") + urlparse(u).path.rstrip("/")
        if dominio_base(pf.hostname or "") != base or chave(final) == chave(home) or not pf.path.strip("/") and (pf.hostname or "").removeprefix("www.") == host.removeprefix("www."):
            return None
        segs = [x for x in pf.path.split("/") if x]
        # descarta notícias, logins e páginas internas profundas que respondem no lugar de uma unidade
        if re.search(r"/(19|20)\d\d/|login|credentials|noticia|news", final, re.I) or len(segs) > 3 or any(len(x) > 40 for x in segs):
            return None
        soup = BeautifulSoup(r.text[:200000], "html.parser")
        cab = " ".join(x.get_text(" ") for x in soup.find_all(["title", "h1", "h2"])[:8])
        if RE_PAG_EAD.search(norm(cab)) or RE_PAG_EAD.search(norm(soup.get_text(" ")[:4000])):
            return r.url
        return None

    with ThreadPoolExecutor(max_workers=2) as ex:
        achados = [x for x in ex.map(teste, alvos) if x]
    uniq = []
    for u in achados:
        if u not in uniq:
            uniq.append(u)
    return uniq[:6]


def varrer_instituicao(inst: dict) -> dict:
    res = {"sigla": inst["sigla"], "uf": inst["uf"], "paginas_lidas": [], "paginas_ead": [],
           "erros": [], "candidatos": []}
    base_dom = dominio_base(urlparse(inst["url"]).hostname or "")
    fila = [(inst["url"], "inicial")]
    for u in reversed(inst.get("_conhecidas", [])[:8]):
        fila.insert(0, (u, "ead"))
    unidades = inst.get("unidades_ead") or ([inst["ead_url"]] if inst.get("ead_url") else [])
    for u in reversed(unidades):
        fila.insert(0, (u, "ead"))
    limite = 18 + 4 * len(unidades)
    vistos, ead_pages, edit_pages = set(), 0, 0
    while fila and len(res["paginas_lidas"]) < min(limite, 45):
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
            if mesmo and tipo in ("inicial", "ead") and ead_pages < 6 + 2 * len(unidades) and RE_EAD_LINK.search(nt) and url not in unidades[1:]:
                fila.append((href, "ead")); ead_pages += 1
            elif mesmo and tipo in ("ead", "inicial") and edit_pages < 6 + 2 * len(unidades) and RE_EDITAIS.search(nt) and (tipo == "ead" or RE_EAD_LINK.search(nt)):
                fila.append((href, "editais")); edit_pages += 1
            publico, sub = classificar(texto, href)
            if not publico or len(texto) < 18:
                continue
            if not RE_SELECAO.search(norm(texto)) or antigo_demais(texto, href):
                continue
            contexto_ead = tipo in ("ead", "editais") or RE_EAD_LINK.search(nt)
            if not contexto_ead:
                continue
            if not (RE_ANO.search(texto) or RE_ANO.search(href) or tipo != "inicial"):
                continue
            res["candidatos"].append({"titulo": texto, "url": href, "pagina": r.url,
                                      "publico": publico, "categoria": sub})
    # sondagem de endereços típicos (no fim, com poucas conexões simultâneas)
    if inst.get("_sondar") and res["paginas_lidas"]:
        res["sondadas"] = sondar_unidades(inst)
        for u in res["sondadas"][:4]:
            if u in vistos:
                continue
            vistos.add(u)
            r, err = get(u)
            if err:
                continue
            res["paginas_lidas"].append(u); res["paginas_ead"].append(u)
            for texto, href in links(r.text, r.url):
                publico, sub = classificar(texto, href)
                if publico and len(texto) >= 18 and RE_SELECAO.search(norm(texto)) and not antigo_demais(texto, href):
                    res["candidatos"].append({"titulo": texto, "url": href, "pagina": r.url, "publico": publico, "categoria": sub})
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
    pares = links(r.text, r.url)
    if "<item" in r.text[:5000] or "<rss" in r.text[:500]:
        # feed RSS (ex.: Blogger): título e link de cada item
        itens = re.findall(r"<item>.*?<title>(.*?)</title>.*?<link>(.*?)</link>", r.text, re.S)
        pares = [(re.sub(r"<!\[CDATA\[|\]\]>", "", t).strip(), u.strip()) for t, u in itens]
    for texto, href in pares:
        if len(texto) < 25:
            continue
        nt = norm(texto)
        if not re.search(r"\b(ead|uab|a distancia|distancia)\b", nt):
            continue
        publico, sub = classificar(texto, href)
        if publico and RE_SELECAO.search(nt) and not antigo_demais(texto, href):
            cands.append({"titulo": texto, "url": href, "publico": publico, "categoria": sub})
    uniq = {c["url"]: c for c in cands}
    return {"nome": p["nome"], "url": p["url"], "erro": None, "candidatos": list(uniq.values())[:60]}


def lista_abruem(base_nomes: set[str]):
    r, err = get("https://abruem.org.br/afiliadas/")
    if err:
        return {"ok": False, "erro": err}
    soup = BeautifulSoup(r.text, "html.parser")
    nomes, sites = set(), {}
    for el in soup.find_all(["a", "h2", "h3", "h4", "strong", "li", "p"]):
        t = " ".join(el.get_text(" ").split())
        if 8 < len(t) < 140 and re.match(r"(universidade|faculdade|centro universitario|fundacao universidade)", norm(t)):
            nomes.add(t)
            a = el if el.name == "a" else el.find("a", href=True)
            if a and a.get("href", "").startswith("http") and "abruem" not in a["href"]:
                sites[t] = a["href"]
    ausentes = sorted(n for n in nomes if not any(norm(b) in norm(n) or norm(n) in norm(b) for b in base_nomes))
    return {"ok": True, "total_lido": len(nomes), "ausentes_na_base": ausentes[:80],
            "_sites": {n: sites.get(n) for n in ausentes}}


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
        cols = [c for c in (rd.fieldnames or []) if c]
        up = {c: norm(c).upper() for c in cols}
        c_sg = next((c for c in cols if ("SG" in up[c] or "SIGLA" in up[c]) and ("IES" in up[c] or "INSTITUI" in up[c] or "ENTIDADE" in up[c])), None)
        c_nm = next((c for c in cols if ("NM" in up[c] or "NOME" in up[c]) and ("IES" in up[c] or "INSTITUI" in up[c] or "ENTIDADE" in up[c])), None)
        colunas_vistas = cols[:40]
        for row in rd:
            sg = row.get(c_sg) if c_sg else None
            nm = row.get(c_nm) if c_nm else None
            if sg:
                siglas.add(sg.strip()); nomes[sg.strip()] = (nm or "").strip()
        lidos.append(res.get("name") or url)
        if len(lidos) >= 3:
            break
    comp = lambda x: re.sub(r"[^a-z0-9]", "", norm(x))
    base_n = {comp(s) for s in base_siglas}
    ausentes = sorted(s for s in siglas if comp(s) not in base_n)
    return {"ok": bool(siglas), "arquivos": lidos, "ies_na_lista": len(siglas), "colunas": locals().get("colunas_vistas", []),
            "ausentes_na_base": [{"sigla": s, "nome": nomes.get(s, "")} for s in ausentes][:120]}


def inferir_site(sigla: str, nome: str):
    """Tenta achar o site de uma IES que só aparece por sigla (dados CAPES/UAB)."""
    s = re.sub(r"[^a-z0-9-]", "", norm(sigla).replace(" ", ""))
    if not s:
        return None
    palavras = [w for w in norm(nome).split() if len(w) > 4][:4]
    for u in (f"https://www.{s}.edu.br/", f"https://{s}.edu.br/", f"https://www.{s}.br/", f"https://portal.{s}.edu.br/"):
        r, err = get(u, timeout=12)
        if err:
            continue
        t = norm(BeautifulSoup(r.text[:60000], "html.parser").title.get_text() if "<title" in r.text[:60000].lower() else "")
        if s in t or any(w in t for w in palavras):
            return r.url
    return None


DOM_IGNORAR = ("gov.br/pt-br", "www.gov.br/mec", "facebook", "instagram", "youtube", "whatsapp", "twitter", "linkedin", "google")


def dominios_oficiais_em(url: str, bases_conhecidas: set[str]):
    """Abre uma matéria de portal e devolve links oficiais (.edu.br/.br de IES) que apontam para domínios fora da base."""
    r, err = get(url, timeout=15)
    if err:
        return None, []
    oficial, novos = None, []
    for texto, href in links(r.text, r.url):
        host = (urlparse(href).hostname or "").lower()
        if not host or any(x in href for x in DOM_IGNORAR):
            continue
        if not (host.endswith(".edu.br") or re.search(r"\.(u[a-z]+|if[a-z]+|cefet[a-z-]*)\.br$", host)):
            continue
        if oficial is None and re.search(r"(edital|\.pdf|selec|processo|inscri)", norm(texto + " " + href)):
            oficial = href
        b = dominio_base(host)
        if b not in bases_conhecidas:
            novos.append((b, href))
    return oficial, novos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limite", type=int, default=0)
    a = ap.parse_args()
    fontes = json.loads((DATA / "fontes.json").read_text())
    desc_p = DATA / "fontes_descobertas.json"
    descobertas = json.loads(desc_p.read_text()) if desc_p.exists() else []
    pag_p = DATA / "paginas_conhecidas.json"
    conhecidas = json.loads(pag_p.read_text()) if pag_p.exists() else {}

    todas = fontes["instituicoes"] + [d for d in descobertas if d.get("url")]
    bases = {dominio_base(urlparse(i["url"]).hostname or "") for i in todas}
    nomes_base = {i["nome"] for i in todas}
    siglas_base = {i["sigla"] for i in todas} | {a for i in todas for a in i.get("aliases", [])}
    novas_inst = []

    def registrar(sigla, nome, url, origem, uf=""):
        if not url:
            # sem site localizado: fica registrada como lacuna até alguém informar o endereço
            if not any(norm(d["nome"]) == norm(nome) for d in descobertas) and sigla not in siglas_base:
                d = {"sigla": sigla, "nome": nome, "categoria": "Descoberta pelo robô", "uf": uf, "url": None,
                     "ead_url": None, "origem": origem + "; site ainda não localizado", "descoberta_em": HOJE}
                descobertas.append(d); novas_inst.append(d); siglas_base.add(sigla)
            return
        b = dominio_base(urlparse(url).hostname or "")
        if b in bases or sigla in siglas_base:
            return
        bases.add(b); siglas_base.add(sigla)
        d = {"sigla": sigla, "nome": nome, "categoria": "Descoberta pelo robô", "uf": uf,
             "url": f"https://{urlparse(url).hostname}/", "ead_url": None, "origem": origem, "descoberta_em": HOJE}
        descobertas.append(d); novas_inst.append(d)

    # 1. listas-mestras: o que estiver nelas e faltar na base entra para a varredura
    abruem = lista_abruem(nomes_base)
    for nome, site in (abruem.pop("_sites", None) or {}).items():
        sig = "".join(w[0] for w in nome.split() if w[:1].isupper())[:10] or nome[:10]
        registrar(sig, nome, site or inferir_site(sig, nome), "lista ABRUEM")
    uab = lista_uab(siglas_base)
    tentativas = 0
    for x in uab.get("ausentes_na_base", []):
        if tentativas >= 40:
            break
        tentativas += 1
        registrar(x["sigla"], x["nome"] or x["sigla"], inferir_site(x["sigla"], x["nome"]), "dados abertos CAPES/UAB (site inferido)")

    # 2. portais de descoberta; matérias novas são abertas para achar o link oficial e domínios novos
    antigo = {}
    p = DATA / "radar.json"
    if p.exists():
        for c in json.loads(p.read_text()).get("candidatos", []):
            antigo[c["url"]] = c
    with ThreadPoolExecutor(max_workers=6) as ex:
        portais = list(ex.map(varrer_portal, [p for p in fontes["portais"] if "instagram.com" not in p["url"]]))
    abrir = [c for pr in portais for c in pr["candidatos"] if c["url"] not in antigo][:50]
    with ThreadPoolExecutor(max_workers=8) as ex:
        achados = list(ex.map(lambda c: dominios_oficiais_em(c["url"], set(bases)), abrir))
    for c, (oficial, novos) in zip(abrir, achados):
        if oficial:
            c["link_oficial"] = oficial
        for b, href in novos[:2]:
            registrar(b.split(".")[0].upper(), b, href, "link oficial citado em portal de divulgação")
    for c in (x for pr in portais for x in pr["candidatos"] if x["url"] in antigo):
        if antigo[c["url"]].get("link_oficial"):
            c["link_oficial"] = antigo[c["url"]]["link_oficial"]

    # 3. varredura instituição por instituição (base + descobertas), começando pelas páginas já aprendidas
    insts = (fontes["instituicoes"] + [d for d in descobertas if d.get("url")])[: a.limite or None]
    for i in insts:
        reg_i = conhecidas.get(i["sigla"], {})
        i["_conhecidas"] = [u for u in reg_i.get("paginas", [])]
        ult = reg_i.get("sondado_em")
        i["_sondar"] = not ult or (dt.date.fromisoformat(HOJE) - dt.date.fromisoformat(ult)).days >= 30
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

    # 4. aprende páginas: guarda as de EaD/editais localizadas; descarta as que falham 3 rodadas seguidas
    paginas_novas = 0
    for r in resultados:
        reg = conhecidas.setdefault(r["sigla"], {"paginas": [], "falhas": {}})
        falhou = {e["url"] for e in r["erros"]}
        if "sondadas" in r:
            reg["sondado_em"] = HOJE
            reg["unidades_sondadas"] = r["sondadas"]
        for u in r["paginas_ead"]:
            if u not in reg["paginas"]:
                reg["paginas"].append(u); paginas_novas += 1
            reg["falhas"].pop(u, None)
        for u in list(reg["paginas"]):
            if u in falhou:
                reg["falhas"][u] = reg["falhas"].get(u, 0) + 1
                if reg["falhas"][u] >= 3:
                    reg["paginas"].remove(u); reg["falhas"].pop(u)
        reg["paginas"] = reg["paginas"][:20]
    pag_p.write_text(json.dumps(conhecidas, ensure_ascii=False, indent=1))
    desc_p.write_text(json.dumps(descobertas, ensure_ascii=False, indent=1))

    nomes = {i["sigla"]: i["nome"] for i in insts}
    cands, novos = [], 0
    for r in resultados:
        for c in r["candidatos"]:
            prev = antigo.get(c["url"])
            novos += 0 if prev else 1
            cands.append({**c, "sigla": r["sigla"], "instituicao": nomes.get(r["sigla"]), "uf": r["uf"],
                          "origem": "instituicao", "primeira_vez": prev["primeira_vez"] if prev else HOJE, "ultima_vez": HOJE})
    for pr in portais:
        for c in pr["candidatos"]:
            prev = antigo.get(c["url"])
            novos += 0 if prev else 1
            cands.append({**c, "sigla": None, "instituicao": None, "uf": None, "origem": "portal:" + pr["nome"],
                          "primeira_vez": prev["primeira_vez"] if prev else HOJE, "ultima_vez": HOJE})
    cands.sort(key=lambda c: (c["primeira_vez"], c.get("sigla") or ""), reverse=True)
    (DATA / "radar.json").write_text(json.dumps({"gerado_em": HOJE, "candidatos": cands}, ensure_ascii=False, indent=1))

    inacess = [{"sigla": r["sigla"], "uf": r["uf"], "erros": r["erros"][:3]} for r in resultados if not r["paginas_lidas"]]
    sem_ead = [r["sigla"] for r in resultados if r["paginas_lidas"] and not r["paginas_ead"]]
    rodada = {
        "data": HOJE, "tipo": "automática",
        "instituicoes_na_base": len(insts), "instituicoes_percorridas": len(resultados),
        "instituicoes_lidas": sum(1 for r in resultados if r["paginas_lidas"]),
        "com_pagina_ead_localizada": sum(1 for r in resultados if r["paginas_ead"]),
        "paginas_lidas": sum(len(r["paginas_lidas"]) for r in resultados),
        "inacessiveis": sorted(inacess, key=lambda x: x["sigla"]),
        "sem_pagina_ead_localizada": sorted(sem_ead),
        "portais": [{"nome": p["nome"], "erro": p["erro"], "achados": len(p["candidatos"])} for p in portais],
        "candidatos": len(cands), "candidatos_novos": novos,
        "ampliacao": {"instituicoes_novas": [{"sigla": d["sigla"], "nome": d["nome"], "url": d["url"], "origem": d["origem"]} for d in novas_inst],
                  "sem_site_localizado": [d["nome"] for d in descobertas if not d.get("url")],
                      "instituicoes_descobertas_total": len(descobertas),
                      "paginas_novas_aprendidas": paginas_novas,
                      "paginas_conhecidas_total": sum(len(v["paginas"]) for v in conhecidas.values())},
        "listas_mestras": {"abruem": abruem, "capes_uab": uab,
                           "emec": {"ok": False, "erro": "sem interface de dados aberta estável; conferência manual"}},
        "paginas_por_instituicao": {k: v["paginas"][:8] for k, v in conhecidas.items()},
    }
    hist_p = DATA / "rodadas.json"
    hist = json.loads(hist_p.read_text()) if hist_p.exists() else []
    hist = [h for h in hist if not (h.get("data") == HOJE and h.get("tipo") == "automática")]
    hist.insert(0, {k: v for k, v in rodada.items() if k != "paginas_por_instituicao"})
    hist_p.write_text(json.dumps(hist[:60], ensure_ascii=False, indent=1))
    (DATA / "rodada_atual.json").write_text(json.dumps(rodada, ensure_ascii=False, indent=1))

    meta_p = DATA / "meta.json"
    meta = json.loads(meta_p.read_text()) if meta_p.exists() else {}
    meta["ultima_rodada_automatica"] = HOJE
    meta["ultima_atualizacao"] = dt.datetime.now(TZ).strftime("%Y-%m-%dT%H:%M")
    meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"{rodada['instituicoes_lidas']}/{len(resultados)} instituições lidas; {len(cands)} candidatos ({novos} novos); "
          f"{len(novas_inst)} IES novas; {paginas_novas} páginas novas")


if __name__ == "__main__":
    main()
