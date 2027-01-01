// 31/12 (N82, dalla foto di una lezione): «V_A», «x^2», «H_2O», «SO_4^2-», «V con pedice A» si vedono con pedici e apici veri. Sta in studio-verifica.js: la
// lezione e i quiz lo hanno già, carte e appunti lo chiedono solo se serve (formule(), 07-carte.ts). Solo notazione, in italiano e in inglese, nessuna materia.
// Il testo salvato non cambia. A schermo il segno tolto resta nella pagina, nascosto: voce, evidenziazioni salvate per posizione e ricerche contano gli stessi
// caratteri di prima. Restano com'erano codice, indirizzi, file e nomi con il trattino basso (file_1.pdf, nome_cognome, ID_utente). Casi: test/pedici.mjs.
// 01/01 (secondo giro, difetti di D): il pedice e intero anche quando e alfanumerico, ma solo dopo una sigla di due o piu maiuscole
// (5-HT_2A, NMDA_R), perche in H_2O e H_2SO_4 la maiuscola dopo il pedice e un altro elemento; la base e una maiuscola con al piu una
// minuscola (Na, V) o una sigla tutta maiuscola (PIL, GABA), cosi Liv_2 e Tom_2 restano parole; il pedice di lettere e una maiuscola
// sola o al massimo tre minuscole, cosi A_rossa, t_test e N_MAX restano (prezzo dichiarato: V_total senza graffe si perde, V_{total} no);
// un pezzo che comincia con la barra e un percorso (/home/x_1/y), mentre V_A/V_B resta una formula. Restano indistinguibili dalla forma,
// e quindi cambiate, le scritte fatte come una formula: T_T, a_1 in una query, f_x(a), DSM_5, ICD_11. Limite noto, accettato da B l'1/1.
// Un pedice seguito da punto e cifra non si tocca: i canali ionici Ca_v1.2, Na_v1.7, K_v7.2 si vedrebbero con «v1» in basso e «.2»
// fuori, e un pedice a meta e peggio del testo grezzo (difetto trovato da D, 1/1). Restano invece formule PIP_2 e PIP_3, e
// restano ferme le sigle col trattino, che e come si scrivono davvero: DSM-5, ICD-11, GLP-1, IL-6, COVID-19.
const Pedici = (() => {
  // base: una lettera (anche con un numero davanti: 3x^2), una sigla con la maiuscola (Na, PIL), cifre o 2-3 lettere davanti a un esponente (10^-3, mc^2), una parentesi chiusa
  const P = '\\p{L}\\p{N}_^', E = '(?:(?<=\\p{Lu}{2}_)\\d{1,2}\\p{Lu}(?![\\p{L}\\d])|\\p{Lu}(?!\\p{L})|\\p{Ll}{1,3}\\d?|\\d{1,3})', APICE = '\\^(?:[+−-]?' + E + '(?:[+−-](?![' + P + '(]))?|[+−-])', S = '(?:_' + E + '(?:' + APICE + ')?|' + APICE + '(?:_' + E + ')?)';
  const BASE = '(?:(?<![' + P + '.])(?:\\(?(?:\\d*(?![aeio]_\\p{L}{4})\\p{L}|(?:\\p{Lu}\\p{Ll}?|\\p{Lu}{2,6}|log|lim)(?!_\\p{L}{2})|\\p{L}{2,3}(?=\\^[+−-]?\\d))|\\d+(?=\\^))|(?<=\\S)\\)(?=\\^|_\\d))';
  // ogni ripetizione ha un tetto e gli indirizzi si cercano solo da inizio parola: un testo storto non blocca la pagina
  const SALTA = '<code>.*?<\\/code>|<[^>]*>|`[^`]*`|(?<![^\\s>])\\/[^\\s<]*|(?<![^\\s>])[^\\s<]*(?::\\/\\/|www\\.|@|\\\\|\\.\\p{Ll}[\\p{Ll}\\d]{1,3}(?![\\p{L}\\d]))[^\\s<]*';
  const PAROLE = '(?<![' + P + "'’;])(?![aeioè] )\\p{L}(?: con| with)? (?:pedice|subscript) (?:\\p{Lu}|[b-df-hj-np-z]|[aeio](?=\\s*(?:[,.;:)=+−]|$))|\\d{1,3}|max|min)(?![" + P + "'’])";
  const RE = RegExp('(' + SALTA + ')|' + BASE + S + '(?:(?:\\p{Lu}\\p{Ll}?|[\\d()]){1,6}' + S + '){0,8}(?:\\p{Lu}\\p{Ll}?){0,4}(?![' + P + ']|\\.[\\p{L}\\d])|' + PAROLE, 'gu');
  const SEGNO = RegExp('([_^])([+−-]?' + E + '[+−-]?|[+−-])', 'gu'), su = (k: string, y: string) => k === '_' ? '<sub>' + y + '</sub>' : '<sup>' + y + '</sup>';
  /** Da testo già passato da esc() (o da md()) a HTML. `segni`: anche le graffe di V_{max} restano nascoste nella pagina (lezione); i quiz le hanno sempre tolte. */
  const html = (s: string, segni?: boolean) => !/[_^]|pedice|subscript/.test(s) ? s
    : s.replace(RE, (x, salta?: string) => salta ? x : / /.test(x) ? x.replace(/^(\S)( .* )(\S+)$/, '$1<span class="solo-lettori">$2</span><sub>$3</sub>') : x.replace(SEGNO, (_, k, y) => '<i hidden>' + k + '</i>' + su(k, y)))
      .replace(/([_^])\{([^{}]*)\}/g, (_, k, y) => segni ? '<i hidden>' + k + '{</i>' + su(k, y) + '<i hidden>}</i>' : su(k, y));
  /** Il testo di una lezione, da mettere nella pagina. */
  const nodi = (s: string): Node | string => { const e = esc(s), x = html(e, true); return x === e ? s : document.createRange().createContextualFragment(x); };
  /** Carte e appunti disegnati prima che questo file arrivasse. */
  const pagina = () => document.querySelectorAll('.carta-faccia,.carta-risposta,.carta-anteprima,.ap-pezzo').forEach(el => {
    const w = document.createTreeWalker(el, 4 /* SHOW_TEXT */), a: Text[] = []; for (let n: Node | null; (n = w.nextNode());) if (!n.parentElement!.closest('code,sub,sup,a,textarea')) a.push(n as Text);
    for (const n of a) { const x = nodi(n.data); if (typeof x !== 'string') n.replaceWith(x); } });
  return { html, nodi, pagina };
})();
