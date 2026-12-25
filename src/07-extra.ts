// ============================================================
// 07-extra.ts — Studio "versatile":
// - corsi di studio creati dall'utente (qualsiasi materia, esame, certificazione…)
// - registro errori (schede da rifare)
// - timer di studio (Pomodoro) e sessioni registrate
// - statistiche per materia
// - esami con conto alla rovescia
// ============================================================

interface Sessione extends Rec { type: 'sessione'; data: string; inizio: string; minuti: number; m?: string; k?: string; schedaId?: string; titolo?: string; sessioneOra?: string;
  /** 23/12: il dispositivo del timer. */ dev?: string;
  /** Minuti di una lezione corretti a mano (uno per lezione e giorno): chiave della lezione, secondi nel registro in quel momento, di cui col timer. */ lz?: [string, number, number]; }
interface Esame extends Rec { type: 'esame'; nome: string; data: string; ora?: string; materie?: string[]; nota?: string; }

function sogliaErrori(): number { const v = (imp() as any).sogliaErrori; return typeof v === 'number' ? v : 70; }
/** Una scheda è "da rifare" se segnata a mano o se il punteggio è sotto la soglia. */
function daRifare(id: string): boolean {
  const p = Studio.prog(id);
  return !!p && (!!p.daRifare || (p.punteggio != null && p.punteggio < sogliaErrori()));
}
/** Tutte le schede (di tutti i corsi) con il loro contesto. */
function tutteLeSchede(): { pk: PkStep; mat: MateriaS; sub: SottoS; mi: MicroS; s: SchedaS }[] {
  const out: { pk: PkStep; mat: MateriaS; sub: SottoS; mi: MicroS; s: SchedaS }[] = [];
  for (const pk of Studio.pkStep()) for (const mat of pk.materie) for (const sub of mat.sottostep) for (const mi of sub.microstep) for (const s of mi.schede) out.push({ pk, mat, sub, mi, s });
  return out;
}

// ---------- Registro errori ----------
/** 19/12 (Studio a 3 viste): «Da rifare» sta in fondo a Ripassa (prima Studio › Progressi › Errori). Le domande sbagliate e quelle
 *  dell'AI si piegano quando non c'è niente da fare; aperte o chiuse restano come le hai lasciate. */
const piegheErrori = new Map<string, boolean>();
function vistaErrori(): HTMLElement {
  const lista = tutteLeSchede().filter(x => daRifare(x.s.id));
  const perMat = new Map<string, typeof lista>();
  for (const x of lista) { const m = materiaUnica(x.mat.m); if (!perMat.has(m)) perMat.set(m, []); perMat.get(m)!.push(x); }
  // U-169: la soglia si cambia in un posto solo (Altro › Studio e AI); qui si legge e si raggiunge con un tocco
  const soglia = h('button.btn-testo', { type: 'button', onclick: () => { UI.altroSez = 'studio'; vai('altro'); } }, sogliaErrori() + '% · Cambia');
  const piega = (k: string, titolo: string, apri: boolean, sez: HTMLElement) => {
    sez.querySelector(':scope > h2.card-titolo')?.remove();
    const d = h('details.og-piega.dr-piega', { open: piegheErrori.get(k) ?? apri, ontoggle: () => piegheErrori.set(k, d.open) },
      h('summary', null, h('span', null, titolo), icona('dx', 18)), sez) as HTMLDetailsElement;
    return d;
  };
  const nA = Domande.aperte().length, nP = AIGen.proposte().length, nuova = studioNuovo();
  // 22/12: entrando in Studio, le righe fuori schermo si impaginano dopo il primo fotogramma (.dr-prima). Solo per quello: con altezze
  // stimate che restano, ai ridisegni la lista salta (v0.80.2, test/scorrimento_ridisegno.py); i ridisegni non la usano mai
  const el = h('div.vista-errori' + (document.querySelector('main')?.dataset.scheda === UI.scheda ? '' : '.dr-prima'), { 'data-sez': 'errori' },
    nuova && !lista.length ? null : h('section.card', null, h('h2.card-titolo', null, lista.length ? 'Da rifare · ' + lista.length : 'Da rifare'),
      riga('Soglia «da rifare»', soglia),
      lista.length ? null : h('div.tenue.piccolo', null, 'Nessuna scheda da rifare. Qui arrivano le schede sotto la soglia o segnate a mano; escono quando le rifai.')),
    Array.from(perMat.entries()).map(([m, xs]) => h('section.card', null,
      h('h2.card-titolo', { style: { '--c': coloreMateria(m) } }, formaMateria(m) + ' ' + nomeMateria(m) + ' · ' + xs.length),
      xs.sort((a, b) => (Studio.prog(a.s.id)!.punteggio ?? 101) - (Studio.prog(b.s.id)!.punteggio ?? 101)).map(x => {
        const p = Studio.prog(x.s.id)!;
        return h('button.voce-lista', { onclick: () => apriScheda(x.pk, x.mat.m, x.mi.n, x.s) },
          h('span.barra', { style: { background: coloreMateria(m) } }),
          h('span.voce-corpo', null, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, x.mi.n + ' · ' + x.s.titolo),
            h('span.voce-sotto', { style: { whiteSpace: 'normal' } }, (p.punteggio != null ? p.punteggio + '%' : 'segnata a mano') + (p.data ? ' · ' + fmt(daYmd(p.data), { day: 'numeric', month: 'short' }) : '') + (p.nota ? ' · ' + p.nota.slice(0, 60) : ''))));
      }))),
    piega('domande', nA ? 'Domande sbagliate · ' + nA + ' da rivedere' : 'Domande sbagliate', nA > 0, sezioneDomande()),
    nuova ? null : piega('ai', nP ? 'Domande nuove dall\'AI · ' + nP + ' da approvare' : 'Domande nuove dall\'AI', nP > 0, AIGen.sezione()));
  if (el.matches('.dr-prima')) requestAnimationFrame(() => requestAnimationFrame(() => el.classList.remove('dr-prima')));
  return el;
}

// ---------- Timer di studio (Pomodoro) ----------
interface StatoTimer { inizio: number; durata: number; fase: 'studio' | 'pausa'; pausaDa?: number; m?: string; k?: string; schedaId?: string; titolo?: string; sessioneOra?: string;
  /** 18/12 (richiamo a fine lezione, allineamento 1): minuti prima della fine in cui avvisare «ora il richiamo»; `detto` dopo l'avviso. */ richiamo?: number; detto?: boolean; }
const Timer = (() => {
  const CH = 'imc-timer';
  let tick = 0;
  const leggi = (): StatoTimer | null => { try { return JSON.parse(localStorage.getItem(CH) || 'null'); } catch (_) { return null; } };
  const scrivi = (t: StatoTimer | null) => { try { if (t) localStorage.setItem(CH, JSON.stringify(t)); else localStorage.removeItem(CH); } catch (_) { /* niente */ } };
  // D19 (allineamento B): un solo valore per blocco e pausa, quello del profilo di studio (prima 25+5 a parte, in Altro › Studio)
  const durate = () => { const p = PianiAI.profiloSalvato() || Pianificatore.normalizzaProfilo({});
    return { studio: Math.min(50, p.bloccoMin), pausa: Pianificatore.applicaGuardRailBiologici(1, p).pausaMin }; };
  function trascorsi(t: StatoTimer): number { return ((t.pausaDa || Date.now()) - t.inizio) / 1000; }
  function restano(t: StatoTimer): number { return Math.max(0, t.durata * 60 - trascorsi(t)); }
  function registra(t: StatoTimer, minuti: number): void {
    if (t.fase !== 'studio' || minuti < 1) return;
    const i = new Date(t.inizio), base = { type: 'sessione', updatedAt: 0, data: ymd(i), inizio: dtStr(i), dev: Privacy.idDispositivo(), ...(t.sessioneOra ? { sessioneOra: t.sessioneOra } : {}) };
    const uno = () => Stato.salva({ id: 'ses-' + uid(), ...base, minuti: Math.round(minuti), m: t.m, k: t.k, schedaId: t.schedaId, titolo: t.titolo } as Sessione);
    // U-027 C1: con «Studia ora» i minuti vanno alle voci (SessioneStudio.quote, nel motore); motore assente → come prima
    if (t.sessioneOra) { const ora = t.pausaDa || Date.now(); void caricaMotoreStudio().then(() => { const q = SessioneStudio.quote(t.sessioneOra!, minuti, ora);
      if (q) for (const x of q) Stato.salva({ id: 'ses-' + uid(), ...base, ...x } as Sessione); else uno(); }, uno); }
    else uno();
    if (/~/.test(t.k || '') && !t.sessioneOra) void PianiAI.adatta(A => A.dopoTimer(t.k!, Math.round(minuti)));   // 03/12: minuti reali → piano
  }
  function avvia(o: { m?: string; k?: string; schedaId?: string; titolo?: string; durata?: number; sessioneOra?: string; richiamo?: number }): void {
    const t = leggi(); if (t) registra(t, trascorsi(t) / 60);
    const durata = o.durata || durate().studio;   // v0.15: durata scelta da «Studia ora»; l'avviso dice quella vera, non quella del profilo
    scrivi({ inizio: Date.now(), fase: 'studio', ...o, durata });
    avviso('▶ Timer avviato: ' + durata + ' minuti' + (o.titolo ? ' · ' + o.titolo : ''));
    aggiorna(); disegna();
  }
  function pausaRiprendi(): void {
    const t = leggi(); if (!t) return;
    if (t.pausaDa) { t.inizio += Date.now() - t.pausaDa; delete t.pausaDa; } else t.pausaDa = Date.now();
    scrivi(t); aggiorna();
    if(t.sessioneOra)conMotoreStudio(()=>{void StudiaOra.daTimer(t.sessioneOra!,!!t.pausaDa,t.fase);});
  }
  function avviaPausa(id:string,minuti:number):void {
    const t=leggi();if(t)registra(t,trascorsi(t)/60);
    scrivi({inizio:Date.now(),fase:'pausa',durata:minuti,sessioneOra:id,titolo:'Pausa programmata'});aggiorna();disegna();
  }
  const inPausa=()=>{const t=leggi();return !!t && (!!t.pausaDa || t.fase==='pausa');};
  function impostaPausa(pausa: boolean, id: string): void {
    const t=leggi();if(t?.sessioneOra!==id || inPausa()===pausa)return;
    if(!pausa && t.fase==='pausa'){avvia({titolo:t.titolo,m:t.m,k:t.k,sessioneOra:id,durata:durate().studio});return;}
    pausaRiprendi();
  }
  function riduciSessione(id: string, minuti: number): void {const t=leggi();if(t?.sessioneOra===id && t.fase==='studio'){t.durata=trascorsi(t)/60+minuti;scrivi(t);aggiorna();}}
  function fermaSessione(id: string): void {if(leggi()?.sessioneOra===id)ferma();}
  function ferma(): void {
    const t = leggi(); if (!t) return;
    registra(t, trascorsi(t) / 60);
    scrivi(null); aggiorna(); disegna();
  }
  /** Controlla la scadenza (anche dopo che l'app è stata in background) e aggiorna la barra. */
  function aggiorna(): void {
    const t = leggi(); let bar = document.getElementById('timer-barra');
    if (!t) { if (bar) bar.remove(); clearInterval(tick); tick = 0; return; }   // U-157 (R2): senza timer niente intervallo al secondo
    if (!tick) tick = window.setInterval(aggiorna, 1000);
    if (t.fase === 'studio' && t.richiamo && !t.detto && !t.pausaDa && restano(t) > 0 && restano(t) <= t.richiamo * 60) {   // allineamento 1: una volta sola
      try { navigator.vibrate && navigator.vibrate([120, 80, 120]); } catch (_) { /* niente */ }
      avviso('🧠 Ultimi ' + t.richiamo + ' minuti: chiudi il libro e fai il richiamo.', 12000, undefined, [{ testo: 'Richiamo', fn: () => apriRichiamo(t.k) }]); scrivi({ ...t, detto: true });
    }
    if (!t.pausaDa && restano(t) <= 0) {
      if (t.fase === 'studio') {
        registra(t, t.durata);   // U-139: nell'avviso sotto i minuti sono interi (dopo «Riduci» la durata è frazionaria)
        try { navigator.vibrate && navigator.vibrate([200, 100, 200]); } catch (_) { /* niente */ }
        avviso('⏰ Fine sessione: ' + Math.round(t.durata) + ' minuti di studio registrati. Pausa di ' + durate().pausa + ' minuti.', 0);   // fisso (19/12): la fine arriva anche quando non guardi lo schermo
        scrivi({ ...t, inizio: t.inizio + t.durata * 60000, durata: durate().pausa, fase: 'pausa' });
        if(t.sessioneOra)conMotoreStudio(()=>{void StudiaOra.daTimer(t.sessioneOra!,true);});
        Stato.notifica();
      } else {
        avviso('⏰ Pausa finita: tocca ▶ per un\'altra sessione.', 12000);
        if(t.sessioneOra)conMotoreStudio(()=>{void StudiaOra.finePausaTimer(t.sessioneOra!);});
        scrivi(null); if (bar) bar.remove(); return;
      }
      return aggiorna();
    }
    const r = Math.ceil(restano(t)), testo = (t.fase === 'pausa' ? '☕ Pausa ' : '📚 ') + pad2(Math.floor(r / 60)) + ':' + pad2(r % 60) + (t.titolo && t.fase === 'studio' ? ' · ' + t.titolo : '');
    if (!bar) {
      bar = h('div', { id: 'timer-barra' },
        h('span.timer-testo'),
        h('button.timer-btn', { 'aria-label': 'Pausa o riprendi', onclick: pausaRiprendi }, ''),
        h('button.timer-btn', { 'aria-label': 'Ferma', onclick: () => chiedi('Fermare il timer?', [{ testo: 'Ferma e registra', valore: 'si' }]).then(s => { if (s) ferma(); }) }, '■'));
      document.body.appendChild(bar);
    }
    bar.style.setProperty('--c', t.m ? coloreMateria(t.m) : 'var(--accento)');
    (bar.querySelector('.timer-testo') as HTMLElement).textContent = testo;
    (bar.querySelectorAll('.timer-btn')[0] as HTMLElement).textContent = t.pausaDa ? '▶' : '❚❚';
  }
  function parti(): void {
    clearInterval(tick); tick = 0; aggiorna();   // l'intervallo parte da aggiorna() solo se c'è un timer
    addEventListener('storage', e => { if (e.key === CH) aggiorna(); });   // timer avviato o fermato in un'altra scheda
  }
  return { avvia, ferma, aggiorna, parti, attivo: () => !!leggi(), durate, inPausa, impostaPausa, riduciSessione, fermaSessione, avviaPausa };
})();

