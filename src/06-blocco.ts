// 06-blocco.ts — 23/12 (scelta dell'utente): blocco facoltativo, spento all'inizio. Dopo 14 giorni senza un accesso a Google riuscito la PWA nasconde i dati
// e chiede di entrare. Serve per un telefono perso o rubato a cui si è chiusa la sessione Google: lì «Scollega subito» (S1) non arriva più.
// È una barriera nell'app, NON una cifratura: chi sa usare gli strumenti del browser arriva ai dati, e se la sessione Google è ancora aperta si entra.
// Non cancella niente. Solo PWA con account collegato: mai in Claude, mai per l'ospite. Sta in app.js: deve valere anche se un chunk non si carica.
// Orologio: `v` = l'ora più avanti mai vista qui. Portarlo indietro non allunga i 14 giorni; indietro di oltre un giorno chiede subito di entrare.
// Test: blocco_accesso.py
const Blocco = (() => {
  const G = 864e5, GIORNI = 14, K = 'imc-blocco';
  type Orario = { /** ultimo accesso riuscito */ a: number; v: number; /** giorno dell'ultimo preavviso */ d?: string };
  let chiuso = false, svuotato = (): void => { /* solo a schermata bloccata */ };
  const scrivi = (o: Orario): void => { try { localStorage.setItem(K, JSON.stringify(o)); } catch (_) { /* privata */ } };
  function leggi(): Orario {
    let o: Orario | null = null; try { o = JSON.parse(localStorage.getItem(K) || 'null'); } catch (_) { /* rovinato: si riparte */ }
    if (!o || !(o.a > 0) || !(o.v > 0)) scrivi(o = { a: Drive.stato.ultimoSync || Date.now(), v: Date.now() });
    return o;
  }
  const acceso = (): boolean => !IN_ARTEFATTO && !!Drive.stato.email && !!(imp() as { blocco14?: boolean }).blocco14;
  /** Giorni che mancano; 0 = si chiede di entrare. */
  function mancano(): number {
    const o = leggi(), ora = Date.now(); if (ora < o.v - G) return 0;
    if (ora > o.v + 6e5) scrivi({ ...o, v: ora });
    return Math.max(0, GIORNI - Math.floor((Math.max(ora, o.v) - o.a) / G));
  }
  /** Una sincronizzazione riuscita: Google ha riconosciuto l'account. */
  function entrato(): void { if (IN_ARTEFATTO) return; scrivi({ a: Date.now(), v: Date.now() }); if (chiuso) location.reload(); }
  function mostra(): void {
    const n = Drive.nonSpediti(Drive.stato.email), stato = h('p.tenue', { role: 'status' });
    chiuso = true; Drive.precarica();
    const titolo = h('h1', { tabIndex: -1 }, 'Entra con Google'), m = h('main.pagina', { style: { maxWidth: '32rem', margin: '0 auto', padding: '3rem 1rem' } }, h('section.card', null,
      titolo,
      h('p', null, 'Su questo dispositivo non c’è un accesso a Google riuscito da ' + GIORNI + ' giorni, oppure l’orologio è tornato indietro. I tuoi dati sono nascosti, non cancellati.'),
      n ? h('p', { 'data-non-inviate': '' }, h('b', null, n + (n === 1 ? ' modifica non è ancora' : ' modifiche non sono ancora') + ' su Drive.'), n === 1 ? ' Parte appena entri.' : ' Partono appena entri.') : null,
      h('button.btn', { type: 'button', onclick: () => { stato.textContent = navigator.onLine === false ? 'Serve internet per entrare.' : 'Se la finestra di Google non si apre, tocca di nuovo.'; if (Drive.stato.sync !== 'incorso') Drive.cambia('attesa'); Drive.login(); } }, 'Entra con Google'), stato));
    const pulisci = () => { for (const x of Array.from(document.body.children)) if (x !== m && !/^(LINK|STYLE|SCRIPT)$/.test(x.tagName)) x.remove(); };
    document.body.append(m); pulisci(); new MutationObserver(pulisci).observe(document.body, { childList: true });   // anche avvisi, fogli e Wind arrivati dopo
    titolo.focus();   // chi usa un lettore dello schermo sente subito dov'è: il fuoco restava sulla pagina che non c'è più
    let detto = false;
    svuotato = () => {   // scollegato da un altro dispositivo mentre era bloccato: «nascosti, non cancellati» sarebbe falso
      if (detto) return; detto = true; titolo.textContent = 'Dispositivo scollegato';
      titolo.parentElement!.replaceChildren(titolo, h('p', null, 'È stato scollegato dal tuo account: qui i dati sono stati cancellati.'), h('button.btn', { type: 'button', onclick: () => location.reload() }, 'Riapri l’app')); titolo.focus();
    };
    Drive.ascolta(() => {
      if (!Drive.stato.email) { svuotato(); return; }
      if (Drive.stato.sync !== 'incorso' && Drive.stato.messaggio) stato.textContent = Drive.stato.messaggio;
    });
  }
  /** Vero se i dati vanno nascosti: chi disegna si ferma. Nei 3 giorni prima avvisa, una volta al giorno. */
  function ferma(): boolean {
    if (chiuso) return true; if (!acceso()) return false;
    const m = mancano(); if (!m) { mostra(); return true; }
    const o = leggi(), oggi = ymd(new Date());
    if (m <= 3 && o.d !== oggi) { scrivi({ ...o, d: oggi }); avviso((m === 1 ? 'Da domani' : 'Fra ' + m + ' giorni') + ' l’app ti chiederà di entrare con Google. Fallo ora, finché hai internet.', 12000, undefined, [{ testo: 'Entra', fn: () => Drive.login() }]); }
    return false;
  }
  async function accendi(si: boolean): Promise<void> { if (si) scrivi({ a: Date.now(), v: Date.now() }); await Stato.salva({ ...imp(), blocco14: si } as Rec); }
  return { ferma, entrato, acceso, accendi, /** I dati di qui non ci sono più. */ svuotato: () => svuotato() };
})();
