"""Lista inicial de fontes. O robô quinzenal (scripts/radar.py) cruza esta lista
com as listas-mestras (ABRUEM e CAPES/UAB) e registra o que faltar.
Formato de cada linha: sigla | nome | UF | domínio | página EaD conhecida (opcional)
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

FEDERAIS = """
UFAC|Universidade Federal do Acre|AC|www.ufac.br|https://ead.ufac.br/
UNIFAP|Universidade Federal do Amapá|AP|www.unifap.br|
UFAM|Universidade Federal do Amazonas|AM|www.ufam.edu.br|
UFPA|Universidade Federal do Pará|PA|www.ufpa.br|
UFOPA|Universidade Federal do Oeste do Pará|PA|www.ufopa.edu.br|
UNIFESSPA|Universidade Federal do Sul e Sudeste do Pará|PA|www.unifesspa.edu.br|
UFRA|Universidade Federal Rural da Amazônia|PA|novo.ufra.edu.br|
UNIR|Universidade Federal de Rondônia|RO|www.unir.br|
UFRR|Universidade Federal de Roraima|RR|ufrr.br|
UFT|Universidade Federal do Tocantins|TO|www.uft.edu.br|
UFNT|Universidade Federal do Norte do Tocantins|TO|www.ufnt.edu.br|
UFAL|Universidade Federal de Alagoas|AL|ufal.br|
UFBA|Universidade Federal da Bahia|BA|www.ufba.br|
UFRB|Universidade Federal do Recôncavo da Bahia|BA|www.ufrb.edu.br|https://www2.ufrb.edu.br/ead/
UFSB|Universidade Federal do Sul da Bahia|BA|ufsb.edu.br|
UFOB|Universidade Federal do Oeste da Bahia|BA|ufob.edu.br|
UNILAB|Universidade da Integração Internacional da Lusofonia Afro-Brasileira|CE|unilab.edu.br|
UFC|Universidade Federal do Ceará|CE|www.ufc.br|
UFCA|Universidade Federal do Cariri|CE|www.ufca.edu.br|
UFMA|Universidade Federal do Maranhão|MA|portalpadrao.ufma.br|https://portalpadrao.ufma.br/dted
UFPB|Universidade Federal da Paraíba|PB|www.ufpb.br|https://www.sead.ufpb.br/
UFCG|Universidade Federal de Campina Grande|PB|portal.ufcg.edu.br|
UFPE|Universidade Federal de Pernambuco|PE|www.ufpe.br|
UFRPE|Universidade Federal Rural de Pernambuco|PE|www.ufrpe.br|https://www.ead.ufrpe.br/
UFAPE|Universidade Federal do Agreste de Pernambuco|PE|ufape.edu.br|
UNIVASF|Universidade Federal do Vale do São Francisco|PE|portais.univasf.edu.br|
UFPI|Universidade Federal do Piauí|PI|ufpi.br|https://ufpi.br/cead
UFDPar|Universidade Federal do Delta do Parnaíba|PI|ufdpar.edu.br|
UFRN|Universidade Federal do Rio Grande do Norte|RN|www.ufrn.br|https://sedis.ufrn.br/
UFERSA|Universidade Federal Rural do Semi-Árido|RN|ufersa.edu.br|
UFS|Universidade Federal de Sergipe|SE|www.ufs.br|
UFG|Universidade Federal de Goiás|GO|ufg.br|
UFJ|Universidade Federal de Jataí|GO|portalufj.jatai.ufg.br|
UFCAT|Universidade Federal de Catalão|GO|ufcat.edu.br|
UFMT|Universidade Federal de Mato Grosso|MT|www.ufmt.br|
UFR|Universidade Federal de Rondonópolis|MT|ufr.edu.br|
UFMS|Universidade Federal de Mato Grosso do Sul|MS|www.ufms.br|
UFGD|Universidade Federal da Grande Dourados|MS|portal.ufgd.edu.br|
UnB|Universidade de Brasília|DF|www.unb.br|https://cead.unb.br/
UFES|Universidade Federal do Espírito Santo|ES|www.ufes.br|https://sead.ufes.br/
UFMG|Universidade Federal de Minas Gerais|MG|ufmg.br|https://www.ufmg.br/dedd/
UFOP|Universidade Federal de Ouro Preto|MG|ufop.br|
UFJF|Universidade Federal de Juiz de Fora|MG|www2.ufjf.br|
UFLA|Universidade Federal de Lavras|MG|ufla.br|
UFV|Universidade Federal de Viçosa|MG|www.ufv.br|https://www.cead.ufv.br/site/
UFU|Universidade Federal de Uberlândia|MG|ufu.br|
UFTM|Universidade Federal do Triângulo Mineiro|MG|www.uftm.edu.br|
UFSJ|Universidade Federal de São João del-Rei|MG|ufsj.edu.br|
UNIFAL-MG|Universidade Federal de Alfenas|MG|www.unifal-mg.edu.br|
UNIFEI|Universidade Federal de Itajubá|MG|unifei.edu.br|
UFVJM|Universidade Federal dos Vales do Jequitinhonha e Mucuri|MG|portal.ufvjm.edu.br|https://www.ead.ufvjm.edu.br/
UFRJ|Universidade Federal do Rio de Janeiro|RJ|ufrj.br|
UFF|Universidade Federal Fluminense|RJ|www.uff.br|
UFRRJ|Universidade Federal Rural do Rio de Janeiro|RJ|portal.ufrrj.br|
UNIRIO|Universidade Federal do Estado do Rio de Janeiro|RJ|www.unirio.br|
UNIFESP|Universidade Federal de São Paulo|SP|www.unifesp.br|https://site.unifesp.br/uab/
UFSCar|Universidade Federal de São Carlos|SP|www.ufscar.br|https://www.sead.ufscar.br/
UFABC|Universidade Federal do ABC|SP|www.ufabc.edu.br|
UFPR|Universidade Federal do Paraná|PR|ufpr.br|
UTFPR|Universidade Tecnológica Federal do Paraná|PR|www.utfpr.edu.br|
UNILA|Universidade Federal da Integração Latino-Americana|PR|portal.unila.edu.br|
UFSC|Universidade Federal de Santa Catarina|SC|ufsc.br|https://uab.ufsc.br/
UFFS|Universidade Federal da Fronteira Sul|SC|www.uffs.edu.br|
UFRGS|Universidade Federal do Rio Grande do Sul|RS|www.ufrgs.br|https://www.ufrgs.br/sead/
UFSM|Universidade Federal de Santa Maria|RS|www.ufsm.br|
UFPel|Universidade Federal de Pelotas|RS|portal.ufpel.edu.br|https://wp.ufpel.edu.br/cpted/
FURG|Universidade Federal do Rio Grande|RS|www.furg.br|https://sead.furg.br/editais
UNIPAMPA|Universidade Federal do Pampa|RS|unipampa.edu.br|
UFCSPA|Universidade Federal de Ciências da Saúde de Porto Alegre|RS|ufcspa.edu.br|
"""

IFS = """
IFAC|Instituto Federal do Acre|AC|www.ifac.edu.br|
IFAL|Instituto Federal de Alagoas|AL|www2.ifal.edu.br|
IFAP|Instituto Federal do Amapá|AP|portal.ifap.edu.br|
IFAM|Instituto Federal do Amazonas|AM|www2.ifam.edu.br|
IFBA|Instituto Federal da Bahia|BA|portal.ifba.edu.br|
IF Baiano|Instituto Federal Baiano|BA|ifbaiano.edu.br|
IFCE|Instituto Federal do Ceará|CE|ifce.edu.br|https://portal.ifce.edu.br/institucional/ead/processos-seletivos/
IFB|Instituto Federal de Brasília|DF|www.ifb.edu.br|
IFES|Instituto Federal do Espírito Santo|ES|www.ifes.edu.br|
IFG|Instituto Federal de Goiás|GO|www.ifg.edu.br|https://www.ifg.edu.br/concursos/selecao-de-bolsistas-ead
IF Goiano|Instituto Federal Goiano|GO|www.ifgoiano.edu.br|
IFMA|Instituto Federal do Maranhão|MA|portal.ifma.edu.br|
IFMG|Instituto Federal de Minas Gerais|MG|www.ifmg.edu.br|https://plone.ifmg.edu.br/portal/educacao-a-distancia
IFNMG|Instituto Federal do Norte de Minas Gerais|MG|www.ifnmg.edu.br|
IFSULDEMINAS|Instituto Federal do Sul de Minas Gerais|MG|portal.ifsuldeminas.edu.br|
IF Sudeste MG|Instituto Federal do Sudeste de Minas Gerais|MG|www.ifsudestemg.edu.br|
IFTM|Instituto Federal do Triângulo Mineiro|MG|iftm.edu.br|
IFMT|Instituto Federal de Mato Grosso|MT|ifmt.edu.br|
IFMS|Instituto Federal de Mato Grosso do Sul|MS|www.ifms.edu.br|
IFPA|Instituto Federal do Pará|PA|ifpa.edu.br|
IFPB|Instituto Federal da Paraíba|PB|www.ifpb.edu.br|
IFPE|Instituto Federal de Pernambuco|PE|www.ifpe.edu.br|
IFSertãoPE|Instituto Federal do Sertão Pernambucano|PE|ifsertaope.edu.br|https://ifsertaope.edu.br/ead/editais/
IFPI|Instituto Federal do Piauí|PI|www.ifpi.edu.br|
IFPR|Instituto Federal do Paraná|PR|ifpr.edu.br|
IFRJ|Instituto Federal do Rio de Janeiro|RJ|portal.ifrj.edu.br|
IFF|Instituto Federal Fluminense|RJ|portal1.iff.edu.br|
IFRN|Instituto Federal do Rio Grande do Norte|RN|portal.ifrn.edu.br|
IFRS|Instituto Federal do Rio Grande do Sul|RS|ifrs.edu.br|
IFFar|Instituto Federal Farroupilha|RS|www.iffarroupilha.edu.br|
IFSul|Instituto Federal Sul-rio-grandense|RS|www.ifsul.edu.br|
IFRO|Instituto Federal de Rondônia|RO|portal.ifro.edu.br|
IFRR|Instituto Federal de Roraima|RR|www.ifrr.edu.br|https://sgc.ifrr.edu.br/
IFSC|Instituto Federal de Santa Catarina|SC|www.ifsc.edu.br|https://www.ifsc.edu.br/editais-ead
IFC|Instituto Federal Catarinense|SC|ifc.edu.br|https://editais.ifc.edu.br/
IFSP|Instituto Federal de São Paulo|SP|www.ifsp.edu.br|https://concursopublico.ifsp.edu.br/
IFS|Instituto Federal de Sergipe|SE|www.ifs.edu.br|
IFTO|Instituto Federal do Tocantins|TO|portal.ifto.edu.br|
CEFET-MG|Centro Federal de Educação Tecnológica de Minas Gerais|MG|www.cefetmg.br|
CEFET/RJ|Centro Federal de Educação Tecnológica Celso Suckow da Fonseca|RJ|www.cefet-rj.br|https://processoseletivo.cefet-rj.br/
CPII|Colégio Pedro II|RJ|www.cp2.g12.br|
"""

ESTADUAIS = """
UEA|Universidade do Estado do Amazonas|AM|www1.uea.edu.br|https://selecao1.uea.edu.br/?area=10&dest=lista
UERR|Universidade Estadual de Roraima|RR|www.uerr.edu.br|
UEAP|Universidade do Estado do Amapá|AP|www.ueap.edu.br|
UEPA|Universidade do Estado do Pará|PA|www.uepa.br|
UNITINS|Universidade Estadual do Tocantins|TO|www.unitins.br|
UNIRG|Universidade de Gurupi (municipal)|TO|www.unirg.edu.br|
UNEMAT|Universidade do Estado de Mato Grosso|MT|unemat.br|https://dead.unemat.br/portal/
UEMS|Universidade Estadual de Mato Grosso do Sul|MS|www.uems.br|https://ead4.uems.br/
UEG|Universidade Estadual de Goiás|GO|www.ueg.br|
UEMA|Universidade Estadual do Maranhão|MA|www.uema.br|
UEMASUL|Universidade Estadual da Região Tocantina do Maranhão|MA|www.uemasul.edu.br|
UESPI|Universidade Estadual do Piauí|PI|www.uespi.br|
UECE|Universidade Estadual do Ceará|CE|www.uece.br|
UVA|Universidade Estadual Vale do Acaraú|CE|www.uvanet.br|
URCA|Universidade Regional do Cariri|CE|www.urca.br|
UERN|Universidade do Estado do Rio Grande do Norte|RN|portal.uern.br|
UEPB|Universidade Estadual da Paraíba|PB|uepb.edu.br|
UPE|Universidade de Pernambuco|PE|www.upe.br|
UNCISAL|Universidade Estadual de Ciências da Saúde de Alagoas|AL|www.uncisal.edu.br|
UNEAL|Universidade Estadual de Alagoas|AL|www.uneal.edu.br|
UNEB|Universidade do Estado da Bahia|BA|portal.uneb.br|https://unead.uneb.br/
UEFS|Universidade Estadual de Feira de Santana|BA|www.uefs.br|
UESB|Universidade Estadual do Sudoeste da Bahia|BA|www.uesb.br|
UESC|Universidade Estadual de Santa Cruz|BA|www.uesc.br|
UEMG|Universidade do Estado de Minas Gerais|MG|www.uemg.br|https://www.uemg.br/publicacoes
UNIMONTES|Universidade Estadual de Montes Claros|MG|unimontes.br|
UERJ|Universidade do Estado do Rio de Janeiro|RJ|www.uerj.br|
UENF|Universidade Estadual do Norte Fluminense Darcy Ribeiro|RJ|uenf.br|
CECIERJ|Fundação CECIERJ / Consórcio CEDERJ|RJ|www.cecierj.edu.br|https://cecierj.edu.br/consorcio-cederj/trabalhe-conosco/tutoria/
USP|Universidade de São Paulo|SP|www5.usp.br|
UNESP|Universidade Estadual Paulista|SP|www.unesp.br|https://processoseletivo.ead.unesp.br/
UNICAMP|Universidade Estadual de Campinas|SP|unicamp.br|
UNIVESP|Universidade Virtual do Estado de São Paulo|SP|univesp.br|
FAMERP|Faculdade de Medicina de São José do Rio Preto|SP|www.famerp.br|
FAMEMA|Faculdade de Medicina de Marília|SP|www.famema.br|
USCS|Universidade Municipal de São Caetano do Sul|SP|www.uscs.edu.br|
UNITAU|Universidade de Taubaté (municipal)|SP|unitau.br|
UEL|Universidade Estadual de Londrina|PR|portal.uel.br|https://sites.uel.br/nead/editais/
UEM|Universidade Estadual de Maringá|PR|www.uem.br|https://www.nead.uem.br/
UEPG|Universidade Estadual de Ponta Grossa|PR|www.uepg.br|
UNICENTRO|Universidade Estadual do Centro-Oeste|PR|www3.unicentro.br|https://ead.unicentro.br/editais/
UNIOESTE|Universidade Estadual do Oeste do Paraná|PR|www.unioeste.br|
UENP|Universidade Estadual do Norte do Paraná|PR|uenp.edu.br|
UNESPAR|Universidade Estadual do Paraná|PR|unespar.edu.br|
UDESC|Universidade do Estado de Santa Catarina|SC|www.udesc.br|https://www.udesc.br/cead
FURB|Universidade Regional de Blumenau (municipal)|SC|www.furb.br|
UERGS|Universidade Estadual do Rio Grande do Sul|RS|www.uergs.edu.br|
UnDF|Universidade do Distrito Federal Professor Jorge Amaury Maia Nunes|DF|www.undf.edu.br|
UniRV|Universidade de Rio Verde (municipal)|GO|www.unirv.edu.br|
UNIFIMES|Centro Universitário de Mineiros (municipal)|GO|www.unifimes.edu.br|
UNICERRADO|Centro Universitário de Goiatuba (municipal)|GO|www.unicerrado.edu.br|
UNIFAI|Centro Universitário de Adamantina (municipal)|SP|www.unifai.edu.br|
Uni-FACEF|Centro Universitário Municipal de Franca|SP|www.unifacef.com.br|
UNIFAE|Centro Universitário das Faculdades Associadas de Ensino (municipal)|SP|www.fae.br|
"""

OUTRAS_UAB = """
IBC|Instituto Benjamin Constant|RJ|www.gov.br/ibc|
INES|Instituto Nacional de Educação de Surdos|RJ|www.gov.br/ines|
FIOCRUZ|Fundação Oswaldo Cruz|RJ|portal.fiocruz.br|
"""

# Outros órgãos públicos que selecionam docentes/tutores ou oferecem cursos gratuitos a distância
OUTROS_ORGAOS = """
ENAP|Escola Nacional de Administração Pública|DF|www.enap.gov.br|
FUNDAJ|Fundação Joaquim Nabuco|PE|www.gov.br/fundaj/pt-br|
UNA-SUS|Universidade Aberta do SUS|DF|www.unasus.gov.br|
UnAC-ES|Universidade Aberta Capixaba (SECTI-ES)|ES|secti.es.gov.br|
ESP-CE|Escola de Saúde Pública do Ceará|CE|www.esp.ce.gov.br|
ESP-MG|Escola de Saúde Pública de Minas Gerais|MG|www.esp.mg.gov.br|
FIOCRUZ-CV|Campus Virtual Fiocruz|RJ|campusvirtual.fiocruz.br|
"""

# Unidades de EaD conhecidas por instituição (núcleos, centros, secretarias, superintendências, diretorias,
# portais de seleção e faculdades/campi que publicam editais de EaD). Endereços confirmados em editais
# publicados; o robô lê todas e descarta, depois de 3 falhas seguidas, as que deixarem de responder.
UNIDADES = {
    "CECIERJ": ["https://extensao.cecierj.edu.br/trabalhe-conosco/", "https://www.cecierj.edu.br/consorcio-cederj/trabalhe-conosco/diretoria-de-material-didatico/"],
    "UNIFAP": ["https://www2.unifap.br/ead/"],
    "UFAM": ["https://ced.ufam.edu.br/", "https://www.fic.ufam.edu.br/"],
    "UFPA": ["https://aedi.ufpa.br/", "https://nitae.ufpa.br/"],
    "UFOPA": ["https://oriximina.ufopa.edu.br/"],
    "UNIFESSPA": ["https://editais.unifesspa.edu.br/"],
    "UNIR": ["https://processoseletivo.unir.br/", "https://dired.unir.br/"],
    "UFRR": ["https://editais.ufrr.br/", "https://www.nead.ufrr.br/", "https://ensino.nead.ufrr.br/"],
    "UFAL": ["https://cied.ufal.br/", "https://editais.ufal.br/"],
    "UFBA": ["https://sead.ufba.br/"],
    "UNILAB": ["https://unilab.edu.br/iead/", "https://iead.unilab.edu.br/", "https://unilab.edu.br/iead/editais-em-andamento-iead/"],
    "UFC": ["https://virtual.ufc.br/"],
    "UFPE": ["https://www.ufpe.br/ead/editais", "https://www.ufpe.br/ead", "https://ead.ufpe.br/"],
    "UFPB": ["https://www.sead.ufpb.br/sead/", "https://cchsa.ufpb.br/", "https://www.ctdr.ufpb.br/sead/", "https://www.ccsa.ufpb.br/bap/", "https://www.cchla.ufpb.br/libras/", "https://www.sead.ufpb.br/sead/contents/paginas/processos-seletivos-uab-professor-formador/2026"],
    "UNIVASF": ["https://portais.univasf.edu.br/sead", "https://ps.univasf.edu.br/"],
    "UFS": ["https://sitecesad.ufs.br/", "https://cesad.ufs.br/", "https://www.sigaa.ufs.br/sigaa/public/processo_seletivo/lista.jsf"],
    "UFG": ["https://ciar.ufg.br/"],
    "UFMT": ["https://setec.ufmt.br/uab/selecaobolsauab/", "https://setec.ufmt.br/"],
    "UFGD": ["https://portal.faead.ufgd.edu.br/"],
    "UFMS": ["https://sead.ufms.br/", "https://agead.ufms.br/"],
    "UFJF": ["https://www.cead.ufjf.br/"],
    "UFOP": ["https://cead.ufop.br/"],
    "UFU": ["https://fagen.ufu.br/", "https://faces.ufu.br/"],
    "UFSJ": ["https://nead.ufsj.edu.br/"],
    "UNIFEI": ["https://ceduc.unifei.edu.br/"],
    "UFF": ["https://cead.uff.br/"],
    "UNIRIO": ["https://www.unirio.br/cead/"],
    "UFABC": ["https://netel.ufabc.edu.br/"],
    "UFPR": ["https://cipead.ufpr.br/"],
    "UTFPR": ["https://ead.utfpr.edu.br/"],
    "UFSM": ["https://www.ufsm.br/orgaos-suplementares/nte"],
    "UFMA": ["https://seletivos.dted.ufma.br/", "https://portalpadrao.ufma.br/dted/editais"],
    "FURG": ["https://sinsc.furg.br/"],
    "UFRGS": ["https://www.ufrgs.br/plageder/", "https://www.ufrgs.br/gip/", "https://www.ufrgs.br/litoral/editais-2026/"],
    "UFPel": ["https://wp.ufpel.edu.br/egpuab/"],
    "IFAM": ["https://ead.ifam.edu.br/", "https://ead2.ifam.edu.br/"],
    "IFAL": ["https://www2.ifal.edu.br/o-ifal/ensino/editais", "https://www2.ifal.edu.br/o-ifal/ensino/editais/2026"],
    "IFPE": ["https://selecoes.ead.ifpe.edu.br/", "https://portal.ifpe.edu.br/ead/"],
    "IFG": ["https://selecao.ifg.edu.br/"],
    "IF Baiano": ["https://concurso.ifbaiano.edu.br/", "https://ifbaiano.edu.br/portal/concursos/"],
    "IFES": ["https://cefor.ifes.edu.br/"],
    "IFTO": ["https://www.ifto.edu.br/cread"],
    "IFRN": ["https://ead.ifrn.edu.br/"],
    "IFRS": ["https://ead.ifrs.edu.br/"],
    "IFSULDEMINAS": ["https://portal.ifsuldeminas.edu.br/index.php/pos-graduacao-ead2"],
    "UEPA": ["https://www.uepa.br/pt-br/editais"],
    "UERN": ["https://dead.uern.br/", "https://dead.uern.br/selecoes"],
    "UECE": ["https://www.uece.br/sate/"],
    "UESPI": ["https://neadseletivos.uespi.br/"],
    "UEMA": ["https://uemanet.uema.br/"],
    "UEPG": ["https://nutead.uepg.br/"],
    "UNIOESTE": ["https://www.unioeste.br/portal/neaduni"],
    "UNIMONTES": ["https://www.cead.unimontes.br/"],
    "UEG": ["https://www.ueg.br/cear"],
    "IFB": ["https://www.ifb.edu.br/ead"],
    "IFBA": ["https://portal.ifba.edu.br/prpgi/editais", "https://portal.ifba.edu.br/ead/uab"],
    "IFPB": ["https://www.ifpb.edu.br/ead/processos-seletivos/editais-uab", "https://www.ifpb.edu.br/ead"],
    "UNICENTRO": ["https://www3.unicentro.br/"],
    "IBC": ["https://www.gov.br/ibc/pt-br/selecoes-e-concursos/processos-seletivos"],
    "UNEAL": ["https://www.uneal.edu.br/nead"],
    "UEMS": ["https://ead4.uems.br/"],
    "UNITINS": ["https://www.unitins.br/concursos/publico"],
    "UESC": ["https://nead.uesc.br/", "https://uesc.br/selecao_ead/"],
    "UESB": ["https://www.uesb.br/cead/", "https://www.uesb.br/editais/", "https://cead.uesb.br/editais/"],
    "UFRB": ["https://www.ufrb.edu.br/cfp/"],
    "UFCA": ["https://www.ufca.edu.br/cursos/educacao-a-distancia/centro-de-educacao-a-distancia/editais-e-selecoes/"],
    "UFRPE": ["https://www.ead.ufrpe.br/pt-br/ead-editais"],
    "UFPI": ["https://ufpi.br/editais-cead"],
    "UFRN": ["https://sedis.ufrn.br/editais/"],
    "UFERSA": ["https://nead.ufersa.edu.br/"],
    "UFCG": ["https://portal.ufcg.edu.br/editais-de-concursos-e-processos-seletivos/"],
    "IFCE": ["https://qselecao.ifce.edu.br/", "https://portal.ifce.edu.br/campus/reitoria/trabalhe-no-ifce/"],
}

# Siglas usadas pela CAPES/UAB ou pela ABRUEM que correspondem a instituições já na base
ALIASES = {"CEFET/RJ": ["CEFET-RJ"], "UFPI": ["FUFPI"], "IFF": ["IF FLUMINENSE"], "IFSertãoPE": ["IF SERTÃO-PE"],
           "IF Baiano": ["IFBAIANO"], "IFC": ["IFCATARINENSE"], "IFFar": ["IFFARROUPILHA"], "IF Goiano": ["IFGOIANO"],
           "IF Sudeste MG": ["IFSEMG", "IFSUDESTEMG"], "UVA": ["UVA-CE"], "UNIFAL-MG": ["UNIFAL"], "Uni-FACEF": ["UNIFACEF"]}

LISTAS = [
    {"nome": "Cadastro e-MEC", "url": "https://emec.mec.gov.br/", "uso": "Diretório oficial de instituições e cursos credenciados. Sem interface de dados aberta estável: conferência manual."},
    {"nome": "Dados UAB (CAPES)", "url": "https://www.gov.br/capes/pt-br/acesso-a-informacao/acoes-e-programas/articulacao-e-inovacao-em-educacao-aberta/sistema-universidade-aberta-do-brasil/dados-uab", "uso": "Relação de instituições e polos do Sistema UAB."},
    {"nome": "Dados abertos CAPES: Programa UAB 2023 a 2025", "url": "https://dadosabertos.capes.gov.br/dataset/2023-a-2025-programa-universidade-aberta-do-brasil-uab", "uso": "Conjunto de dados lido automaticamente pelo robô quinzenal."},
    {"nome": "ABRUEM: afiliadas", "url": "https://abruem.org.br/afiliadas/", "uso": "Lista vigente de universidades estaduais e municipais; o robô compara com a base a cada rodada."},
]

PORTAIS = [
    ("PCI Concursos", "https://www.pciconcursos.com.br/vagas/professor-m"),
    ("Concursos no Brasil", "https://concursosnobrasil.com/concursos/"),
    ("LinkedIn Jobs", "https://br.linkedin.com/jobs/professor-ead-vagas"),
    ("Indeed Brasil", "https://br.indeed.com/jobs?q=professor+ead"),
    ("Encontra Prof's", "https://encontraprofs.com.br/vagas"),
    ("PEBSP: tutor EaD", "https://www.pebsp.com/processo-seletivo/tutor-ead/"),
    ("PEBSP: especializações", "https://www.pebsp.com/cursos/especializacao/"),
    ("PEBSP: mestrados", "https://www.pebsp.com/cursos/mestrado/"),
    ("Folha Dirigida / Qconcursos", "https://folha.qconcursos.com/"),
    ("Ache Concursos", "https://www.acheconcursos.com.br/"),
    ("JC Concursos", "https://jcconcursos.com.br/"),
    ("Conecta Professores", "https://conectaprofessores.com/"),
    ("InfoEducação", "https://infoeducacao.com.br/"),
    ("Oportunidades MA", "https://oportunidadesma.com.br/"),
    ("Oportunidades Docentes", "https://www.oportunidadesdocentes.com/"),
    ("Oportunidades Docentes: processos seletivos", "https://www.oportunidadesdocentes.com/processos-seletivos"),
    ("Blog Veja História (fonte do Oportunidades Docentes)", "https://vejahistoria1.blogspot.com/feeds/posts/default?alt=rss&max-results=50"),
    ("Instagram @editais_brasil (só consulta manual)", "https://www.instagram.com/editais_brasil/"),
]


def parse(block, categoria):
    out = []
    for line in block.strip().splitlines():
        sigla, nome, uf, dom, ead = (line.split("|") + [""])[:5]
        out.append({"sigla": sigla, "nome": nome, "categoria": categoria, "uf": uf,
                    "url": "https://" + dom.strip("/") + "/", "ead_url": ead or None})
    return out


inst_ = (parse(FEDERAIS, "Universidade federal") + parse(IFS, "Instituto Federal, CEFET ou Colégio Pedro II")
        + parse(ESTADUAIS, "Universidade estadual ou municipal") + parse(OUTRAS_UAB, "Outra instituição pública da UAB")
        + parse(OUTROS_ORGAOS, "Outro órgão público com EaD"))
BLOCOS = json.load(open(ROOT / "data" / "blocos.json", encoding="utf-8"))["blocos"] if (ROOT / "data" / "blocos.json").exists() else []
BLOCO_UF = {uf: b["bloco"] for b in BLOCOS for uf in b["ufs"]}
inst = []
for i in inst_:
    uni = ([i["ead_url"]] if i["ead_url"] else []) + [u for u in UNIDADES.get(i["sigla"], []) if u != i["ead_url"]]
    inst.append(dict(i, aliases=ALIASES.get(i["sigla"], []), unidades_ead=uni, ead_url=uni[0] if uni else None, bloco=BLOCO_UF.get(i["uf"])))
fontes = {"listas_mestras": LISTAS,
          "portais": [{"nome": n, "url": u} for n, u in PORTAIS],
          "instituicoes": inst}
(ROOT / "data" / "fontes.json").write_text(json.dumps(fontes, ensure_ascii=False, indent=1))
print(len(inst), "instituições")