/** Minuti di una lezione corretti a mano; prima del 23/12 si riconoscono così: la voce, ma né materia né dispositivo. */
const eCorrezione = (s: Sessione) => !!s.lz || !!s.k && !s.m && !s.sessioneOra && !s.dev;
/** La voce senza il numero del ricalcolo («…~L1.r3» → «…~L1»). */
const voceBase = (k: string) => k.replace(/\.r\d+$/, '');
/** La lezione nel registro d'uso: libro e id (24/12: con le sole pagine, due lezioni sulle stesse pagine sommavano i minuti sotto una sola). Il registro tiene 80 caratteri: l'id resta intero. */
const chiaveLezione = (l: { id: string; fileId: string }) => String(l.fileId ?? '').slice(0, Math.max(0, 79 - l.id.length)) + ':' + l.id;   // una lezione salvata rovinata non ferma Studio e Progressi (forma_dati)
type LezioneK = Rec & { fileId: string; pagine?: number[]; materia?: string; piano?: string };
/** La chiave di prima del 24/12: libro, prima e ultima pagina. */
const chiavePagine = (l: LezioneK) => l.pagine?.length ? l.fileId + ':' + l.pagine[0] + '-' + l.pagine[l.pagine.length - 1] : '';
/** Riporta una chiave di prima alla sua lezione, se è una sola; con due lezioni possibili resta com'è: non si sa di chi erano i minuti. */
function chiaviLezione(): (k: string) => string {
  const m = new Map<string, string>(); for (const l of Stato.tutti<LezioneK>('lezione')) { const k = chiavePagine(l); if (k) m.set(k, m.has(k) ? k : chiaveLezione(l)); }
  return k => m.get(k) || k;
}
/** Le correzioni a mano: `prendi` dà quella della lezione in quel giorno (l'ultima; quelle di prima del 23/12 si trovano dalla voce) e la toglie da `resto`. */
function correzioni(): { prendi(g: string, lez: string, voce?: string): Sessione | undefined; resto(): Sessione[] } {
  const m = new Map<string, Sessione>(), di = chiaviLezione();
  for (const s of Stato.tutti<Sessione>('sessione')) if (eCorrezione(s)) { const c = s.data + '|' + (s.lz ? di(String(s.lz[0])) : voceBase(s.k!)), p = m.get(c); if (!p || p.inizio < s.inizio) m.set(c, s); }
  return { resto: () => [...m.values()], prendi: (g, lez, voce) => {
    const x = g + '|' + lez, y = g + '|' + voceBase(voce || ''), a = m.get(x), b = m.get(y); m.delete(x); m.delete(y); return a && b ? a.inizio < b.inizio ? b : a : a || b; } };
}
/** Le lezioni con Wind nel registro d'uso: giorno → chiave della lezione → [secondi, di cui mentre andava il timer], tutti i dispositivi insieme.
 *  Il registro conta da sé il timer del suo dispositivo; quello di un altro (o delle righe e sessioni di prima) si stima dagli orari. */
function lezioniStudiate(soloG?: string): Map<string, Map<string, [number, number]>> {
  const out = new Map<string, Map<string, [number, number]>>(), ses = new Map<string, [number, number, string?][]>(), di = chiaviLezione();
  for (const s of Stato.tutti<Sessione>('sessione')) { const o = /(\d\d):(\d\d)/.exec(s.inizio || ''); if (!o || eCorrezione(s) || soloG && s.data !== soloG) continue;
    const da = +o[1] * 60 + +o[2], x = ses.get(s.data) || []; x.push([da, da + (+s.minuti || 0), s.dev]); ses.set(s.data, x); }
  for (const r of Stato.tutti<Rec & { g: string; dev?: string; sett?: 1; l?: [string, string, number, number, number, number?][] }>('uso')) if (!r.sett && (!soloG || r.g === soloG)) for (const [s, k0, da, sec, , timer] of r.l || []) {
    if (s !== 'lz' || typeof k0 !== 'string') continue; const k = di(k0);
    const fuori = (ses.get(r.g) || []).reduce((t, [x, y, dev]) => t + (timer != null && dev === r.dev ? 0 : Math.max(0, Math.min(da + sec / 60, y) - Math.max(da, x))), 0);
    const g = out.get(r.g) || new Map<string, [number, number]>(), v = g.get(k) || [0, 0]; v[0] += sec; v[1] += Math.min(sec, (timer || 0) + fuori * 60); g.set(k, v); out.set(r.g, g);
  }
  return out;
}
/** Per il ritmo del piano (AdattaPiano): minuti per chiave di voce, timer + (R4, 16/12) lezione aperta dalla voce (Uso.perVoce, registro d'uso), o il numero corretto a mano più quello che si
 *  fa dopo. 23/12: dalla lezione si toglie solo il tempo che il timer ha già dato a QUESTA voce; prima un timer nello stesso giorno la faceva saltare tutta. */
function minutiPerVoce(salta?: (k: string, g: string) => boolean): Map<string, number> {
  const m = new Map<string, number>(), timer = new Map<string, number>(), cor = correzioni(), piu = (x: Map<string, number>, k: string, n: number) => x.set(k, (x.get(k) || 0) + n);
  for (const s of Stato.tutti<Sessione>('sessione')) if (s.k && !eCorrezione(s) && !salta?.(s.k, s.data)) { piu(m, s.k, +s.minuti || 0); piu(timer, voceBase(s.k) + '|' + s.data, +s.minuti || 0); }
  if (typeof Uso !== 'undefined') Uso.perVoce((k, g, lez, sec, tim) => { const c = cor.prendi(g, lez, k); if (salta?.(k, g)) return 0;
    return Math.max(0, (c ? c.minuti + Math.max(0, sec - (c.lz ? c.lz[1] : sec)) / 60 : sec / 60) - Math.min(tim / 60, timer.get(voceBase(k) + '|' + g) || 0)); }).forEach((x, k) => piu(m, k, x));
  for (const s of cor.resto()) if (!salta?.(s.k!, s.data)) piu(m, s.k!, s.minuti);
  return m;
}
/** 23/12: quando è stata vista ogni parte di una lezione (ms, 0 = mai). Il dato è `vista`, che cresce soltanto; una parte con una risposta è vista.
 *  Lezioni di prima, senza il campo: le parti scritte prima di quella in corso, tutte se è arrivata in fondo e nessuna manca. */
function partiViste(z: LezioneRec): number[] {
  const l = z.schermate, i = z.pos || 0, fine = i && i === l.length - 1 && l.every(s => s.testo);
  return l.map((s, j) => s.vista || (s.domande?.some(d => d.esiti?.length) || s.vista == null && s.testo && (j < i || fine) ? z.updatedAt : 0));
}
/** Il tempo di studio, unica fonte (B-4, 23/12): sessioni del timer + lezioni con Wind. Gli stessi minuti valgono una volta: dalla lezione si toglie
 *  il tempo in cui andava il timer. Lezione corretta a mano (AdattaPiano.dopoTimer): vale il numero scritto, più quello che si fa dopo. */
interface TempoG { data: string; m?: string; minuti: number; }
let tempoVer = -1, tempoFatto: TempoG[] = [];
function tempoStudiato(): TempoG[] {
  if (tempoVer === Stato.ver) return tempoFatto;
  const lz = new Map<string, { m?: string; piano?: string }>(), diVoce = new Map<string, string | undefined>(), corrette = correzioni(), out: TempoG[] = [];
  for (const l of Stato.tutti<LezioneK>('lezione')) if (l.pagine?.length) {
    for (const k of [chiavePagine(l), chiaveLezione(l)]) lz.set(k, { m: l.materia, piano: l.piano }); if (l.piano) diVoce.set(voceBase(l.piano), l.materia); }
  const materia = (k: string) => lz.get(k)?.m || Stato.prendi<Rec & { materia?: string }>(k.slice(0, k.lastIndexOf(':')))?.materia;
  for (const s of Stato.tutti<Sessione>('sessione')) if (!eCorrezione(s)) out.push({ data: s.data, m: s.m || (s.k ? diVoce.get(voceBase(s.k)) : undefined), minuti: +s.minuti || 0 });
  lezioniStudiate().forEach((x, g) => x.forEach(([sec, tim], k) => {
    const c = corrette.prendi(g, k, lz.get(k)?.piano), [, s0, t0] = c ? c.lz || ['', sec, tim] : ['', 0, 0];
    const minuti = Math.round((c ? Math.max(0, c.minuti - t0 / 60) : 0) + Math.max(0, sec - s0) / 60 - Math.max(0, tim - t0) / 60);
    if (minuti > 0) out.push({ data: g, m: materia(k), minuti });
  }));
  // registro svuotato o riassunto: resta il numero scritto, meno il tempo che era già nel timer
  corrette.resto().forEach(s => { const minuti = Math.round(s.minuti - (s.lz ? s.lz[2] / 60 : 0)); if (minuti > 0) out.push({ data: s.data, m: s.lz ? materia(String(s.lz[0])) : diVoce.get(voceBase(s.k!)), minuti }); });
  tempoVer = Stato.ver; return tempoFatto = out;
}
function minutiStudio(da: Date, a: Date, m?: string): number {
  const x = ymd(da), y = ymd(a), u = m && materiaUnica(m);
  return tempoStudiato().filter(s => s.data >= x && s.data <= y && (!u || !!s.m && materiaUnica(s.m) === u)).reduce((t, s) => t + s.minuti, 0);
}
function durata(min: number): string { return min >= 60 ? Math.floor(min / 60) + ' h ' + (min % 60 ? pad2(min % 60) + ' min' : '') : min + ' min'; }

// ---------- Statistiche ----------
/** Blocco 7: guscio della vista «Padronanza per concetto»; il contenuto (PadronanzaUI) sta nel chunk e si carica solo se c'è almeno un record 'con:'. */
function sezionePadronanza(): HTMLElement {
  const el = h('section.card.pad-sezione', { 'aria-live': 'polite' });
  const ci = Stato.tutti<Memoria>('memoria').some(m => !m.deleted && String(m.er || '').startsWith('con:'));
  if (!ci) { el.append(h('h2.card-titolo', null, '🧩 Padronanza per concetto'), h('p.tenue.piccolo', null, 'Nessun concetto verificato: fai il quiz di una scheda della banca. Lettura e appunti non contano.')); return el; }
  el.append(h('h2.card-titolo', null, '🧩 Padronanza per concetto'), scheletro('Carico la padronanza per concetto'));   // 14/12: scheletro fermo
  caricaMotoreStudio().then(() => { if (el.isConnected || el.parentNode) { PadronanzaUI.riempi(el); arrivato(el); } },
    (e: Error) => { svuota(el); el.append(h('h2.card-titolo', null, '🧩 Padronanza per concetto'), h('p.tenue.piccolo', null, '⚠️ Non disponibile: ' + (e && e.message))); });
  return el;
}
/** 09/12 (peso di app.js): «Punti deboli» sta nel chunk progressi.js (19/12: tolta «Sotto-step più deboli»). La prima volta un segnaposto e,
 *  caricato il chunk, un ridisegno: le schede arrivano nel disegno normale (il pilota di Progressi le piega come prima). */
