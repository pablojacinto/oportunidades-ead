/* Orienta EAD: leitura dos dados, filtros, mapa e páginas. Sem dependências. */
(() => {
  'use strict';
  const $ = (s, el = document) => el.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const HOJE = (() => { const d = new Date(); const p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}`; })();
  const MESES = ['jan.','fev.','mar.','abr.','maio','jun.','jul.','ago.','set.','out.','nov.','dez.'];
  const fmt = iso => { if (!iso) return ''; const [y,m,d] = iso.split('-'); return `${d}/${m}/${y}`; };
  const fmtCurto = iso => { if (!iso) return ''; const [,m,d] = iso.split('-'); return `${d}/${m}`; };
  const fmtLongo = iso => { if (!iso) return ''; const [y,m,d] = iso.split('-'); return `${+d} ${MESES[+m-1]} ${y}`; };
  const dias = iso => Math.round((Date.parse(iso + 'T12:00:00') - Date.parse(HOJE + 'T12:00:00')) / 864e5);
  const NV = 'não verificado nesta rodada';
  const proxRodada = () => { const [y,m,d] = HOJE.split('-').map(Number); const p = n => String(n).padStart(2,'0'); if (d < 15) return `${y}-${p(m)}-15`; return m === 12 ? `${y+1}-01-01` : `${y}-${p(m+1)}-01`; };
  const vagasTxt = v => { if (!v) return ''; if (/vaga/i.test(v)) return v; const m = v.match(/^([\d.]+)(.*)$/); return m ? `${m[1]} vagas${m[2]}` : v; };
  const norm = s => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();

  const UFS = {AC:'Acre',AL:'Alagoas',AP:'Amapá',AM:'Amazonas',BA:'Bahia',CE:'Ceará',DF:'Distrito Federal',ES:'Espírito Santo',GO:'Goiás',MA:'Maranhão',MT:'Mato Grosso',MS:'Mato Grosso do Sul',MG:'Minas Gerais',PA:'Pará',PB:'Paraíba',PR:'Paraná',PE:'Pernambuco',PI:'Piauí',RJ:'Rio de Janeiro',RN:'Rio Grande do Norte',RS:'Rio Grande do Sul',RO:'Rondônia',RR:'Roraima',SC:'Santa Catarina',SP:'São Paulo',SE:'Sergipe',TO:'Tocantins'};
  const REG = {Norte:['AC','AP','AM','PA','RO','RR','TO'],Nordeste:['AL','BA','CE','MA','PB','PE','PI','RN','SE'],'Centro-Oeste':['DF','GO','MT','MS'],Sudeste:['ES','MG','RJ','SP'],Sul:['PR','RS','SC']};
  const regiao = uf => Object.keys(REG).find(r => REG[r].includes(uf)) || '';
  const TIPOS = {orientador_tcc:'Orientador de TCC', formador_regente:'Professor formador / regente', conteudista:'Conteudista', tutor_mediador:'Tutor / mediador', outro:'Outras funções'};
  const NIVEIS = {especializacao:'Especialização EaD', graduacao:'Graduação EaD', mestrado:'Mestrado EaD'};
  const VINC = {uab:'Bolsa UAB/CAPES', outro:'Outro programa'};

  const D = {descobertas: [], docentes: [], estudantes: [], fontes: null, radar: null, rodadas: [], rodada: null, meta: {}, mapa: null};
  const F = {q:'', uf:'', reg:'', inst:'', mod:'', vinc:'', sit:'ativos', bolsa:'', taxa:'', soConf:false, aberto:false};

  /* ---------- situação ---------- */
  function situacao(o) {
    if (o.encerrada_atestada) return {k:'enc', label:'Encerrada'};
    if (o.fim && o.fim < HOJE) return {k:'enc', label:'Encerrada'};
    if (o.inicio && o.inicio > HOJE) return {k:'breve', label:'Prazo a confirmar', extra:`abre em ${fmt(o.inicio)}`};
    if (o.fim && ((o.inicio && o.inicio <= HOJE) || o.aberta_atestada)) return {k:'aberta', label:'Inscrições abertas'};
    return {k:'conf', label:'Prazo a confirmar'};
  }
  const ordem = {aberta:0, breve:1, conf:2, enc:3};
  function ordenar(a, b) {
    const sa = situacao(a), sb = situacao(b);
    if (ordem[sa.k] !== ordem[sb.k]) return ordem[sa.k] - ordem[sb.k];
    if (sa.k === 'aberta') return a.fim.localeCompare(b.fim);
    if (sa.k === 'breve') return a.inicio.localeCompare(b.inicio);
    if (sa.k === 'enc') return (b.fim || '').localeCompare(a.fim || '');
    return (a.sigla || '').localeCompare(b.sigla || '');
  }

  /* ---------- carga ---------- */
  async function j(p) { try { const r = await fetch(p, {cache:'no-cache'}); return r.ok ? r.json() : null; } catch { return null; } }
  async function carregar() {
    const [doc, est, fon, rad, rods, rod, meta, desc, svg] = await Promise.all([
      j('data/docentes.json'), j('data/estudantes.json'), j('data/fontes.json'), j('data/radar.json'),
      j('data/rodadas.json'), j('data/rodada_atual.json'), j('data/meta.json'), j('data/fontes_descobertas.json'),
      fetch('assets/img/brasil.svg').then(r => r.text()).catch(() => '')]);
    Object.assign(D, {docentes: doc || [], estudantes: est || [], fontes: fon, radar: rad, rodadas: rods || [], rodada: rod, meta: meta || {}, descobertas: desc || []});
    D.mapa = [...svg.matchAll(/<path\s+id="(\w+)"\s+aria-label="([^"]+)"\s+d="([^"]+)"/g)].map(m => ({uf: m[1].toUpperCase(), nome: m[2], d: m[3]}));
    const conf = D.meta.ultima_conferencia_manual, auto = D.meta.ultima_rodada_automatica;
    D.ultima = [conf, auto].filter(Boolean).sort().pop();
    $('#issue-date').innerHTML = `<b>Atualizado em ${fmtLongo(D.ultima) || '—'}</b>. Conferência dos editais: ${fmtLongo(conf) || '—'}; varredura automática: ${auto ? fmtLongo(auto) : 'primeira rodada pendente'}`;
    $('#foot-date').textContent = `Última atualização dos dados: ${fmtLongo(D.ultima)}${D.meta.ultima_atualizacao && D.meta.ultima_atualizacao.startsWith(D.ultima) ? ', às ' + D.meta.ultima_atualizacao.slice(11) : ''}. Próxima varredura automática: ${fmtLongo(proxRodada())}, a partir das 8h (horário de Brasília). Atualização quinzenal, nos dias 1 e 15 de cada mês.`;
  }

  /* ---------- filtros ---------- */
  function rota() {
    const h = location.hash.replace(/^#\/?/, '').split('/');
    return {view: h[0] || 'docentes', sub: h[1] || ''};
  }
  function baseLista(r) {
    if (r.view === 'docentes') return D.docentes.filter(o => !r.sub || o.tipo === r.sub);
    return D.estudantes.filter(o => o.nivel === (r.sub || 'especializacao'));
  }
  function passa(o, ignorarUF) {
    const s = situacao(o);
    if (F.sit === 'ativos' && s.k === 'enc') return false;
    if (F.sit === 'abertas' && s.k !== 'aberta') return false;
    if (F.sit === 'confirmar' && !(s.k === 'breve' || s.k === 'conf')) return false;
    if (F.sit === 'encerradas' && s.k !== 'enc') return false;
    if (!ignorarUF && F.uf && o.uf !== F.uf) return false;
    if (F.reg && regiao(o.uf) !== F.reg) return false;
    if (F.inst && o.sigla !== F.inst) return false;
    if (F.mod && !norm(o.modalidade).includes(F.mod)) return false;
    if (F.vinc && (o.vinculo || 'ni') !== F.vinc) return false;
    if (F.soConf && !o.confirmada) return false;
    if (F.bolsa) {
      const v = o.bolsa_valor;
      if (F.bolsa === 'ni' && v) return false;
      if (F.bolsa === 'ate1100' && !(v && v <= 1100)) return false;
      if (F.bolsa === '1101a1850' && !(v && v > 1100 && v <= 1850)) return false;
      if (F.bolsa === 'acima' && !(v && v > 1850)) return false;
    }
    if (F.taxa) {
      const t = norm(o.taxa);
      const gratis = /sem taxa|gratuita|isento/.test(t);
      if (F.taxa === 'sem' && !gratis) return false;
      if (F.taxa === 'com' && !(t && !gratis)) return false;
    }
    if (F.q) {
      const hay = norm([o.funcao, o.curso, o.area, o.instituicao, o.sigla, o.unidade, o.edital, o.uf, UFS[o.uf], o.requisitos, o.obs, o.modalidade].join(' '));
      if (!norm(F.q).split(/\s+/).every(t => hay.includes(t))) return false;
    }
    return true;
  }
  const limpar = () => Object.assign(F, {q:'', uf:'', reg:'', inst:'', mod:'', vinc:'', sit:'ativos', bolsa:'', taxa:'', soConf:false});

  /* ---------- mapa ---------- */
  const CORES = ['#EFEDE6', '#FFE680', '#FFCC00', '#C79A00', '#1A1A1A'];
  const faixa = n => n === 0 ? 0 : n === 1 ? 1 : n <= 3 ? 2 : n <= 6 ? 3 : 4;
  function mapaSVG(contagem) {
    return `<svg class="map" viewBox="0 0 613 639" role="group" aria-label="Mapa do Brasil. Selecione um estado para filtrar a lista.">${D.mapa.map(p => {
      const n = contagem[p.uf] || 0, sel = F.uf === p.uf;
      return `<path tabindex="0" role="button" aria-pressed="${sel}" data-uf="${p.uf}" class="${sel ? 'sel' : ''}" fill="${CORES[faixa(n)]}" d="${p.d}" aria-label="${esc(p.nome)}: ${n} ${n === 1 ? 'seleção' : 'seleções'}"><title>${esc(p.nome)}: ${n}</title></path>`;
    }).join('')}</svg>`;
  }

  /* ---------- registro ---------- */
  function caixaPrazo(o, s) {
    if (s.k === 'aberta') { const n = dias(o.fim); return `<div class="days" aria-label="Encerra ${n === 0 ? 'hoje' : `em ${n} dias`}"><b>${n === 0 ? 'hoje' : n}</b><small>${n === 0 ? 'último dia' : n === 1 ? 'dia' : 'dias'}</small></div>`; }
    if (s.k === 'breve') return `<div class="days soon"><b>abre</b><small>${fmtCurto(o.inicio)}</small></div>`;
    if (s.k === 'enc') return `<div class="days closed"><b>encerrada</b><small>${o.fim ? fmtCurto(o.fim) : ''}</small></div>`;
    return `<div class="days tbc"><b>?</b><small>prazo a confirmar</small></div>`;
  }
  function linhaDoc(o) {
    const s = situacao(o);
    const titulo = [o.funcao, o.curso].filter(Boolean).join(', ');
    const pag = o.pagamento || (o.vinculo === 'uab' ? 'Bolsa UAB/CAPES; valor ' + NV : NV);
    const meta = [o.edital, vagasTxt(o.vagas),
      o.inicio && o.fim ? `inscrições de ${fmtCurto(o.inicio)} a ${fmt(o.fim)}` : o.fim ? `inscrições até ${fmt(o.fim)}` : ''].filter(Boolean).join(', ');
    return item(o, s, titulo, meta, [
      o.vinculo === 'uab' ? `<span class="pill">Bolsa UAB/CAPES</span>` : o.vinculo === 'outro' ? `<span class="pill w">Outro programa</span>` : `<span class="pill n">Vínculo ${NV}</span>`,
      o.bolsa_valor ? `<span class="pill">R$ ${o.bolsa_valor.toLocaleString('pt-BR')}</span>` : ''
    ], [
      ['Função', o.funcao], ['Curso ou área', o.curso], ['Nível do curso', o.nivel_curso], ['Modalidade', o.modalidade], ['Polos', o.polos],
      ['Bolsa ou remuneração', pag], ['Vagas', o.vagas], ['Requisitos principais', o.requisitos],
      ['Início das inscrições', o.inicio ? fmt(o.inicio) : null], ['Fim das inscrições', o.fim ? fmt(o.fim) : null]
    ]);
  }
  function linhaEst(o) {
    const s = situacao(o);
    const meta = [o.edital, vagasTxt(o.vagas), o.inicio && o.fim ? `inscrições de ${fmtCurto(o.inicio)} a ${fmt(o.fim)}` : o.fim ? `inscrições até ${fmt(o.fim)}` : ''].filter(Boolean).join(', ');
    const gr = /sem taxa|gratuita/.test(norm(o.taxa));
    return item(o, s, o.curso, meta, [
      `<span class="pill w">${esc(o.modalidade || 'EaD')}</span>`,
      o.vinculo === 'uab' ? `<span class="pill">UAB/CAPES</span>` : '',
      o.taxa ? `<span class="pill ${gr ? 'g' : 'n'}">${gr ? 'Inscrição sem taxa' : 'Taxa: ' + esc(o.taxa)}</span>` : ''
    ], [
      ['Curso', o.curso], ['Área', o.area], ['Modalidade', o.modalidade], ['Polos', o.polos], ['Vagas', o.vagas],
      ['Público-alvo', o.publico_alvo], ['Requisitos', o.requisitos], ['Taxa ou gratuidade', o.taxa],
      ['Início das inscrições', o.inicio ? fmt(o.inicio) : null], ['Fim das inscrições', o.fim ? fmt(o.fim) : null], ['Início das aulas', o.inicio_aulas]
    ]);
  }
  function item(o, s, titulo, meta, pills, campos) {
    const sitPill = s.k === 'aberta' ? `<span class="pill g">Inscrições abertas</span>` : s.k === 'enc' ? `<span class="pill n">Encerrada</span>` : `<span class="pill n">${s.label}${s.extra ? ', ' + s.extra : ''}</span>`;
    const conf = o.confirmada ? '' : `<span class="pill w" title="Divulgação encontrada; o edital ainda não foi lido na fonte oficial">Não confirmada na fonte oficial</span>`;
    let btns = '';
    if (o.link) btns += `<a class="btn" href="${esc(o.link)}" target="_blank" rel="noopener">${o.confirmada ? 'Edital oficial' : 'Página oficial'}${o.confirmada ? '' : '<small>não conferida</small>'}</a>`;
    if (o.descoberta) btns += `<a class="btn alt" href="${esc(o.descoberta.url)}" target="_blank" rel="noopener">Divulgação<small>${esc(o.descoberta.nome)}</small></a>`;
    const dl = campos.map(([k, v]) => `<dt>${k}</dt><dd>${v ? esc(v) : `<span class="neu">${NV}</span>`}</dd>`).join('');
    return `<li class="row">${caixaPrazo(o, s)}<div>
      <span class="in">${esc([o.sigla, o.unidade].filter(Boolean).join(', '))}${o.uf ? ` · ${o.uf}` : ''}</span>
      <h3>${esc(titulo)}</h3>
      <p class="meta">${sitPill}${conf}${pills.join('')}</p>
      ${meta ? `<p class="meta">${esc(meta)}</p>` : ''}
      <details><summary>Detalhes do registro</summary><dl>
        <dt>Instituição</dt><dd>${esc(o.instituicao)}${o.unidade ? `, ${esc(o.unidade)}` : ''} (${o.uf})</dd>
        <dt>Edital</dt><dd>${o.edital ? esc(o.edital) : `<span class="neu">${NV}</span>`}</dd>
        ${dl}<dt>Situação</dt><dd>${s.label}${s.extra ? ` (${s.extra})` : ''}</dd>
        <dt>Última verificação</dt><dd>${fmt(o.verificado_em)}</dd>
        ${o.obs ? `<dt>Observação</dt><dd>${esc(o.obs)}</dd>` : ''}
        ${o.descoberta ? `<dt>Portal de descoberta</dt><dd><a href="${esc(o.descoberta.url)}" target="_blank" rel="noopener">${esc(o.descoberta.nome)}</a> (referência secundária)</dd>` : ''}
      </dl></details></div>
      <div class="btns">${btns}</div></li>`;
  }

  /* ---------- vista principal ---------- */
  function vistaLista(r) {
    const doc = r.view === 'docentes';
    const base = baseLista(r);
    const lista = base.filter(o => passa(o)).sort(ordenar);
    const contagem = {};
    base.filter(o => passa(o, true) && situacao(o).k !== 'enc').forEach(o => contagem[o.uf] = (contagem[o.uf] || 0) + 1);
    const abertas = lista.filter(o => situacao(o).k === 'aberta').length;
    const sub = doc
      ? [['', 'Todas as funções'], ...Object.entries(TIPOS)].map(([k, v]) => { const n = D.docentes.filter(o => (!k || o.tipo === k) && situacao(o).k !== 'enc').length; if (k && !n && r.sub !== k) return ''; return `<a href="#/docentes${k ? '/' + k : ''}" aria-current="${r.sub === k}">${v}<span>${n}</span></a>`; }).join('')
      : Object.entries(NIVEIS).map(([k, v]) => { const n = D.estudantes.filter(o => o.nivel === k && situacao(o).k !== 'enc').length; return `<a href="#/estudantes/${k}" aria-current="${(r.sub || 'especializacao') === k}">${v}<span>${n}</span></a>`; }).join('');
    const insts = [...new Set(base.map(o => o.sigla))].sort((a, b) => a.localeCompare(b, 'pt'));
    const h1 = doc ? 'Onde há seleção para docência em EaD' : {especializacao:'Especializações a distância com seleção aberta', graduacao:'Graduações a distância em instituições públicas', mestrado:'Mestrados a distância e gratuitos'}[r.sub || 'especializacao'];
    const lede = doc
      ? 'Orientação de TCC, professor formador ou regente, conteudista, tutoria e mediação pedagógica em universidades e institutos públicos. Escolha um estado no mapa para filtrar; cada registro remete ao edital.'
      : 'Ingresso de estudantes em cursos EaD ou semipresenciais de instituições públicas ou gratuitas. A modalidade de cada curso aparece no registro; cursos presenciais ficam de fora.';
    const sel = (id, lbl, opts, val) => `<label>${lbl}<select data-f="${id}">${opts.map(([v, t]) => `<option value="${v}"${val === v ? ' selected' : ''}>${t}</option>`).join('')}</select></label>`;
    const mais = [
      sel('sit', 'Situação', [['ativos','Abertas e a confirmar'],['abertas','Só inscrições abertas'],['confirmar','Só prazo a confirmar'],['encerradas','Encerradas'],['todas','Todas']], F.sit),
      sel('uf', 'Estado', [['','Todos'], ...Object.entries(UFS).sort((a,b)=>a[1].localeCompare(b[1],'pt')).map(([k, v]) => [k, v])], F.uf),
      sel('reg', 'Região', [['','Todas'], ...Object.keys(REG).map(k => [k, k])], F.reg),
      sel('inst', 'Instituição', [['','Todas'], ...insts.map(s => [s, s])], F.inst),
      sel('mod', 'Modalidade', [['','Todas'],['ead','EaD (inclui com encontros)'],['semipresencial','Semipresencial']], F.mod),
      sel('vinc', 'Vínculo', [['','Todos'],['uab','UAB/CAPES'],['outro','Outro programa'],['ni','Não verificado']], F.vinc),
      doc ? sel('bolsa', 'Bolsa ou remuneração', [['','Qualquer valor'],['ate1100','Até R$ 1.100'],['1101a1850','De R$ 1.101 a R$ 1.850'],['acima','Acima de R$ 1.850'],['ni','Valor não informado']], F.bolsa)
          : sel('taxa', 'Taxa de inscrição', [['','Indiferente'],['sem','Sem taxa'],['com','Com taxa']], F.taxa),
      `<label class="chk"><input type="checkbox" data-f="soConf"${F.soConf ? ' checked' : ''}> Só confirmadas na fonte oficial</label>`
    ].join('');
    const nFiltros = ['uf','reg','inst','mod','vinc','bolsa','taxa'].filter(k => F[k]).length + (F.soConf ? 1 : 0) + (F.sit !== 'ativos' ? 1 : 0) + (F.q ? 1 : 0);

    $('#conteudo').innerHTML = `
      <nav class="sub" aria-label="${doc ? 'Funções' : 'Nível do curso'}">${sub}</nav>
      <div class="wrap">
        <section class="mapcol" aria-labelledby="h1">
          <div class="txt"><h1 id="h1">${h1}</h1><p class="lede">${lede}</p></div>
          <div class="mapbox">${mapaSVG(contagem)}
            <div class="legend" aria-hidden="true">Seleções abertas ou a confirmar <i style="background:${CORES[0]}"></i>0 <i style="background:${CORES[1]}"></i>1 <i style="background:${CORES[2]}"></i>2–3 <i style="background:${CORES[3]}"></i>4–6 <i style="background:${CORES[4]}"></i>7+</div>
            <div class="foot"><p><sup>1</sup> Contagem pelo estado da instituição ofertante, sem as encerradas.</p>
            <p><sup>2</sup> Registros marcados como “não confirmada” vieram de portais de divulgação; o edital ainda será lido na fonte oficial.</p></div>
          </div>
        </section>
        <section class="listcol" aria-labelledby="h2">
          <p class="upd"><span>Atualizado em</span> <b>${fmtLongo(D.ultima)}</b><small>Conferência dos editais em ${fmt(D.meta.ultima_conferencia_manual)}${D.meta.ultima_rodada_automatica ? `; varredura automática em ${fmt(D.meta.ultima_rodada_automatica)}` : ''}. <a href="#/metodo">Como verificamos</a></small></p>
          <div class="st"><h2 id="h2">${F.uf ? UFS[F.uf] : 'Brasil'}</h2><span aria-live="polite">${lista.length} ${lista.length === 1 ? 'registro' : 'registros'}, ${abertas} com inscrições abertas</span>${F.uf ? '<button type="button" data-act="todo-brasil">ver o Brasil todo</button>' : ''}</div>
          <div class="filters"><label class="sr" for="q">Buscar</label><input id="q" type="search" placeholder="${doc ? 'Área, disciplina, curso, função ou instituição' : 'Curso, área ou instituição'}" value="${esc(F.q)}">
            <button type="button" class="toggle" aria-expanded="${F.aberto}" aria-controls="mais">Filtros${nFiltros ? ` (${nFiltros})` : ''}</button></div>
          <div id="mais" class="more${F.aberto ? ' open' : ''}">${mais}</div>
          <div class="actions"><span>Ordenado pelo prazo final mais próximo.</span>${nFiltros ? '<button type="button" data-act="limpar">Limpar filtros</button>' : ''}</div>
          ${lista.length ? `<ul class="list">${lista.map(doc ? linhaDoc : linhaEst).join('')}</ul>`
            : `<div class="empty">Nenhum registro com esses filtros.${F.sit === 'ativos' ? ' Pode haver seleções encerradas no arquivo.' : ''}<br><button type="button" data-act="limpar">Limpar filtros</button></div>`}
          ${vistaRadar(doc ? 'docente' : 'estudante', r.sub)}
        </section>
      </div>`;
  }

  function vistaRadar(publico, sub) {
    const rad = D.radar;
    const head = `<section class="radar" aria-labelledby="rh"><h2 id="rh">Achados do robô, ainda não conferidos</h2>`;
    if (!rad) return head + `<p class="d">A varredura automática percorre os sites das instituições e os portais de divulgação a cada quinze dias (dias 1 e 15 de cada mês, às 8h, horário de Brasília). A primeira rodada ainda não rodou; os achados aparecerão aqui, separados dos registros conferidos.</p></section>`;
    const okCat = c => publico === 'docente' ? (!sub || c.categoria === sub) : c.categoria === (sub || 'especializacao');
    const lst = rad.candidatos.filter(c => c.publico === publico && okCat(c) && (!F.uf || c.uf === F.uf || !c.uf));
    const inst = lst.filter(c => c.origem === 'instituicao').slice(0, 25), port = lst.filter(c => c.origem !== 'instituicao').slice(0, 15);
    const li = c => `<li><a href="${esc(c.url)}" target="_blank" rel="noopener">${esc(c.titulo)}</a><small>${c.sigla ? esc(c.sigla) + (c.uf ? ' · ' + c.uf : '') : esc(c.origem.replace('portal:', 'Portal: '))}, visto pela primeira vez em ${fmt(c.primeira_vez)}${c.pagina ? `, na página <a href="${esc(c.pagina)}" target="_blank" rel="noopener">de origem</a>` : ''}</small></li>`;
    return head + `<p class="d">Links encontrados na rodada de ${fmt(rad.gerado_em)} cujo texto indica seleção pertinente. Não são registros confirmados: podem estar encerrados ou fora do escopo. Os confirmados entram na lista acima com o edital conferido.</p>
      ${inst.length ? `<h3 class="in">Sites institucionais</h3><ul class="list">${inst.map(li).join('')}</ul>` : '<p class="d">Nenhum achado institucional para este recorte.</p>'}
      ${port.length ? `<h3 class="in">Portais de divulgação</h3><ul class="list">${port.map(li).join('')}</ul>` : ''}</section>`;
  }

  /* ---------- arquivo ---------- */
  let abaArq = 'docentes';
  function vistaArquivo() {
    const base = abaArq === 'docentes' ? D.docentes : D.estudantes;
    const enc = base.filter(o => situacao(o).k === 'enc').sort(ordenar);
    $('#conteudo').innerHTML = `<div class="page">
      <div class="page-head"><div><h1>Arquivo de seleções encerradas</h1><p>Registros cujo prazo terminou permanecem aqui como histórico, com o link do edital. Servem para antecipar quando cada instituição costuma abrir novas chamadas.</p></div><img src="assets/img/arquivo.svg" alt="Ilustração: arquivo de gavetas com fichas de editais e uma lupa"></div>
      <div class="tabs2" role="group" aria-label="Público"><button type="button" data-arq="docentes" aria-pressed="${abaArq === 'docentes'}">Para docentes</button><button type="button" data-arq="estudantes" aria-pressed="${abaArq === 'estudantes'}">Para estudantes</button></div>
      <p class="in">${enc.length} registros encerrados</p>
      <ul class="list">${enc.map(abaArq === 'docentes' ? linhaDoc : linhaEst).join('')}</ul></div>`;
  }

  /* ---------- fontes ---------- */
  function vistaFontes() {
    const f = D.fontes; if (!f) { $('#conteudo').innerHTML = '<div class="page"><p>Não foi possível carregar a lista de fontes.</p></div>'; return; }
    const rod = D.rodada;
    const inac = new Set((rod?.inacessiveis || []).map(x => x.sigla));
    const semEad = new Set(rod?.sem_pagina_ead_localizada || []);
    const status = s => !rod ? '<span class="neu">aguardando 1ª rodada</span>' : inac.has(s) ? '<span class="bad">inacessível</span>' : semEad.has(s) ? '<span class="neu">lida; página EaD não localizada</span>' : !(rod.paginas_por_instituicao && s in rod.paginas_por_instituicao) ? '<span class="neu">entra na próxima rodada</span>' : '<span class="ok">lida; página EaD localizada</span>';
    const pagsEad = s => (rod?.paginas_por_instituicao?.[s] || []).slice(0, 3);
    const grupo = (cat, titulo) => {
      const l = f.instituicoes.filter(i => i.categoria === cat).sort((a, b) => a.uf.localeCompare(b.uf) || a.sigla.localeCompare(b.sigla, 'pt'));
      return `<h3>${titulo} (${l.length})</h3><div class="tbl-wrap"><table><thead><tr><th>Sigla</th><th>Instituição</th><th>UF</th><th>Bloco</th><th>Site oficial</th><th>Página de EaD, editais ou seleção</th><th>Última rodada</th></tr></thead><tbody>
        ${l.map(i => { const uni = (i.unidades_ead && i.unidades_ead.length) ? i.unidades_ead : (i.ead_url ? [i.ead_url] : []); const extra = pagsEad(i.sigla).filter(u => !uni.includes(u)); return `<tr><td>${esc(i.sigla)}</td><td>${esc(i.nome)}</td><td>${i.uf}</td><td>${i.bloco || ''}</td><td><a href="${esc(i.url)}" target="_blank" rel="noopener">${esc(i.url.replace(/^https:\/\//, '').replace(/\/$/, ''))}</a></td><td>${uni.map(u => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(u.replace(/^https?:\/\//, '').slice(0, 70))}</a>`).join('<br>')}${uni.length && extra.length ? '<br>' : ''}${extra.map(u => `<br><a href="${esc(u)}" target="_blank" rel="noopener">${esc(u.replace(/^https?:\/\//, '').slice(0, 70))}</a>`).join('')}${!uni.length && !extra.length ? '<span class="neu">a localizar</span>' : ''}</td><td>${status(i.sigla)}</td></tr>`; }).join('')}</tbody></table></div>`;
    };
    const lm = rod?.listas_mestras;
    const lacunas = rod ? `<ul>
      <li>${rod.inacessiveis.length} instituições não responderam: ${rod.inacessiveis.map(x => esc(x.sigla)).join(', ') || 'nenhuma'}.</li>
      <li>${rod.sem_pagina_ead_localizada.length} instituições lidas sem página de EaD localizada automaticamente.</li>
      <li>ABRUEM: ${lm?.abruem?.ok ? `${lm.abruem.total_lido} nomes lidos; ${lm.abruem.ausentes_na_base.length} ainda fora da base${lm.abruem.ausentes_na_base.length ? ': ' + lm.abruem.ausentes_na_base.slice(0, 20).map(esc).join('; ') : ''}` : 'lista não pôde ser lida (' + esc(lm?.abruem?.erro || '') + ')'}.</li>
      <li>CAPES/UAB: ${lm?.capes_uab?.ok ? `${lm.capes_uab.ies_na_lista} instituições nos dados abertos; ${lm.capes_uab.ausentes_na_base.length} siglas sem correspondência direta na base` : 'dados abertos não puderam ser lidos (' + esc(lm?.capes_uab?.erro || '') + ')'}.</li>
      <li>e-MEC: ${esc(lm?.emec?.erro || '')}.</li>
      <li>Portais de divulgação com erro: ${rod.portais.filter(p => p.erro).map(p => esc(p.nome)).join(', ') || 'nenhum'}.</li></ul>`
      : `<p>A base inicial foi montada em ${fmt(D.meta.ultima_conferencia_manual)} por buscas na web, em sites oficiais e portais de divulgação. Nessa rodada os sites institucionais não foram percorridos um a um, e as listas da ABRUEM, da CAPES/UAB e do e-MEC ainda não foram cruzadas com a base. Essas tarefas cabem ao robô quinzenal, cuja primeira rodada vai preencher esta seção. A cobertura nacional, portanto, ainda não está completa.</p>`;
    $('#conteudo').innerHTML = `<div class="page">
      <div class="page-head"><div><h1>Fontes consultadas</h1><p>Diretórios institucionais e listas-mestras não são editais: servem para saber onde procurar. Os portais de divulgação ajudam a descobrir chamadas, mas a confirmação é sempre feita no edital ou na página oficial da instituição.</p></div><img src="assets/img/docencia.svg" alt="Ilustração: mesa de orientação com laptop, pilha de trabalhos e antena de polo EaD"></div>
      <h2>Listas-mestras nacionais</h2><ul>${f.listas_mestras.map(l => `<li><a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.nome)}</a>: ${esc(l.uso)}</li>`).join('')}</ul>
      <h2>Lacunas da última rodada</h2>${lacunas}
      <h2>Ampliação automática da busca</h2>
      <p>A cada rodada o robô acrescenta à varredura, sem esperar edição manual: instituições que aparecem na lista da ABRUEM ou nos dados abertos da CAPES/UAB e ainda não estão na base; domínios de instituições citados como link oficial em matérias dos portais de divulgação; páginas de EaD, editais e seleções que ele localiza dentro de cada site; e, uma vez por mês, os endereços típicos de unidades de EaD em cada domínio (ead., nead., sead., cead., dead., uab., /ead, /uab e semelhantes), que passam a ser lidos quando respondem com página de educação a distância. Cada instituição pode ter várias unidades cadastradas — núcleo ou secretaria central, portal de seleção e faculdades ou campi que publicam editais próprios —, que passam a ser lidas diretamente nas rodadas seguintes (e saem da lista depois de três falhas seguidas). Termos de busca extras podem ser acrescentados no arquivo <code>data/termos.json</code>.</p>
      ${rod?.ampliacao ? `<p class="in">Na última rodada: ${rod.ampliacao.instituicoes_novas.length} instituições novas, ${rod.ampliacao.paginas_novas_aprendidas} páginas novas aprendidas; ${rod.ampliacao.paginas_conhecidas_total} páginas conhecidas no total.</p>` : '<p class="in">Os números aparecem após a primeira rodada automática.</p>'}
      ${D.descobertas.length ? `<h3>Instituições incorporadas pelo robô (${D.descobertas.length})</h3><div class="tbl-wrap"><table><thead><tr><th>Sigla</th><th>Nome</th><th>Site</th><th>Origem</th><th>Desde</th><th>Última rodada</th></tr></thead><tbody>${D.descobertas.map(d => `<tr><td>${esc(d.sigla)}</td><td>${esc(d.nome)}</td><td>${d.url ? `<a href="${esc(d.url)}" target="_blank" rel="noopener">${esc(d.url.replace(/^https:\/\//, ''))}</a>` : '<span class="bad">site a localizar</span>'}</td><td>${esc(d.origem)}</td><td>${fmt(d.descoberta_em)}</td><td>${d.url ? status(d.sigla) : '<span class="neu">fora da varredura até o site ser informado</span>'}</td></tr>`).join('')}</tbody></table></div><p class="d">Incorporação automática: a pertinência de cada instituição é revista na conferência.</p>` : ''}
      <h2>Instituições acompanhadas (${f.instituicoes.length + D.descobertas.length})</h2>
      <p>Em cada instituição o robô procura o núcleo de EaD/UAB e suas variações de nome (NEaD, CEAD, SEaD, DEAD, CREAD, CEFOR, campus virtual, coordenação UAB), além das páginas de editais e processos seletivos. Em institutos federais, as chamadas de campus nem sempre aparecem na página da reitoria.</p>
      ${grupo('Universidade federal', 'Universidades federais')}${grupo('Universidade estadual ou municipal', 'Universidades estaduais e municipais')}${grupo('Instituto Federal, CEFET ou Colégio Pedro II', 'Institutos Federais, CEFETs e Colégio Pedro II')}${grupo('Outra instituição pública da UAB', 'Demais participantes da UAB')}${grupo('Outro órgão público com EaD', 'Outros órgãos públicos (escolas de governo e de saúde)')}
      <h2>Portais complementares de descoberta</h2><p>Usados só para descobrir chamadas. Quando um registro vem daqui, o link oficial é o principal e o portal aparece como referência secundária identificada.</p>
      <ul>${f.portais.map(p => `<li><a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.nome)}</a></li>`).join('')}</ul></div>`;
  }

  /* ---------- método ---------- */
  function vistaMetodo() {
    const hist = D.rodadas;
    $('#conteudo').innerHTML = `<div class="page">
      <div class="page-head"><div><h1>Como as seleções são encontradas e conferidas</h1><p>O site separa o que foi lido no edital oficial do que só foi visto em divulgação. Cada registro mostra a data da última verificação.</p></div><img src="assets/img/estudos.svg" alt="Ilustração: pilha de livros com capelo de formatura e tela de curso a distância"></div>
      <h2>Rotina quinzenal</h2>
      <ol><li>Nos dias 1 e 15 de cada mês, a partir das 8h (horário de Brasília), uma rotina automática no GitHub Actions percorre as instituições da página Fontes, uma a uma, e os portais de divulgação.</li>
      <li>Ela lê as listas da ABRUEM e os dados abertos da CAPES/UAB e aponta instituições que ainda não estão na base.</li>
      <li>Os links com termos como “orientador de TCC”, “professor formador”, “professor regente”, “conteudista”, “tutor”, “mediador pedagógico”, “bolsa UAB”, “edital UAB”, “especialização EaD” e “seleção de cursistas” vão para a seção de achados não conferidos.</li>
      <li>Na conferência, o edital e as retificações são lidos; prazos, vagas, bolsa e requisitos são copiados do documento, e o registro passa à lista principal.</li>
      <li>Seleções encerradas vão para o arquivo; nada é apagado.</li></ol>
      <h2>Conferência em blocos</h2>
      <p>A conferência detalhada, instituição por instituição (unidades de EaD, PDFs no próprio domínio, sistemas de seleção, campi e faculdades, Diário Oficial), é feita uma vez por mês, no dia 2, em rodízio de quatro blocos, um por vez (cada região volta a ser conferida a cada quatro meses): 1) Nordeste; 2) Norte e Centro-Oeste; 3) Minas Gerais, Espírito Santo e Rio de Janeiro; 4) São Paulo e Sul. ${D.meta.bloco_conferido ? `Último bloco conferido: ${D.meta.bloco_conferido.bloco} (${esc(D.meta.bloco_conferido.nome)}), em ${fmt(D.meta.bloco_conferido.data)}; o próximo é o bloco ${D.meta.bloco_conferido.proximo}, previsto para ${(() => { const [y, m] = D.meta.bloco_conferido.data.split('-').map(Number); return fmt(`${m === 12 ? y + 1 : y}-${String(m === 12 ? 1 : m + 1).padStart(2, '0')}-02`); })()}. ` : ''}A varredura automática dos dias 1 e 15 continua lendo todas as instituições.</p>
      <h2>Como a busca se amplia sozinha</h2>
      <p>Novas instituições e novas páginas surgem com o tempo. Por isso o robô não depende de uma lista fixa: a cada rodada quinzenal incorpora as IES que aparecem na ABRUEM ou nos dados da CAPES/UAB e faltam na base, os domínios de instituições citados como link oficial em matérias de divulgação, e as páginas de EaD e editais que encontra navegando em cada site. Essas páginas passam a ser visitadas diretamente nas rodadas seguintes. O que foi acrescentado em cada rodada aparece na página <a href="#/fontes">Fontes</a>.</p>
      <h2>Situações</h2>
      <ul><li><b>Inscrições abertas</b>: a data de início já passou (ou a fonte atestou a abertura) e a data final não.</li>
      <li><b>Prazo a confirmar</b>: as inscrições ainda não começaram (aparece “abre em”), ou o cronograma não foi conferido.</li>
      <li><b>Encerrada</b>: a data final passou.</li></ul>
      <p>A situação é recalculada no seu navegador a cada visita, pela data de hoje.</p>
      <h2>O que o site não faz</h2>
      <div class="note-box"><p>Não deduz requisitos, valores, vagas ou prazos. Campo que não foi lido aparece como “${NV}”; quando o próprio edital omite a informação, o registro diz “não informado no edital”. Não declara cobertura nacional completa enquanto a lista de instituições não for efetivamente percorrida.</p></div>
      <h2>Escopo</h2>
      <p>Para docentes: orientação de TCC, professor formador ou regente, conteudista, tutor, mediador pedagógico e funções acadêmicas equivalentes em cursos EaD, com ou sem UAB/CAPES. Para estudantes: especialização, graduação e mestrado nas modalidades EaD ou semipresencial, em instituições públicas ou gratuitas; cursos presenciais ficam fora.</p>
      <h2>Histórico de rodadas</h2>
      <div class="tbl-wrap"><table><thead><tr><th>Data</th><th>Tipo</th><th>Instituições lidas</th><th>Inacessíveis</th><th>Achados (novos)</th><th>Observações</th></tr></thead><tbody>
      ${hist.map(h => `<tr><td>${fmt(h.data)}</td><td>${esc(h.tipo)}</td><td>${h.instituicoes_lidas ?? '—'}${h.instituicoes_percorridas ? ` de ${h.instituicoes_percorridas}` : ''}</td><td>${Array.isArray(h.inacessiveis) ? h.inacessiveis.length : '—'}</td><td>${h.candidatos ?? '—'}${h.candidatos_novos != null ? ` (${h.candidatos_novos})` : ''}</td><td>${esc(h.observacoes || '')}</td></tr>`).join('')}
      </tbody></table></div></div>`;
  }

  /* ---------- roteamento ---------- */
  function render() {
    const r = rota();
    document.querySelectorAll('[data-aud]').forEach(a => a.setAttribute('aria-current', a.dataset.aud === r.view ? 'page' : 'false'));
    document.querySelectorAll('[data-nav]').forEach(a => a.setAttribute('aria-current', a.dataset.nav === r.view ? 'page' : 'false'));
    $('.aud').hidden = !['docentes', 'estudantes'].includes(r.view);
    if (r.view === 'arquivo') vistaArquivo();
    else if (r.view === 'fontes') vistaFontes();
    else if (r.view === 'metodo') vistaMetodo();
    else vistaLista(r.view === 'estudantes' ? r : {view: 'docentes', sub: r.sub});
    const titulos = {docentes:'Para docentes', estudantes:'Para estudantes', arquivo:'Arquivo', fontes:'Fontes', metodo:'Como verificamos'};
    document.title = `${titulos[r.view] || 'Para docentes'} · Orienta EAD | Bolsas e TCC`;
  }

  let ultimaRota = '';
  window.addEventListener('hashchange', () => {
    const r = rota();
    const chave = r.view;
    if (chave !== ultimaRota) { limpar(); }
    ultimaRota = chave;
    render(); $('#conteudo').focus({preventScroll: true});
  });

  document.addEventListener('input', e => {
    if (e.target.id === 'q') { F.q = e.target.value; const pos = e.target.selectionStart; render(); const q = $('#q'); q.focus(); q.setSelectionRange(pos, pos); }
  });
  document.addEventListener('change', e => {
    const k = e.target.dataset.f; if (!k) return;
    F[k] = e.target.type === 'checkbox' ? e.target.checked : e.target.value;
    if (k === 'reg' && F.uf && regiao(F.uf) !== F.reg) F.uf = '';
    render(); const el = document.querySelector(`[data-f="${k}"]`); el && el.focus();
  });
  function alternarUF(uf) { F.uf = F.uf === uf ? '' : uf; F.reg = ''; render(); const p = document.querySelector(`path[data-uf="${uf}"]`); p && p.focus(); }
  document.addEventListener('click', e => {
    const p = e.target.closest('path[data-uf]'); if (p) return alternarUF(p.dataset.uf);
    const a = e.target.closest('[data-act]');
    if (a?.dataset.act === 'limpar') { limpar(); render(); }
    if (a?.dataset.act === 'todo-brasil') { F.uf = ''; render(); }
    const t = e.target.closest('.toggle'); if (t) { F.aberto = !F.aberto; render(); $('.toggle').focus(); }
    const arq = e.target.closest('[data-arq]'); if (arq) { abaArq = arq.dataset.arq; vistaArquivo(); }
  });
  document.addEventListener('keydown', e => {
    const p = e.target.closest && e.target.closest('path[data-uf]');
    if (p && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); alternarUF(p.dataset.uf); }
  });

  carregar().then(() => { ultimaRota = rota().view; render(); });
})();