let debInArrivo = false;   // 14/12: dopo lo scheletro le schede arrivano in dissolvenza, una volta
function deboli(): (HTMLElement | null)[] {
  if (typeof puntiDeboli !== 'undefined') { const r = [sezionePuntiDeboli()]; if (debInArrivo) { debInArrivo = false; r.forEach(arrivato); } return r; }
  debInArrivo = true;
  caricaChunk('progressi.js', () => typeof puntiDeboli !== 'undefined').then(disegnaDaDati, e => console.warn('progressi.js', e));
  return [scheletro('Carico i punti deboli', 2)];
}
/** Il tempo di studio (timer e lezioni): oggi, 7 e 30 giorni, e il grafico degli ultimi 14 giorni per materia. Anche in Progressi › Memoria (D2, 22/12). */
function sezioneTempo(titolo = 'Tempo di studio'): HTMLElement {
  const g = oggi();
  // ultimi 14 giorni: minuti per giorno, divisi per materia
  const giorni = Array.from({ length: 14 }, (_, i) => piuGiorni(g, i - 13));
  const ses = tempoStudiato();
  const perGiorno = giorni.map(d => { const k = ymd(d), o: Record<string, number> = {}; for (const s of ses) if (s.data === k) { const m = s.m ? materiaUnica(s.m) : '?'; o[m] = (o[m] || 0) + s.minuti; } return o; });
  // C6 (22/12): nella nuova sezione i minuti dei 7 giorni di ogni materia stanno qui (da spenta sono scritti in ogni materia); dicono anche di chi è il colore
  const sette: Record<string, number> = {}; if (studioNuovo()) for (const o of perGiorno.slice(-7)) for (const m in o) sette[m] = (sette[m] || 0) + o[m];
  const max = Math.max(30, ...perGiorno.map(o => Object.values(o).reduce((a, b) => a + b, 0)));
  return h('section.card', null, h('h2.card-titolo', null, titolo),
      h('div.numeri', null, numero(durata(minutiStudio(g, g)), 'oggi'), numero(durata(minutiStudio(piuGiorni(g, -6), g)), 'ultimi 7 giorni'), numero(durata(minutiStudio(piuGiorni(g, -29), g)), 'ultimi 30')),
      h('div.grafico', { role: 'img', 'aria-label': 'Minuti di studio negli ultimi 14 giorni' }, perGiorno.map((o, i) => h('div.colonna', { title: dataBreve(giorni[i]) + ': ' + durata(Object.values(o).reduce((a, b) => a + b, 0)) },
        h('div.pila', null, Object.entries(o).map(([m, v]) => h('div', { style: { height: (v / max) * 100 + '%', background: m === '?' ? 'var(--tenue)' : coloreMateria(m) } }))),
        h('span', null, String(giorni[i].getDate()))))),
      Object.entries(sette).sort((a, b) => b[1] - a[1]).map(([m, v]) => h('div.sn-sette', null, h('i.sn-punto', { 'aria-hidden': 'true', style: { background: m === '?' ? 'var(--tenue)' : coloreMateria(m) } }), h('span', null, m === '?' ? 'Senza materia' : nomeMateria(m)), h('span.tenue', null, durata(v) + ' in 7 giorni'))),
      h('div.tenue.piccolo', null, ses.length ? 'Timer e lezioni con Wind, contati una volta.' : 'Usa il timer (▶) o fai una lezione con Wind: il tempo si registra qui.'));
}
function vistaStatistiche(): HTMLElement {
  const g = oggi(), schede = tutteLeSchede();
  // 19/12 (Fase 1 punto 7): anche le materie che hanno solo elementi da ricordare (es. le domande dei piani AI, senza schede)
  const codici = Array.from(new Set([...schede.map(x => x.mat.m), ...Studio.pkStep().flatMap(p => p.materie.map(m => m.m)), ...tempoStudiato().map(s => s.m || '').filter(Boolean), ...Ripassi.materieConRicordo()].map(materiaUnica)));
  const ritardo = Studio.inRitardo();
  const righe = codici.map(m => {
    const mie = schede.filter(x => materiaUnica(x.mat.m) === m), fatte = mie.filter(x => Studio.fatta(x.s.id));
    // 19/12 (Fase 1 punto 7, decisione 3): «media punteggi» sostituita da «ricordi oggi» (il punteggio al quiz è un istante, la R la sua evoluzione)
    return { m, tot: mie.length, P: mie.filter(x => x.s.tipo === 'P').length, Pf: fatte.filter(x => x.s.tipo === 'P').length, fatte: fatte.length,
      ric: Ripassi.ricordoMateria(m, ymd(g)), err: mie.filter(x => daRifare(x.s.id)).length,
      min7: minutiStudio(piuGiorni(g, -6), g, m), rit: ritardo.filter(v => materiaUnica(materiaDi(v.k)) === m).length };
  });
  // 19/12: tolta la riga «Materia più indietro», doppione di «In ritardo di N step» e dei ritardi scritti in ogni materia
  return h('div', { style: { display: 'flex', flexDirection: 'column', gap: '10px' } },
    sezioneTempo(),
    sezionePadronanza(),
    ...deboli(),
    sezioneSonno(),
    indicatoreStudio(),   // 19/12: dalla vecchia vista Schede (in ritardo / in pari, «Quali», «Ripianifica»)
    righe.map((r, i) => h('section.card', i ? null : { 'data-sez': 'schede' }, h('h2.card-titolo', { style: { '--c': coloreMateria(r.m) } }, formaMateria(r.m) + ' ' + nomeMateria(r.m)),
      ...r.tot || r.ric ? [h('div.numeri', null, numero(r.Pf + '/' + r.P, 'prioritarie'), numero(r.fatte + '/' + r.tot, 'schede fatte'), numeroRicordo(r.ric)),
        barra(r.fatte, r.tot, coloreMateria(r.m))] : [senzaDati()],
      h('div.tenue.piccolo', null, durata(r.min7) + ' negli ultimi 7 giorni' + (r.tot || r.ric ? ' · ' + r.err + ' da rifare' : '') + (r.rit ? ' · ' + r.rit + ' step in ritardo' : '')),
      rigaRicordo(r.m, r.ric, ymd(g)),
      argomentiMateria(r.m))));
}
/** 19/12 (Fase 1 punto 7): «ricordi oggi» = media delle probabilità di ricordo FSRS degli elementi della materia (Ripassi.ricordoMateria).
 *  21/12: a fasce (alto, medio, basso) e non in %: i pesi FSRS sono quelli medi, non tarati sull'utente (SCOUT 18 n. 3). */
function numeroRicordo(ric: { r: number } | null): HTMLElement {
  const el = numero(ric ? Fsrs.fascia(ric.r) : '—', 'ricordo oggi')   // 21/12: «ricordo», al singolare, sotto la fascia;
  if (ric) el.style.color = coloreRicordo(ric.r);
  el.title = ric ? 'Stima FSRS a fasce, con i pesi medi (non ancora tarati su di te): quanto ricordi oggi ciò che hai già ripassato' : 'Nessun elemento ripassato almeno una volta';
  return el;
}
/** Previsione al giorno dell'esame della materia, senza ripassi nel mezzo (rende visibile l'oblio, Kornell & Bjork 2009),
 *  e l'azione: «N a rischio · Ripassa» porta a Studio › Ripassa. Solo esami che nominano la materia. */
function rigaRicordo(m: string, ric: { aRischio: number } | null, g: string): HTMLElement | null {
  if (!ric) return null;
  const es = esamiNoti().filter(e => e.data > g && (e.materie || []).some(x => stessaMateria(x, m))).sort((a, b) => a.data < b.data ? -1 : 1)[0];
  const pr = es ? Ripassi.ricordoMateria(m, es.data) : null;
  if (!pr && !ric.aRischio) return null;
  return h('div.ricordo-materia', null,
    // 21/12: su una riga a 360 px; «a rischio» lo dice il pulsante sotto
    pr ? h('span.tenue.piccolo', null, 'All’esame (' + es!.data.slice(8, 10) + '/' + es!.data.slice(5, 7) + ') senza ripassi: ' + Fsrs.fascia(pr.r)) : null,
    ric.aRischio ? h('button.btn-testo.ricordo-rischio', { onclick: () => vaiStudio('carte') }, ric.aRischio + ' a rischio · Ripassa', icona('dx', 16)) : null);
}
/** 19/12 (Studio a 3 viste): gli argomenti di una materia, da tutti i corsi a schede (prima Studio › Altro › Schede, un corso alla volta).
 *  Un tocco apre l'argomento come prima; nei corsi tuoi anche «Modifica corso» e «+ Aggiungi argomento». */
const argomentiAperti = new Set<string>();
function argomentiMateria(m: string): HTMLElement | null {
  const u = materiaUnica(m), mia = (x: MateriaS) => materiaUnica(x.m) === u, pks = Studio.pkStep().filter(pk => pk.materie.some(mia));
  const subs = pks.flatMap(pk => pk.materie.filter(mia).flatMap(mat => mat.sottostep));
  const propri = pks.filter(pk => pk.proprio);
  if (!subs.length && !propri.length) return null;
  const N = Studio.numeri(subs.flatMap(Studio.schedeDi));
  const d = h('details.st-argomenti', { open: argomentiAperti.has(m) || !subs.length,   // un corso nuovo senza argomenti mostra subito «+ Aggiungi argomento»
    ontoggle: () => { d.open ? argomentiAperti.add(m) : argomentiAperti.delete(m); } },
    // U-083 → 19/12: il totale «pag. schede fatte» (unione delle pagine delle schede fatte) stava nella card dello step, ora per materia
    // 19/12: su due righe (il numero degli argomenti, sotto le pagine): su una riga sola stava a 3 px dal bordo a 360 px e in CI andava a capo
    h('summary', null, h('span.st-arg-testo', null, subs.length ? plurale(subs.length, 'argomento', 'argomenti') : 'Argomenti',
      subs.length ? h('span.st-arg-pag', null, N.pagFatte.size + '/' + N.pagT.size + ' pag. schede fatte') : null), icona('giu', 16)),
    subs.map(s => { const n = Studio.numeri(Studio.schedeDi(s)); return h('button.voce-lista.sotto', { onclick: () => { UI.studioSub = s.k; disegna(); } },
      h('span.voce-corpo', null,
        h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, s.n + ' · ' + s.titolo, chipRicordo(s.k)),
        h('span.voce-sotto', null, n.Pf + '/' + n.P + ' prioritarie · ' + n.Rf + '/' + n.R + ' raffinamento · ' + pagine(n)),
        s.posizione ? h('span.voce-sotto', null, s.posizione) : null, barra(n.Pf, n.P, coloreMateria(m))), icona('dx', 18)); }),
    propri.map(pk => h('div.bottoni', null, ImportaDrive.importati(pk) ? h('button.btn.neutro', { onclick: () => eliminaCorso(pk) }, 'Elimina «' + pk.titolo + '»')   // 22/12: esiste solo in lettura, nome e materie non si salverebbero
      : [h('button.btn.neutro', { onclick: () => editorCorso(pk) }, 'Modifica corso'), h('button.btn.neutro', { onclick: () => editorSottostep(pk) }, '+ Aggiungi argomento')]))) as HTMLDetailsElement;
  return d;
}


// ---------- Esami ----------
function giorniA(data: string): number { return Math.round((daYmd(data).getTime() - oggi().getTime()) / 86400000); }
/** 19/12 (Studio a 3 viste): in cima a Progressi, una sola card con il conto alla rovescia, le simulazioni e «Aggiungi esame».
 *  Gli esami passati si piegano. */
function vistaEsami(): HTMLElement {
  const voce = (e: Esame) => { const d = giorniA(e.data); return lungo(h('button.voce-lista' + (d < 0 ? '.passato' : ''), { onclick: () => editorEsame(e) },
    h('span.esame-giorni', null, d >= 0 ? String(d) : icona('spunta', 18), h('small', null, d >= 0 ? (d === 1 ? 'giorno' : 'giorni') : '')),
    h('span.voce-corpo', null, h('span.voce-titolo', null, e.nome), h('span.voce-sotto', null, dataLunga(daYmd(e.data)) + (e.ora ? ' · ' + e.ora : '') + (e.materie && e.materie.length ? ' · ' + e.materie.map(nomeMateria).join(', ') : '')))), () => MenuLungo.esame(e, false), e.nome); };
  const tutti = esamiTutti(), passati = tutti.filter(e => giorniA(e.data) < 0).sort((a, b) => b.data < a.data ? -1 : 1);
  // 24/12 (N24): anche gli esami dei soli piani, come fra i passati, in Oggi e in Preparazione. La data si cambia nel piano, quindi il tocco apre quello
  const futuri = tutti.filter(e => giorniA(e.data) >= 0 && (e.rec || e.pianoId && !Studio.nascosto(e.pianoId))).sort((a, b) => a.data < b.data ? -1 : 1), arriva = (e: EsameNoto) => { if (e.rec) return voce(e.rec); const d = giorniA(e.data);
    return h('button.voce-lista', { onclick: () => vaiStudio('piano', { piano: e.pianoId }) }, h('span.esame-giorni', null, String(d), h('small', null, d === 1 ? 'giorno' : 'giorni')),
      h('span.voce-corpo', null, h('span.voce-titolo', null, e.nome), h('span.voce-sotto', null, dataLunga(daYmd(e.data)) + ' · dal piano'))); };
  // 22/12: ogni esame passato, anche dei soli piani, con il voto o «Com'è andato?»; il tocco sulla riga resta quello di prima
  const fatto = (e: EsameNoto) => { const apri = () => conEsito(x => x.apri(e)), v = testoVoto(esitoDi(e));
    return h('div.riga-azioni', null, e.rec ? voce(e.rec) : h('button.voce-lista.passato', { onclick: apri }, h('span.esame-giorni', null, icona('spunta', 18)), h('span.voce-corpo', null, h('span.voce-titolo', null, e.nome), h('span.voce-sotto', null, dataLunga(daYmd(e.data))))),
      h('button.btn-testo.esame-voto', { type: 'button', 'aria-label': (v ? 'Voto ' + v : 'Com’è andato') + ', ' + e.nome, onclick: apri }, v || (esitoDi(e)?.stato === 'fatto' ? 'Aggiungi il voto' : 'Com’è andato?'))); };
  return h('section.card.esami-sim', { 'data-sez': 'esami' }, h('h2.card-titolo', null, 'Esami e simulazioni'),
    futuri.length ? futuri.map(arriva) : h('div.tenue.piccolo', null, 'Nessun esame in arrivo. Le date degli appelli compaiono nel calendario e in Oggi con il conto alla rovescia.'),
    passati.length ? h('details.esami-passati', null, h('summary', null, h('span', null, 'Esami passati · ' + passati.length), icona('giu', 16)), passati.map(fatto)) : null,
    sezioneSimulazioni(),
    h('button.btn-testo.esame-nuovo', { onclick: () => editorEsame() }, icona('piu', 16), 'Aggiungi esame o appello'));   // 15/12: un solo primario per vista (la simulazione)
}
function editorEsame(es?: Esame): void {
  const era = es && baseDi(es), e: Esame = es ? JSON.parse(JSON.stringify(es)) : { id: 'esame-' + uid(), type: 'esame', updatedAt: 0, nome: '', data: ymd(piuGiorni(oggi(), 30)) };
  const nome = h('input.titolo-grande', { type: 'text', placeholder: 'Es. Primo appello', value: e.nome }) as HTMLInputElement;
  const data = h('input', { type: 'date', value: e.data }) as HTMLInputElement;
  const ora = h('input', { type: 'time', value: e.ora || '' }) as HTMLInputElement;
  const nota = h('textarea', { rows: 2, placeholder: 'Aula, documenti, note…', value: e.nota || '' }) as HTMLTextAreaElement;
  const codici = Array.from(new Set(tutteLeSchede().map(x => x.mat.m)));
  const scelte = new Set(e.materie || []);
  const f = foglio({ titolo: es ? 'Esame' : 'Nuovo esame', corpo: h('div.modulo', null, nome,
      h('div.gruppo', null, riga('Data', data), riga('Ora', ora)),
      codici.length ? h('div.gruppo', null, h('div.gruppo-titolo', null, 'Materie'), h('div.chips', { style: { margin: '4px 0 10px' } }, codici.map(m => { const b = h('button.chip' + (scelte.has(m) ? '.attivo' : ''), { type: 'button', onclick: () => { scelte.has(m) ? scelte.delete(m) : scelte.add(m); b.classList.toggle('attivo', scelte.has(m)); } }, nomeMateria(m)); return b; }))) : null,
      h('div.gruppo', null, h('div.gruppo-titolo', null, 'Note'), nota)),
    salva: () => { if (!nome.value.trim() || !data.value) { avviso('Nome e data'); return false; } e.nome = nome.value.trim(); e.data = data.value; e.ora = ora.value || undefined; e.nota = nota.value || undefined; e.materie = Array.from(scelte); if (era) return salvaCampi(era, e, 'esame', x => x.nome, editorEsame); Stato.salva(e); },
    elimina: es ? () => eliminaEsame(e, f.chiudi) : undefined });
  if (!es) setTimeout(() => { if (!document.activeElement || document.activeElement === document.body) nome.focus(); }, 50);
}

// ---------- Corsi di studio creati dall'utente ----------
// Un corso è un pacchetto (stesso formato v1) con proprio: true, salvato come record 'pacchetto'
// e quindi sincronizzato su Drive come tutto il resto. Argomenti = sotto-step (con data facoltativa:
// compaiono nel calendario e nel ritardo). Schede = qualsiasi cosa da fare, con file Drive collegato.
function pacchettoRec(pk: PkStep): Rec { return Stato.rec.get('pk-' + pk.id)!; }
function salvaPacchetto(pk: PkStep): void {
  // v0.58.2: gli innesti Drive sono applicati in lettura: non finiscono mai dentro il corso salvato
  if (pk.id.startsWith('drv-ud-')) return;
  pk.materie = pk.materie.filter(m => !m.sottostep.length || m.sottostep.some(x => !x.innesto)).map(m => ({ ...m, sottostep: m.sottostep.filter(x => !x.innesto).map(x => x.microstep.some(z => z.innesto) ? { ...x, microstep: x.microstep.filter(z => !z.innesto) } : x) }));
  pk.aggiornato = ymd(new Date()); const r = pacchettoRec(pk) || { id: 'pk-' + pk.id, type: 'pacchetto', updatedAt: 0 } as Rec; r.contenuto = pk; r.deleted = false; Stato.salva(r); }
/** 25/12 (rilievo di D): i fogli di un corso lavorano su una copia, e intanto il corso può cambiare su un altro dispositivo. Al «Salva» si riparte da quello di
 *  adesso (`corsoOra`) e ci si riporta solo ciò che è scritto qui (`riportaCampi`). Ciò che è stato eliminato non torna. Test: test/fogli_corso.py */
const corsoOra = (id: string): PkStep | undefined => { const p = Studio.pkStep().find(x => x.id === id); return p && JSON.parse(JSON.stringify(p)); };
const testoCampo = (x: unknown): string => x == null || x === '' || Array.isArray(x) && !x.length ? '' : UnioneCampi.testo(x);
/** Porta in `ora` i campi di `mio` diversi da `era`. Torna quelli cambiati anche altrove, in un altro modo: restano com'erano. Vuoto, assente e [] sono lo stesso. */
function riportaCampi<T extends object>(era: T, mio: T, ora: T): (keyof T)[] {
  return (Object.keys({ ...era, ...mio }) as (keyof T)[]).filter(k => {
    const [a, b, c] = [era, mio, ora].map(x => testoCampo(x[k])); if (a === b || b === c || UnioneCampi.fuori.has(k as string)) return false;
    if (a === c) ora[k] = mio[k]; return a !== c; });
}
/** Dopo un conflitto il foglio mostra `ora` in TUTTI i campi: se ne restasse uno vecchio, il secondo «Salva» lo prenderebbe per scritto qui (rilievo di D, 25/12).
 *  Il foglio resta aperto con il motivo: `return nonCe(…)`. */
const nonCe = (che: string, a = false): false => { avviso((a ? 'Questa ' : 'Questo ') + che + ' non c’è più: è ' + (a ? 'stata eliminata' : 'stato eliminato') + ' da un altro dispositivo.', 8000); return false; };
/** `nomi`: il nome della cosa, o [nome, campi] se si sa quali. */
const cambiatoAltrove = (nomi: (string | [string, PropertyKey[]])[]): false => {
  avviso('Cambiato su un altro dispositivo: ' + nomi.map(x => { const [n, l] = [x].flat() as [string, string[]?], c = (l || []).map(nomeCampo).filter(Boolean); return '«' + n + '»' + (c.length ? ' (' + c.join(', ') + ')' : ''); }).join(', ')
    + '. Ricontrolla, poi salva.', 8000); return false; };
/** «Qui avevi scritto» (25/12, sì dell'utente): dopo un conflitto il campo mostra com'è ora, e il testo scritto qui resta in cima al foglio finché non si salva o si chiude.
 *  Chiave = campo, oppure «campo:materia» nel foglio del corso. Un campo senza nome qui non si mostra. */
const QUI = new WeakMap<Element, Record<string, unknown>>(), corpoAperto = () => [...document.querySelectorAll('dialog[open] .foglio-corpo')].pop() as HTMLElement | undefined;
let rimetto: Record<string, unknown> | undefined;
const CAMPI: Record<string, string> = { titolo: 'titolo', nome: 'nome', data: 'giorno', ora: 'ora', inizio: 'inizio', fine: 'fine', tuttoIlGiorno: 'tutto il giorno', luogo: 'luogo', categoriaId: 'categoria', rrule: 'ripetizione',
  promemoria: 'avvisi', checklist: 'checklist', allegati: 'allegati', scadenza: 'scadenza', priorita: 'priorità', note: 'note', nota: 'note', materie: 'materie', descrizione: 'descrizione', libro: 'libro', pagine: 'pagine',
  tipo: 'tipo', file: 'file', altri: 'altri file', f: 'fronte', r: 'retro', inversa: 'carta inversa', q: 'domanda', o: 'opzioni', a: 'risposte', show: 'risposta mostrata', ew: 'errori spiegati', e: 'correzione', lv: 'livello', concetto: 'concetto', colore: 'colore', visibile: 'visibile' };
const nomeCampo = (k: PropertyKey): string => CAMPI[String(k).split(':')[0]] || '';
function diciCampo(k: string, x: any): string {
  if (!testoCampo(x)) return '(vuoto)';
  if (typeof x === 'boolean') return x ? 'sì' : 'no';
  if (k === 'categoriaId') return categorie().find(c => c.id === x)?.nome || '';
  if (k === 'priorita') return ['Nessuna', 'Bassa', 'Media', 'Alta'][x];
  if (k === 'rrule') return testoRicorrenza(x);
  if (/^\d{4}-\d\d-\d\d/.test(x)) return dataLunga(daYmd(x.slice(0, 10))) + ' ' + x.slice(0, 4) + (x[10] ? ', ' + x.slice(11, 16) : '');
  if (k === 'tipo') return x === 'P' ? 'Prioritaria' : 'Raffinamento';
  return [x].flat().map(y => k === 'promemoria' ? testoPromemoria(y) : k === 'materie' ? nomeMateria(y) : y.testo || y.nome || y).join('\n');
}
/** Ciò che va nel riquadro: i campi in conflitto adesso, più quelli di un conflitto di prima non ancora rimessi. Va letto prima di cambiare il foglio. */
function scrittoQui(mio: object, no: PropertyKey[]): Record<string, unknown> {
  const c = corpoAperto(), m = mio as Record<string, unknown>, v = { ...(c && QUI.get(c)) };
  for (const k in v) if (testoCampo(v[k]) === testoCampo(m[k])) delete v[k];
  no.forEach(k => { v[k as string] = m[k as string]; }); return v;
}
/** Il riquadro in cima al foglio aperto. «Rimetti il mio» riporta quei campi e non salva. */
function quiAvevi(v: Record<string, unknown>, rimetti: (v: Record<string, unknown>) => void): void {
  const c = corpoAperto(), l = Object.keys(v).filter(nomeCampo); if (!c) return;
  c.querySelector('.qui-avevi')?.remove(); QUI.delete(c); if (!l.length) return; QUI.set(c, v);
  const el = h('div.gruppo.qui-avevi', { role: 'group', 'aria-label': 'Qui avevi scritto' }, h('div.gruppo-titolo', null, 'Qui avevi scritto'),
    l.map(k => { const m = k.split(':')[1]; return h('div', null, h('div.tenue.piccolo', null, maiuscola(nomeCampo(k)) + (m ? ' · ' + nomeMateria(m) : '')), h('div.qui-testo', { tabindex: 0 }, diciCampo(k, v[k]))); }),
    h('button.btn.neutro', { type: 'button', onclick: () => { el.remove(); QUI.delete(c); rimetti(v); c.closest('dialog')?.querySelector<HTMLElement>('.foglio-testa .forte')?.focus(); } }, 'Rimetti il mio'));
  c.prepend(el); c.scrollTop = 0;
}
/** Lo stesso per i fogli di un solo record (evento, promemoria, esame, carta…). `era` = com'era all'apertura (`baseDi`), `mio` = com'è scritto qui. true = salvato;
 *  false = eliminato altrove, il foglio resta; undefined = stesso campo cambiato altrove: si riapre com'è ora, con il resto scritto qui. Test: test/fogli_altrove.py */
const BASE = new WeakMap<object, Rec>(), copiaDi = <T>(x: T): T => JSON.parse(JSON.stringify(x)), baseDi = <T extends Rec>(r: T): T => copiaDi((BASE.get(r) || r) as T);
function salvaCampi<T extends Rec>(era: T, mio: T, che: string, nome: (r: T) => string, riapri: (r: T) => void, scrivi: (r: T) => unknown = r => Stato.salva(r)): boolean | undefined {
  const c = Stato.prendi<T>(mio.id); if (!c) return nonCe(che, che === 'flashcard');
  if (rimetto) { const r = { ...mio, ...rimetto }; BASE.set(r, era); ricontrolla('', () => riapri(r)); return; }
  const ora = copiaDi(c), no = riportaCampi(era, mio, ora); if (!no.length) { scrivi(ora); return true; }
  BASE.set(ora, copiaDi(c)); ricontrolla(nome(ora), () => riapri(ora), no, scrittoQui(mio, no));
}
/** Riapre il foglio, già «da salvare», e dice perché. «Rimetti il mio» ripassa da «Salva» con `rimetto`: chi salva riapre il foglio com'è scritto adesso più quei campi, senza salvare. */
function ricontrolla(nome: string, riapri: () => void, no: PropertyKey[] = [], v?: Record<string, unknown>): void {
  setTimeout(() => {
    riapri(); const c = corpoAperto(); c?.dispatchEvent(new Event('change', { bubbles: true })); if (!v) return;
    quiAvevi(v, x => { rimetto = x; try { c!.closest('dialog')!.querySelector<HTMLElement>('.foglio-testa .forte')!.click(); } finally { rimetto = undefined; } }); cambiatoAltrove([[nome, no]]);
  }, 50);
}
/** «Annulla» su un record: torna `prima` (null = non c'era) solo se è ancora com'era subito `dopo`; con `campi` tornano i soli campi rimasti così. false = cambiato o eliminato intanto. */
function disfaRec(id: string, prima: Rec | null | undefined, dopo: Rec | null | undefined, campi = false, zitto = true): boolean {
  const nudo = (r?: Rec | null) => r ? UnioneCampi.testo({ ...r, updatedAt: 0, mt: 0, np: 0, acc: 0 }) : '', c = Stato.prendi<Rec>(id), d = nudo(dopo); if (d === nudo(prima)) return true;
  if (!c || nudo(c) !== d && !(campi && prima)) return !c && !prima;
  if (!prima) { Stato.elimina(id); return true; }
  const ora = copiaDi(campi ? c : prima), no = campi && riportaCampi(dopo!, prima, ora).length; void Stato.salva(ora, zitto, copiaDi(c)); return !no;
}
/** K-01 (rilievo di D, 25/12): due argomenti possono avere la stessa chiave. Si riconosce il proprio dal titolo di quando il foglio si è aperto; se altrove è stato
 *  rinominato, è quello col titolo che non c'era. undefined = non c'è più, null = non si sa quale sia. */
function qualeArgomento(l: SottoS[] = [], k: string, titolo: string, altri: string[]): SottoS | undefined | null {
  const c = l.filter(y => y.k === k), nuovi = c.filter(y => !altri.includes(y.titolo)); return c.find(y => y.titolo === titolo) || (nuovi.length > 1 ? null : nuovi[0]);
}
/** K-01: numero = massimo esistente + 1 (con «lunghezza + 1», dopo un'eliminazione nasceva una chiave doppia). */
const numeroNuovo = (m: MateriaS) => { const n = '1.' + (Math.max(0, ...m.sottostep.map(x => parseInt(String(x.n).split('.')[1], 10) || 0)) + 1); return { k: m.m + n, n }; };
const omonimiDi = (m: MateriaS | undefined, s: SottoS) => (m?.sottostep || []).filter(y => y.k === s.k && y.titolo !== s.titolo).map(y => y.titolo);
const annullatoTranne = (): void => avviso('Annullato, tranne ciò che intanto è cambiato.', 6000);
/** K-08: `anche` = codici già scelti e non ancora salvati (le materie nuove dell'editor del corso). */
function nuovoCodice(nome: string, anche: string[] = []): string {
  const usati = new Set([...tutteLeSchede().map(x => x.mat.m), ...Studio.pkStep().flatMap(p => p.materie.map(m => m.m)), ...Stato.tutti<MateriaRec>('materia').map(m => m.codice), ...anche]);
  const base = norm(nome).replace(/[^a-z]/g, '').toUpperCase() || 'M';
  for (let l = 2; l <= base.length; l++) if (!usati.has(base.slice(0, l))) return base.slice(0, l);
  let i = 2; while (usati.has(base.slice(0, 3) + 'X'.repeat(i - 1))) i++; return base.slice(0, 3) + 'X'.repeat(i - 1);
}

/** v0.58.6 (U4): codice della materia con quel nome (maiuscole e accenti a parte); se non esiste crea il record `materia`.
 *  K-08: `crea` false = solo il codice che avrà, senza scrivere (il wizard del piano scrive col piano salvato). */
function materiaPerNome(nome: string, crea = true): string {
  const n = norm(nome.trim()); if (!n) return '';
  const r = Stato.tutti<MateriaRec>('materia').find(m => !m.deleted && norm(m.nome) === n);
  if (r) return r.codice;
  const codice = nuovoCodice(nome);
  if (crea) Stato.salva({ id: 'mat-' + codice, type: 'materia', updatedAt: 0, codice, nome: nome.trim(), colore: coloreMateria(codice) } as MateriaRec);
  return codice;
}
/** v0.58.6 (U4): scelta della materia senza vicoli ciechi. Elenco vuoto → campo di testo; altrimenti elenco + «＋ Nuova materia…».
 *  `value` restituisce il valore dell'opzione scelta oppure `perNome(testo scritto)` (che crea la materia se serve); '' se manca. */
/** U-035: `vuota` = senza materia nota si parte da «Scegli la materia…» (prima si preselezionava in silenzio la prima). */
/** U-035 M (R10): `valore` vale anche come nome o come codice dell'altro lato («ECO» ↔ «Economia politica»); `value` si può
 *  anche impostare (Coda quiz: la materia del piano scelto), e una materia fuori elenco diventa una voce. */
function campoMateria(opzioni: [string, string][], valore: string, perNome: (nome: string) => string, vuota = false): { el: HTMLElement; value: string } {
  const testo = h('input.campo-materia-nuova', { type: 'text', placeholder: "Nome della materia o dell'esame", 'aria-label': 'Nuova materia', autocomplete: 'off' }) as HTMLInputElement;
  const trova = (v: string) => v ? opzioni.find(o => o[0] === v) || opzioni.find(o => stessaMateria(o[0], v) || norm(o[1]) === norm(v)) : undefined;
  const daTesto = (): string => {
    const t = testo.value.trim(); if (!t) return '';
    const gia = trova(t);
    return gia ? gia[0] : perNome(t);
  };
  if (!opzioni.length) { testo.value = valore; return { el: testo, get value() { return daTesto(); }, set value(v: string) { testo.value = v; } }; }
  const NUOVA = '__nuova__';
  const nota = trova(valore), primo: [string, string][] = vuota && !nota ? [['', 'Scegli la materia…']] : [];
  const sel = selettore([...primo, ...opzioni, [NUOVA, '＋ Nuova materia…']], nota ? nota[0] : primo.length ? '' : opzioni[0][0], () => { testo.hidden = sel.value !== NUOVA; if (!testo.hidden) testo.focus(); });
  testo.hidden = true; if (!sel.getAttribute('aria-label')) sel.setAttribute('aria-label', 'Materia');
  return { el: h('span.campo-materia', null, sel, testo), get value() { return sel.value === NUOVA ? daTesto() : sel.value; },
    set value(v: string) { const o = trova(v); if (!o && v) { opzioni.push([v, v]); sel.insertBefore(h('option', { value: v }, v), sel.lastElementChild); } sel.value = o ? o[0] : v; testo.hidden = true; } };
}
/** U-035 M (R10): l'unica sorgente delle materie per ogni selettore. Materie salvate, dei corsi e dei libri, unite per codice o
 *  nome (`stessaMateria`): una materia eliminata resta solo se un corso o un libro la usa ancora. Coppie [codice, nome] per nome,
 *  la materia del contesto (codice o nome) in testa. */
let materieMemo = { ver: -1, l: [] as [string, string][] };   // ricalcolata solo se i dati cambiano (materiaDiSk la chiede per ogni statq)
function materieScelta(contesto = ''): [string, string][] {
  if (materieMemo.ver !== Stato.ver) {
    const out: [string, string][] = [], add = (c: string, n?: string) => { c = String(c || '').trim();
      if (c && !out.some(o => o[0] === c || stessaMateria(o[0], c))) out.push([c, n || nomeMateria(c)]); };
    for (const m of Stato.tutti<MateriaRec>('materia')) add(m.codice, m.nome);
    for (const p of [...Studio.pkStep(), ...VecchieSchede.pacchetti()]) for (const m of p.materie) add(m.m);
    for (const l of Stato.tutti<LibroRec>('libro')) add(l.materia);
    materieMemo = { ver: Stato.ver, l: out.sort((a, b) => a[1].localeCompare(b[1], 'it')) };
  }
  const testa = (o: [string, string]) => contesto && stessaMateria(o[0], contesto) ? 0 : 1;
  return materieMemo.l.map(o => [o[0], o[1]] as [string, string]).sort((a, b) => testa(a) - testa(b));
}
/** U-035 M: il codice di una voce di `materieScelta`; una materia nota solo da un libro, scritta per nome, diventa un codice
 *  (`perNome`, di norma `materiaPerNome`, che crea il record). */
function codiceMateria(v: string, perNome: (nome: string) => string = materiaPerNome): string {
  return !v || /^[A-Z]+$/.test(v) || Stato.esiste('mat-' + v) || Studio.pkStep().some(p => p.materie.some(m => m.m === v)) ? v : perNome(v); }
/** U-035 M: i codici della sorgente unica (prima due copie, in PianiAI e in Dominio, senza i libri). */
function codiciMaterie(): string[] { return materieScelta().map(o => o[0]); }
/** U-052 (R10): stessa materia anche se un lato ha il codice («FIS») e l'altro il nome («Fisica»). */
function stessaMateria(a: string, b: string): boolean { return !!a && !!b && (norm(a) === norm(b) || norm(nomeMateria(a)) === norm(nomeMateria(b))); }
/** C7 (22/12): il codice unico di una materia. Piano, corso, timer e quiz possono chiamarla con codici diversi («ECO», «ECN») o per nome: per contare o
 *  raggruppare si confronta questo, mai il codice grezzo. Ricalcolato solo se i dati cambiano. */
let materiaUnicaMemo = { ver: -1, m: new Map<string, string>() };
function materiaUnica(m: string): string {
  if (materiaUnicaMemo.ver !== Stato.ver) materiaUnicaMemo = { ver: Stato.ver, m: new Map() };
  let c = materiaUnicaMemo.m.get(m); if (c == null) materiaUnicaMemo.m.set(m, c = codiciMaterie().find(k => stessaMateria(k, m)) || m);
  return c;
}
/** La materia `m` è tra quelle dell'esame (codice o nome)? */
const traMaterie = (l: string[] | undefined, m: string): boolean => (l || []).some(x => materiaUnica(x) === materiaUnica(m));
/** Le materie dei piani attivi, dei corsi e di ciò che si è ripassato, ognuna una volta. */
const senzaDati = () => h('p.tenue.piccolo', null, 'Ricordo e punti deboli arrivano dai prossimi quiz.');
const materieStudiate = (): string[] => [...new Set([...Studio.pianiAttivi().flatMap(p => p.giorni.flatMap(g => g.voci.filter(v => !v.speciale).map(v => materiaDi(v.k)))),
  ...Studio.pkStep().flatMap(p => p.materie.map(x => x.m)), ...Ripassi.materieConRicordo()].filter(Boolean).map(materiaUnica))];
/** U-052 (R10): l'unica sorgente dei libri per tutti i punti di scelta. `serve`: 'pdf' (almeno un PDF salvato, con id),
 *  'indice' (indice letto), 'uno' (l'uno o l'altro). Ordine: la materia del contesto in testa, poi i più recenti. */
function libriScelta(opz: { materia?: string; serve?: 'pdf' | 'indice' | 'uno' } = {}): LibroRec[] {
  const s = opz.serve || 'pdf', m = opz.materia || '', pdf = (l: LibroRec) => (l.pdf || []).some(p => p.id), ind = (l: LibroRec) => !!(l.indice || []).length;
  const testa = (l: LibroRec) => m && stessaMateria(l.materia, m) ? 0 : 1;
  return Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && (s === 'pdf' ? pdf(l) : s === 'indice' ? ind(l) : pdf(l) || ind(l)))
    .sort((a, b) => testa(a) - testa(b) || (b.updatedAt || 0) - (a.updatedAt || 0));
}
/** 25/12: il titolo che ha ADESSO il libro di una citazione. Le domande tengono quello di allora, che in un libro nato da un piano era l'id di Drive:
 *  si ritrova dall'id del PDF o dalla versione (l'impronta dei byte). Se non si trova, o c'è ancora un libro con quel titolo, resta com'è. */
function titoloCitato(r: SourceRefN): string {
  const ls = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted);
  return ls.some(l => l.nome === r.libro) ? r.libro! : ls.find(l => (l.pdf || []).some(p => !!p.id && p.id === r.libro || !!r.versione && p.versione === r.versione))?.nome || r.libro || '';
}
/** 25/12 (D): due libri con lo stesso titolo nello stesso elenco si distinguono: «Storia · 120 pagine», se no il nome del file, se no «Storia» e «Storia (2)». Si confrontano tutti gli omonimi
 *  della Biblioteca in ordine di id: l'etichetta è la stessa in ogni elenco e su ogni dispositivo. Un nome di file che è un id di Drive, o il titolo stesso, non dice niente: si passa al numero. */
function nomiLibri(ls: LibroRec[]): (l: LibroRec) => string {
  const tutti = libriScelta({ serve: 'uno' }).sort((a, b) => a.id < b.id ? -1 : 1), conta = (n: string) => ls.filter(l => l.nome === n).length;
  const pagine = (l: LibroRec) => { const n = (l.pdf || []).map(p => p.pagine || NaN).reduce((a, b) => a + b, 0); return n > 0 ? plurale(n, 'pagina', 'pagine') : ''; };
  const file = (l: LibroRec) => { const n = l.pdf?.[0]?.nome || ''; return n === l.pdf?.[0]?.id || !/\.pdf$/i.test(n) || n.replace(/\.pdf$/i, '') === l.nome ? '' : n; };
  return l => {
    if (conta(l.nome) < 2) return l.nome;
    const x = tutti.filter(y => y.nome === l.nome), diversi = (f: (y: LibroRec) => string) => new Set(x.map(f).filter(Boolean)).size === x.length ? ' · ' + f(l) : '', dopo = diversi(pagine) || diversi(file); if (dopo) return l.nome + dopo;
    let k = x.findIndex(y => y.id === l.id); if (k < 1) return l.nome;
    for (let n = 2; ; n++) { const e = l.nome + ' (' + n + ')'; if (!tutti.some(y => y.nome === e) && !--k) return e; }
  };
}
/** U-052 (R10): l'unico selettore dei libri. Parte da `vuota` (mai un libro scelto in silenzio), raggruppa per materia (quella
 *  del contesto prima) e in fondo «＋ Aggiungi un libro…» apre l'ingresso della Biblioteca: il libro aggiunto diventa la scelta.
 *  Chi lo usa ascolta `change` con addEventListener (la voce «Aggiungi» non arriva mai). */
function campoLibro(fonte: () => LibroRec[], valore: string, opz: { vuota?: string; materia?: string | (() => string); etichetta?: string } = {}): HTMLSelectElement {
  const AGG = '__aggiungi__', sel = h('select', { 'aria-label': opz.etichetta || 'Libro' }) as HTMLSelectElement;
  let prima = '';
  const riempi = (v: string) => {
    const ls = fonte(), gr = new Map<string, LibroRec[]>(), nome = nomiLibri(ls), op = (l: LibroRec) => h('option', { value: l.id }, nome(l));
    for (const l of ls) { const k = nomeMateria(l.materia) || l.materia || 'Senza materia'; gr.set(k, [...(gr.get(k) || []), l]); }
    sel.replaceChildren(h('option', { value: '' }, opz.vuota || 'Scegli il libro…'),
      ...(gr.size > 1 ? Array.from(gr, ([g, x]) => h('optgroup', { label: g }, ...x.map(op))) : ls.map(op)), h('option', { value: AGG }, '＋ Aggiungi un libro…'));
    sel.value = prima = ls.some(l => l.id === v) ? v : '';
  };
  riempi(valore);
  sel.addEventListener('change', e => {
    if (sel.value !== AGG) { prima = sel.value; return; }
    e.stopImmediatePropagation(); sel.value = prima;
    void aggiungiLibro((typeof opz.materia === 'function' ? opz.materia() : opz.materia) || '').then(l => { if (l) { riempi(l.id); sel.dispatchEvent(new Event('change')); } });
  });
  return sel;
}
/** U-052 (R10): «＋ Aggiungi un libro…» passa dal solo ingresso della Biblioteca (versioni, parti, doppioni); null se si chiude. */
const caricaBibliotecaUI = () => caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined').then(() => caricaChunk('cartelle.js', () => typeof Cartelle !== 'undefined')).then(() => caricaChunk('biblioteca-ui.js', () => typeof BibliotecaUI !== 'undefined'));
async function aggiungiLibro(materia: string): Promise<LibroRec | null> {
  await caricaBibliotecaUI();
  return new Promise(ok => {
    let fatto: LibroRec | null = null;
    const m = BibliotecaUI.moduloAggiungi(materia, '', (a, t) => {
      m.stato.textContent = t;
      fatto = Stato.tutti<LibroRec>('libro').find(l => !l.deleted && a.ids.length > 0 && l.pdf.some(p => p.id === a.ids[0])) || null;
      if (fatto && !a.no.length) fg.chiudi();   // con un file rimasto fuori resta aperto: dice quale e perché
    });
    const fg = foglio({ titolo: 'Aggiungi un libro', corpo: h('div.modulo', null, m.el), senzaBozza: true, allaChiusura: () => ok(fatto) });
  });
}
/** 17/12 (segnalazione dell'utente: «Lezione con Wind» dal piano diceva che il PDF non era in Biblioteca): il PDF di un piano o di una sua
 *  unità nel libro della Biblioteca. Stesso id; poi copia su Drive di un PDF del dispositivo, versione precedente o cestino; poi stesso nome
 *  di file (il piano fatto in Claude o da Drive conosce un altro id). Un solo punto per quiz, lezione e mappe.
 *  25/12 (D): per nome, prima fra i libri della materia del piano, se è uno solo. In un'altra materia (o scritta in due modi) solo se è l'unico della Biblioteca e il libro del piano non risulta
 *  eliminato: il piano di Diritto con «slides.pdf» eliminato apriva quello di Biologia. Meglio nessun libro che le pagine di un altro. */
function pdfDelLibro(id: string, nome?: string, materia = ''): { l: LibroRec; f: PdfLibro } | undefined {
  const n = (x: string) => String(x || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
  const ls = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted), c = [...ls.flatMap(l => (l.pdf || []).map(f => ({ l, f }))), ...ls.flatMap(l => (l.pdfCestino || []).map(f => ({ l, f })))];
  const suo = c.find(x => x.f.id === id) || c.find(x => x.f.drive === id || (x.f.precedenti || []).some(v => v.id === id)); if (suo || !nome) return suo;
  const o = c.filter(x => x.f.id && n(x.f.nome) === n(nome)), attivi = (l: typeof o) => { const v = l.filter(x => (x.l.pdf || []).includes(x.f)); return v.length ? v : l; };
  const sua = attivi(o.filter(x => stessaMateria(x.l.materia, materia))), x = sua.length ? sua : attivi(o); if (x.length !== 1) return undefined;
  const eliminato = () => (Array.from(Stato.rec.values()) as LibroRec[]).some(l => l.type === 'libro' && (l.deleted ? JSON.stringify(l).includes(JSON.stringify(id)) : (l.pdfVia?.[id] || 0) > 0));
  return sua.length || !eliminato() ? x[0] : undefined;
}
/** 25/12 (D): titolo o materia cambiati qui prima della prima sincronizzazione (l'id `base`, da FontiStudio.idLibro, dice com'era nato), o un indice scritto a mano (senza data di lettura): riunirlo li perderebbe in silenzio, restano due libri. */
function ritoccato(l: LibroRec, g: LibroRec, base: string): boolean {
  const s = (x: string) => x.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''), i = l.indice || [], k = g.indice || [];
  return 'lib-' + s(l.materia) + '-' + s(l.nome) !== base && !(l.nome === g.nome && stessaMateria(l.materia, g.materia)) || !!i.length && !l.indiceIl && !!k.length && JSON.stringify(i) !== JSON.stringify(k);
}
/** 25/12: un dispositivo appena installato aggiunge gli stessi PDF PRIMA della prima sincronizzazione, e su Drive ci sono già coi loro libri, nati con l'id di prima (dal solo nome): sarebbero tutti
 *  doppi. Resta quello di Drive, che riceve letture, pagine confermate e cartella; il nuovo va via senza passare dal Cestino. Solo se è certo: lo stesso file (id del PDF), l'unico del libro nuovo, che
 *  Drive non ha mai visto (`visti`) e che nessun altro elemento salvato cita. Se no restano due. */
async function riunisciLibri(vivi: Set<string>, visti: Map<string, number>): Promise<void> {
  const libri = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted), coppie = libri.flatMap(l => { const m = /^(.+)~([0-9a-f]{8})$/.exec(l.id), p = l.pdf?.[0];
    if (!m || !p?.id || l.pdf.length > 1 || l.pdfCestino?.length || visti.has(l.id) || sha256Hex(p.id).slice(0, 8) !== m[2]) return [];
    const g = libri.find(x => x.id !== l.id && vivi.has(x.id) && (x.id + '~').startsWith(m[1] + '~') && (x.pdf || []).some(f => f.id === p.id)); return g && !ritoccato(l, g, m[1]) ? [[l, g] as const] : []; });
  if (!coppie.length) return;
  const miei = (r: Rec) => coppie.some(([l]) => r.id === l.id || r.id === 'posto-' + l.id || r.type === 'legame' && (r as Rec & { fonte?: string }).fonte === l.id), via: string[] = [];
  const altri = Array.from(Stato.rec.values()).filter(r => !miei(r)).map(r => JSON.stringify(r, (k, x) => k === 'libro' && Array.isArray(x) ? undefined : x)).join('\n');   // il libro scritto in un piano ha anche gli id dei PDF: segue quello che resta
  for (const [l, g] of coppie) if (!altri.includes(l.id)) {
    const u = UnioneLibro.unisci({ ...l, id: g.id, updatedAt: 0 }, g), c = Stato.prendi('posto-' + l.id); if (!u) continue;
    Stato.unisci([u, ...(c && !Stato.rec.has('posto-' + g.id) ? [{ ...c, id: 'posto-' + g.id }] : [])], 'unisci', true);
    via.push(...Array.from(Stato.rec.values()).filter(r => r.id === l.id || r.id === 'posto-' + l.id || r.type === 'legame' && (r as Rec & { fonte?: string }).fonte === l.id).map(r => r.id));
  }
  if (via.length) await Stato.togliLocale(via);
}
/** Il PDF di una fonte del piano come tratto: id e nome di quello della Biblioteca, se c'è (quiz della voce). */
/** 25/12 (caso 3, rilievo di D): il libro da cui è nato un piano fatto da un indice, scritto una volta: id del libro, poi quelli dei suoi PDF
 *  (lo ritrovano se il libro cambia id). Nel piano dal wizard; per i piani di prima in un record a parte, perché riscrivere il piano
 *  all'avvio coprirebbe una modifica fatta su un altro dispositivo. Un libro scritto e sparito = nessun libro, mai un altro. */
interface LibroPianoRec extends Rec { type: 'libropiano'; piano: string; libro: string[] }
const idsLibro = (id = '') => { const l = Stato.prendi<LibroRec>(id); return l ? [id, ...(l.pdf || []).map(f => f.id!).filter(Boolean)] : undefined; };
const libroVivo = (l?: LibroRec | null): l is LibroRec => !!l && !l.deleted && (l.pdf || []).some(f => f.id);
const conIndice = (v: VincoliPianoAI) => Stato.tutti<LibroRec>('libro').filter(x => libroVivo(x) && (x.indice || []).length && stessaMateria(x.materia, v.materiaCodice));
/** Piani creati prima del 25/12: il libro si scrive solo se è certo, cioè una fonte viva del piano o l'unico il cui indice ha titolo E pagina di
 *  almeno 8 unità su 10, con ogni altro libro della materia sotto 2 su 10. Se no non si scrive niente. In MIGRAZIONI: dopo il primo sync. */
function fissaLibri(): number {
  if (!migrazioniPronte()) return 0;
  const T = (x: string) => x.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/\(introduzione\)$/, '').replace(/^\s*\d[\d.]*\s+/, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim(); let n = 0;
  for (const r of Stato.tutti<LibroPianoRec>('libropiano')) if (Stato.rec.get('pk-' + r.piano)?.deleted) Stato.elimina(r.id);
  for (const r of Stato.tutti<Rec & { contenuto?: PkPianoAI }>('pacchetto')) {
    const p = r.contenuto, v = p?.vincoliAI, U = (p?.unita || []).filter(u => u.fileId === 'indice' && u.pagine); if (!p || !v || v.libro || !U.length || Stato.esiste('lp-' + p.id)) continue;
    const c = conIndice(v).map(l => { const s = new Set(l.indice!.map(i => +i.pagina + T(i.capitolo))); return { l, q: U.filter(u => s.has(u.pagine![0] + T(u.titolo))).length / U.length }; }).sort((a, b) => b.q - a.q);
    const l = (v.sorgentiDriveIds || []).map(id => pdfDelLibro(id)?.l).find(libroVivo) || (c[0]?.q >= 0.8 && !(c[1]?.q > 0.2) ? c[0].l : undefined);
    if (l) { void Stato.salva({ id: 'lp-' + p.id, type: 'libropiano', updatedAt: 0, piano: p.id, libro: idsLibro(l.id) } as LibroPianoRec, true); n++; }
  }
  return n;
}
/** 17/12 (video dell'utente): la fonte di un'unità o voce del piano nella Biblioteca: libro, PDF e pagine DEL PDF (`base` + da–a = pagine
 *  dall'inizio del libro, come Lezione.dalPiano). Un piano nato da un indice (incollato, o quello già mappato in Biblioteca) ha fileId
 *  'indice' e pagine STAMPATE: il libro è quello scritto (LibroPianoRec), se no una fonte del piano con PDF vivo, se no l'unico libro della sua materia con PDF e
 *  indice, a parità quello con una voce a quella pagina) e le pagine passano per la mappa del libro. Un solo punto per lezione, quiz,
 *  mappa dell'unità e minuti. */
function fonteUnita(p: PkPiano | undefined, r: { fileId?: string; nomeFile?: string; pagine?: number[] } | undefined): { l: LibroRec; f: PdfLibro; base: number; da: number; a: number } | undefined {
  if (!r || !r.fileId) return undefined;
  const P = r.pagine || [], da = P[0], a = P[P.length - 1] ?? da;
  if (r.fileId !== 'indice') { const x = pdfDelLibro(r.fileId, r.nomeFile, p?.vincoliAI?.materiaCodice); return x && { ...x, base: ((inFila(x.l).pdf.find(f => f.id === x.f.id) || x.f).segmentoDa || 1) - 1, da, a }; }
  const v = (p as PkPianoAI | undefined)?.vincoliAI, fisso = v && (v.libro || Stato.prendi<LibroPianoRec>('lp-' + p!.id)?.libro);
  let l = fisso ? [Stato.prendi<LibroRec>(fisso[0]), ...fisso.slice(1).map(id => pdfDelLibro(id)?.l)].find(libroVivo) : (v?.sorgentiDriveIds || []).map(id => pdfDelLibro(id)?.l).find(libroVivo);
  if (!l && v && !fisso) {   // più libri della materia: vince quello che ha nell'indice più pagine d'inizio delle unità del piano (un indice = un libro)
    const c = conIndice(v);
    const pp = new Set([da, ...((p as PkPianoAI).unita || []).filter(u => u.fileId === 'indice' && u.pagine).map(u => u.pagine![0])]);
    const voti = c.map(x => new Set(x.indice!.map(i => Number(i.pagina)).filter(n => pp.has(n))).size), m = Math.max(0, ...voti);
    l = m && voti.indexOf(m) === voti.lastIndexOf(m) ? c[voti.indexOf(m)] : undefined; }
  if (!l) return undefined;
  const aPdf = (s: number) => { for (const t of l!.mappa?.tratti || []) { const s0 = Number(t.stampDa); if (s0 && s >= s0 && t.pdfDa + s - s0 <= t.pdfA) return t.pdfDa + s - s0; } return s; };
  const A = da == null ? 1 : aPdf(da), B = a == null ? A : aPdf(a), fs = inFila(l).pdf.filter(f => f.id);
  const f = fs.find(x => (x.segmentoDa || 1) <= A && A < (x.segmentoDa || 1) + (x.pagine || Infinity)) || fs[0], base = (f.segmentoDa || 1) - 1;
  return { l, f, base, da: A - base, a: B - base };
}
/** 25/12 (caso 7, rilievo di D): il PDF di un'unità è stato sostituito dopo la nascita del piano (o l'ultimo «Libro e pagine») e ha un altro numero
 *  di pagine: [prima, ora]. Un file del dispositivo ha l'impronta nell'id, uno di Drive tiene lo stesso id: lì vale la data (nell'id del piano). */
function pdfCambiato(p: PkPiano, r?: { fileId?: string; nomeFile?: string; pagine?: number[] }): [number | undefined, number | undefined] | undefined {
  try {   // si chiama da calendario e agenda: un libro rovinato in memoria non deve farli cadere
  const v = (p as PkPianoAI).vincoliAI, x = v && r ? fonteUnita(p, r) : undefined, l = x?.f.precedenti; if (!l?.length) return undefined;
  const dopo = Math.max(parseInt(p.id.slice(3, 11), 36) || 0, v!.viste || 0), q = r!.fileId !== 'indice' && r!.fileId !== x!.f.id ? l.find(y => y.id === r!.fileId) : r!.fileId!.startsWith('locale-') ? undefined : l.find(y => y.quando > dopo);
  return q && (!q.pagine || q.pagine !== x!.f.pagine) ? [q.pagine, x!.f.pagine] : undefined;
  } catch (_) { return undefined; }
}
const libroPiano = (p: PkPiano, poi?: () => void): void => void caricaChunk('libro-piano.js', () => typeof LibroPiano !== 'undefined').then(() => LibroPiano.apri(p.id, poi)).catch((e: Error) => avviso(e.message));
/** Lezione e quiz nuovi su pagine da controllare passano prima da «Libro e pagine»; dopo «Salva» la voce ha le pagine corrette. */
function conPagine(p: PkPiano, v: VocePiano, fai: (p: PkPiano, v: VocePiano) => void): void {
  if (!pdfCambiato(p, v.sorgenteRef)) { fai(p, v); return; }
  libroPiano(p, () => { const n = Studio.pkPiani().find(x => x.id === p.id) || p; fai(n, n.giorni.flatMap(g => g.voci).find(x => x.k === v.k) || v); });
}
/** Il tratto di PDF di un'unità del piano per il quiz della voce (pagine del file); senza libro, quello che il piano sa. */
const trattoUnita = (p: PkPiano | undefined, u: { fileId: string; nomeFile?: string; pagine: number[] }) => { const x = fonteUnita(p, u);
  return { id: x ? x.f.id! : u.fileId, nome: x ? x.f.nome : u.nomeFile || 'PDF del piano', da: x ? x.da : u.pagine[0], a: x ? x.a : u.pagine[1] }; };
/** SCOUT 6–7 (20/12): pagina stampata dell'ultima pagina del libro (file in fila, come QuizPiano.tratti; tratto della mappa che la
 *  contiene): la fine dell'ultimo argomento dell'indice (pagineArgomento). null senza mappa o con numeri romani. */
function ultimaPaginaStampata(l: LibroRec): number | null {
  let N = 0; for (const f of inFila(l).pdf || []) N = Math.max(N, (f.segmentoDa ? f.segmentoDa - 1 : N) + (f.pagine || 0));
  const t = N && l.mappa ? l.mappa.tratti.find(x => N >= x.pdfDa && N <= x.pdfA) : undefined;
  return t && /^\d+$/.test(String(t.stampDa)) ? +t.stampDa + N - t.pdfDa : null;
}
/** Le pagine di un argomento dell'indice come si leggono: «p. 4», «pp. 4–6». L'ultimo va fino a fine libro: «pp. 7–8» con la mappa,
 *  se no «da p. 7». Un solo testo per la scheda Indice e il lettore; `a` = IndiceArgomenti.fine(v, i), dal chunk indice-libro.js che
 *  i due chiamanti hanno già. Qui e non nel chunk per il suo tetto di 3 KB (prima l'ultimo usciva «p. 7», mentre quiz e piano usano 7–8). */
function pagineArgomento(v: VoceIndice[], i: number, a: PaginaStampata, l?: LibroRec): string {
  const da = v[i].pagina, u = i < v.length - 1 || !/^\d+$/.test(String(da)) ? +da : l ? ultimaPaginaStampata(l) : null;
  return String(a) !== String(da) ? 'pp. ' + da + '–' + a : u === null ? 'da p. ' + da : u > +da ? 'pp. ' + da + '–' + u : 'p. ' + da;
}
/** R-8.2 (SCOUT 8, 20/12): dove si crea la corrispondenza delle pagine (numero stampato ↔ pagina del file), detto uguale ovunque. */
const DOVE_MAPPA = 'Obiettivo → Fonti → ⚙️ Pagine';
/** 157 D4: con la mappa delle pagine e un solo PDF, le voci che cadono fuori dal file (altri volumi, appendici oltre la fine) restano fuori. */
const testoIndiceLibro = (l: LibroRec) => {
  const t = (l.mappa && l.mappa.tratti || []).filter(x => /^\d+$/.test(String(x.stampDa))), n = l.pdf && l.pdf.length === 1 ? +(l.pdf[0].pagine || 0) : 0;
  const dentro = (p: PaginaStampata) => !t.length || !/^\d+$/.test(String(p)) || t.some(x => { const a = x.pdfDa + +p - +x.stampDa; return a >= Math.max(1, x.pdfDa) && a <= Math.min(x.pdfA, n || x.pdfA); });
  return (l.indice || []).filter(v => dentro(v.pagina)).map(v => v.capitolo + ' ..... ' + v.pagina).join('\n');
};

/** 22/12: con il corso vanno via anche i quiz importati che ci stanno dentro: prima ricomparivano da soli in «Step N · importati». */
function eliminaCorso(pk: PkStep, dopo?: () => void): void {
  const l = ImportaDrive.nelCorso(pk), n = plurale(l.length, 'argomento importato', 'argomenti importati'), via = ImportaDrive.importati(pk);
  void chiedi('Eliminare il corso?', [{ testo: 'Elimina il corso', valore: 'si', pericolo: true }], pk.titolo + (l.length ? ': ' + (via ? '' : 'corso e ') + n + ' (' + l.map(x => Studio.sigla(x.k)).join(', ') + '). ' : '. ') + ImportaDrive.perdita(l)).then(s => {
    if (!s) return; UI.studioStep = ''; UI.studioSub = null; ImportaDrive.eliminaImportati(l, 'Corso eliminato' + (l.length ? ' con ' + n : '') + '.', via ? '' : pk.id); dopo?.(); });
}
function editorCorso(pk0?: PkStep): void {
  let pk: PkStep = pk0 ? JSON.parse(JSON.stringify(pk0)) : { tipo: 'step', id: 'corso-' + uid().slice(0, 8), step: 1000 + Studio.pkStep().filter(p => p.proprio).length, titolo: '', aggiornato: ymd(new Date()), proprio: true, risorse: { libri: {}, quiz: {} }, materie: [] };
  let era: PkStep = JSON.parse(JSON.stringify(pk));
  const titolo = h('input.titolo-grande', { type: 'text', placeholder: 'Es. Anatomia I, Inglese B2, Patente…', value: pk.titolo }) as HTMLInputElement;
  const descr = h('textarea', { rows: 2, placeholder: 'Descrizione (facoltativa)', value: pk.descrizione || '' }) as HTMLTextAreaElement;
  const zonaMat = h('div'), colori = new Map<string, string>();   // K-08: i record `materia` si scrivono solo con «Salva»
  const codice = (nome: string) => nuovoCodice(nome, pk.materie.map(m => m.m));
  function disegnaMat(): void {
    svuota(zonaMat);
    pk.materie.forEach((m, i) => zonaMat.appendChild(h('div.cat-riga', null,
      h('input', { type: 'color', value: coloreMateria(m.m), onchange: (e: Event) => { colori.set(m.m, (e.target as HTMLInputElement).value); } }),
      h('input', { type: 'text', value: m.nome, onchange: (e: Event) => { m.nome = (e.target as HTMLInputElement).value.trim() || m.nome; } }),
      h('input', { type: 'text', value: m.libro, placeholder: 'libro/fonte', style: { maxWidth: '110px' }, onchange: (e: Event) => { m.libro = (e.target as HTMLInputElement).value.trim(); } }),
      h('button.btn-ico', { 'aria-label': 'Togli materia', onclick: () => { if (m.sottostep.length) { avviso('Prima togli gli argomenti di questa materia.'); return; } pk.materie.splice(i, 1); disegnaMat(); } }, icona('x', 18)))));
  }
  disegnaMat();
  /** Il corso di adesso con le modifiche di qui; `false` = non si salva, e il foglio mostra com'è ora. */
  function riporta(): boolean {
    const p = corsoOra(pk.id), prima = corsoOra(pk.id); if (!p || !prima) return nonCe('corso');
    const T = (x: PkStep) => ({ titolo: x.titolo, descrizione: x.descrizione }), ora = T(p), di = (x: PkStep, m: MateriaS) => x.materie.find(y => y.m === m.m);
    const no: [string, PropertyKey[]][] = [], mio: Record<string, unknown> = T(pk), via: string[] = [], c0 = riportaCampi(T(era), T(pk), ora) as string[]; let piena = false;
    Object.assign(p, ora); if (c0.length) no.push([p.titolo, c0]);
    for (const m of pk.materie) {
      const e = di(era, m), o = di(p, m), M = (x: MateriaS) => ({ nome: x.nome, libro: x.libro });
      if (!e) {   // nuova qui: se il codice è già preso da una materia arrivata intanto, ne prende un altro
        if (o && norm(o.nome) === norm(m.nome)) continue;
        if (o) { const c = nuovoCodice(m.nome, p.materie.concat(pk.materie).map(x => x.m)); if (colori.has(m.m)) colori.set(c, colori.get(m.m)!); colori.delete(m.m); m.m = c; }
        p.materie.push(m);
      } else if (o) {
        const x = M(o), c = riportaCampi(M(e), M(m), x); if (c.length) no.push([o.nome, c]); Object.assign(o, x);
        mio['nome:' + m.m] = m.nome; mio['libro:' + m.m] = m.libro; via.push(...c.map(k => k + ':' + m.m)); }
      else if (JSON.stringify(M(e)) !== JSON.stringify(M(m))) no.push([m.nome, []]);   // rinominata qui, tolta altrove
    }
    p.materie = p.materie.filter(o => { if (di(pk, o) || !di(era, o)) return true; piena ||= !!o.sottostep.length; return !!o.sottostep.length; });
    pk = p; if (!no.length && !piena) return true;
    const v = scrittoQui(mio, [...c0, ...via]), metti = (v: Record<string, unknown>) => {
      for (const k in v) { const [c, m] = k.split(':') as ['nome', string], x = String(v[k] || ''), y = pk.materie.find(y => y.m === m); if (y) y[c] = x; else if (k === 'titolo') titolo.value = x; else if (k === 'descrizione') descr.value = x; }
      disegnaMat(); };
    era = prima; metti({ titolo: pk.titolo, descrizione: pk.descrizione }); quiAvevi(v, metti);
    if (piena) { avviso('Prima togli gli argomenti di questa materia.'); return false; } return cambiatoAltrove(no);
  }
  const nuovaMat = h('input', { type: 'text', placeholder: '+ Materia (es. Anatomia) e Invio', onkeydown: (e: KeyboardEvent) => {
    if (e.key !== 'Enter' || !nuovaMat.value.trim()) return;
    const nome = nuovaMat.value.trim(), c = codice(nome);
    pk.materie.push({ m: c, nome, libro: '', sottostep: [] }); colori.set(c, PALETTE_MATERIE[(tutteLeSchede().length + pk.materie.length) % PALETTE_MATERIE.length]);
    nuovaMat.value = ''; disegnaMat();
  } }) as HTMLInputElement;
  const f = foglio({ titolo: pk0 ? 'Corso' : 'Nuovo corso di studio', corpo: h('div.modulo', null, titolo,
      h('div.gruppo', null, h('div.gruppo-titolo', null, 'Materie del corso'), zonaMat, nuovaMat, h('div.tenue.piccolo', { style: { padding: '6px 0 10px' } }, 'Ogni materia ha il suo colore. Poi aggiungi argomenti e schede.')),
      h('div.gruppo', null, h('div.gruppo-titolo', null, 'Descrizione'), descr)),
    salva: () => {
      if (!titolo.value.trim()) { avviso('Dai un nome al corso'); return false; }
      if (nuovaMat.value.trim()) { const nome = nuovaMat.value.trim(); pk.materie.push({ m: codice(nome), nome, libro: '', sottostep: [] }); nuovaMat.value = ''; }
      if (!pk.materie.length) { avviso('Aggiungi almeno una materia'); return false; }
      pk.titolo = titolo.value.trim(); pk.descrizione = descr.value.trim() || undefined; if (pk0 && !riporta()) return false;
      for (const m of pk.materie) { const r = Stato.prendi<MateriaRec>('mat-' + m.m);   // K-08: nuove, rinominate o ricolorate
        if (!r || r.deleted || r.nome !== m.nome || colori.has(m.m)) Stato.salva({ ...r, id: 'mat-' + m.m, type: 'materia', updatedAt: 0, codice: m.m, nome: m.nome, colore: colori.get(m.m) || r && r.colore || coloreMateria(m.m), deleted: undefined } as MateriaRec); }
      salvaPacchetto(pk); UI.studioStep = pk.id; if (studioNuovo()) vaiStudio('schede'); else { UI.studioVista = 'schede'; UI.studioScorri = 'schede'; }
    },
    elimina: pk0 ? () => eliminaCorso(pk0, () => f.chiudi()) : undefined });
  if (!pk0) setTimeout(() => { if (!document.activeElement || document.activeElement === document.body) titolo.focus(); }, 50);
}

function editorSottostep(pk0: PkStep, mat0?: MateriaS, sub0?: SottoS): void {
  const matSel = selettore(pk0.materie.map(m => [m.m, m.nome] as [string, string]), mat0 ? mat0.m : pk0.materie[0].m);
  if (sub0) matSel.disabled = true;
  const titolo = h('input.titolo-grande', { type: 'text', placeholder: 'Argomento (es. Apparato cardiovascolare)', value: sub0 ? sub0.titolo : '' }) as HTMLInputElement;
  const inn = sub0 ? ImportaDrive.nelCorso(pk0, sub0.k) : [], suo = sub0?.innesto ? inn[0] : undefined;   // 22/12: `suo` = argomento nato da un import, vive nell'innesto
  const altri = sub0 ? omonimiDi(mat0, sub0) : [], quale = (m?: MateriaS) => qualeArgomento(m?.sottostep, sub0!.k, sub0!.titolo, altri);
  const data = h('input', { type: 'date', value: suo ? suo.data : sub0 && sub0.data || '' }) as HTMLInputElement, scritto = () => ({ titolo: titolo.value.trim(), data: data.value || undefined }); let era = scritto();
  const f = foglio({ titolo: sub0 ? 'Argomento' : 'Nuovo argomento', corpo: h('div.modulo', null, titolo,
      h('div.gruppo', null, riga('Materia', matSel), riga('Giorno nel piano', data), h('div.tenue.piccolo', { style: { paddingBottom: '10px' } }, 'Con una data, l\'argomento compare nel calendario e conta per "in pari / in ritardo".'))),
    salva: () => {
      const metti = (v: { titolo?: string; data?: string }) => { if ('titolo' in v) titolo.value = v.titolo || ''; if ('data' in v) data.value = v.data || ''; };
      if (!titolo.value.trim()) { avviso('Scrivi l\'argomento'); return false; }
      if (suo) { if (!data.value) { avviso('Scegli il giorno: un argomento importato sta sempre nel piano.'); return false; } }
      const pk = corsoOra(pk0.id), mat = pk?.materie.find(m => m.m === matSel.value), x = suo ? Stato.prendi<InnestoRec>(suo.id) : sub0 && quale(mat);
      if (!pk) return nonCe('corso'); if (x === null) return cambiatoAltrove([sub0!.titolo]); if (sub0 && !x) return nonCe('argomento'); if (!mat) return nonCe('materia', true);
      if (x) {
        const ora = { titolo: x.titolo, data: x.data || undefined }, prima = { ...ora }, no = riportaCampi(era, scritto(), ora);
        if (no.length) { const v = scrittoQui(scritto(), no); era = prima; metti(ora); quiAvevi(v, metti); return cambiatoAltrove([[prima.titolo, no]]); }
        if (suo) { ImportaDrive.ritocca(x as InnestoRec, ora.titolo, ora.data!); return; }
        Object.assign(x, ora, { posizione: ora.data ? dataLunga(daYmd(ora.data)) : '' });
      }
      else {
        const { k, n } = numeroNuovo(mat);
        mat.sottostep.push({ k, n, titolo: titolo.value.trim(), posizione: data.value ? dataLunga(daYmd(data.value)) : '', data: data.value || undefined, microstep: [{ n: n + '.1', schede: [] }] });
        UI.studioSub = k;
      }
      salvaPacchetto(pk);
    },
    elimina: sub0 ? () => chiedi('Eliminare l\'argomento?', [{ testo: 'Elimina', valore: 'si', pericolo: true }], Studio.sigla(sub0.k) + ' · ' + sub0.titolo + '. ' + ImportaDrive.perdita(inn)).then(s => {
      // K-01: si toglie solo l'argomento scelto, anche se la chiave è doppia
      const ora = () => { const pk = corsoOra(pk0.id), m = pk?.materie.find(m => m.m === mat0!.m); return { pk, m, x: suo ? undefined : quale(m) }; };
      if (!s) return; if (ora().x === null) { cambiatoAltrove([sub0.titolo]); return; } UI.studioSub = null;
      ImportaDrive.eliminaImportati(inn, 'Argomento eliminato.', suo ? '' : pk0.id, suo ? undefined : () => {
        const { pk, m, x } = ora(), l = m?.sottostep || [], i = x ? l.indexOf(x) : 0, gemelli = x ? omonimiDi(m, x) : []; if (pk && x) { l.splice(i, 1); salvaPacchetto(pk); }
        return () => {   // «Annulla»: torna questo argomento, nel corso com'è adesso
          const p = corsoOra(pk0.id), m = p?.materie.find(y => y.m === mat0!.m); if (!p) return nonCe('corso'); if (!m) return nonCe('materia', true);
          if (x && !m.sottostep.some(y => y.k === x.k && y.titolo === x.titolo)) {
            // la chiave la tiene chi torna (la seguono memoria, appunti, mazzi e giorni del piano); chi intanto è nato altrove con la stessa ne prende una nuova
            const nuovo = m.sottostep.find(y => y.k === x.k && !gemelli.includes(y.titolo)); if (nuovo) { Object.assign(nuovo, numeroNuovo(m)); nuovo.microstep.forEach((y, j) => { y.n = nuovo.n + '.' + (j + 1); }); }
            m.sottostep.splice(i, 0, x); salvaPacchetto(p); } }; });
      f.chiudi();
    }) : undefined });
  if (!sub0) setTimeout(() => { if (!document.activeElement || document.activeElement === document.body) titolo.focus(); }, 50);
}

/** 16/12 (R4, peso di app.js): l'editor della scheda di un corso proprio sta in editor-scheda.js (07-editorscheda.ts), al primo tocco. */
function editorSchedaPropria(...a: Parameters<typeof EditorScheda.apri>): void { caricaChunk('editor-scheda.js', () => typeof EditorScheda !== 'undefined').then(() => EditorScheda.apri(...a)).catch((e: Error) => avviso(e.message)); }
