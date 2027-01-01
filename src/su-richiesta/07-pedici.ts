// 31/12 (N82, dalla foto di una lezione): «V_A», «x^2», «H_2O», «SO_4^2-», «V con pedice A» si vedono con pedici e apici veri. Sta in studio-verifica.js: la
// lezione e i quiz lo hanno già, carte e appunti lo chiedono solo se serve (formule(), 07-carte.ts). Solo notazione, in italiano e in inglese, nessuna materia.
// Il testo salvato non cambia. A schermo il segno tolto resta nella pagina, nascosto: voce, evidenziazioni salvate per posizione e ricerche contano gli stessi
// caratteri di prima. Restano com'erano codice, indirizzi, file e nomi con il trattino basso (file_1.pdf, nome_cognome, ID_utente). Casi: test/pedici.mjs.
// 01/01 (giri 2 e 3, difetti trovati da D). Che cosa diventa formula, e perché:
// · il pedice è intero anche quando è alfanumerico, ma solo dopo una sigla di due o più maiuscole (5-HT_2A, NMDA_R) o dopo una
//   lettera greca (α_1A, β_2): in H_2O e H_2SO_4 la base è una maiuscola sola e ciò che segue il pedice è un altro elemento;
// · la base è una maiuscola con al più una minuscola (Na, V), una sigla tutta maiuscola (PIL, GABA), oppure una catena di due o
//   più pezzi «maiuscola con al più una minuscola», con una minuscola facoltativa davanti, se il pedice è di sole cifre e finisce
//   la parola: PaO_2, SiO_2, pCO_2, CaCl_2, NaOH_2, CaCO_3, KMnO_4. Liv_2, Tom_2 e Cap_3 restano parole, perché hanno due
//   minuscole di fila; HbA_1c resta grezza, perché il pedice «1c» non è di sole cifre e a metà sarebbe peggio;
// · il pedice di lettere è una maiuscola sola o al massimo tre minuscole: A_rossa, t_test, N_MAX e α_rossa restano;
// · una base fatta di cifre più una lettera vale solo davanti a un esponente o a un pedice di un carattere: 3x^2 sì, 2A_bis no;
// · non si tocca un pedice seguito da punto e cifra: i canali ionici Ca_v1.2, Na_v1.7, K_v7.2 si vedrebbero con «v1» in basso e
//   «.2» fuori, e un pedice a metà è peggio del testo grezzo;
// · è un percorso, e resta com'è, un pezzo che comincia con una barra o con un punto, o che ha due barre: /home/x_1/y,
//   docs/x_2/y, ../k_2/z. V_A/V_B ha una barra sola in mezzo e resta una formula.
// LIMITE NOTO (sì scritto di B, 1/1): restano indistinguibili dalla forma, e vengono cambiate, le scritte fatte come una formula.
// Sono di tre tipi: lettera con pedice breve (T_T, a_1 in una query, f_x(a)); sigla tutta maiuscola più cifre (DSM_5, ICD_11, che
// nei libri si scrivono col trattino: DSM-5, ICD-11, e col trattino restano ferme); sigla mista più cifre (PhD_1, iOS_15,
// LaTeX_2, MoMA_1), che ha la forma identica di PaO_2 e CaCO_3. Prezzo accettato: «sigla + cifra» serve a PIP_2, PIP_3, PIL_0,
// CPI_t, IC_95 e a tutta la chimica, e vale più di quei nomi, che col trattino basso non si scrivono quasi mai.
const Pedici = (() => {
  // base: una lettera (anche con un numero davanti: 3x^2), una sigla con la maiuscola (Na, PIL), cifre o 2-3 lettere davanti a un esponente (10^-3, mc^2), una parentesi chiusa
  const P = '\\p{L}\\p{N}_^', E = '(?:(?<=(?:\\p{Lu}{2}|\\p{Script=Greek})_)\\d{1,2}\\p{Lu}(?![\\p{L}\\d])|\\p{Lu}(?!\\p{L})|\\p{Ll}{1,3}\\d?|\\d{1,3})', APICE = '\\^(?:[+−-]?' + E + '(?:[+−-](?![' + P + '(]))?|[+−-])', S = '(?:_' + E + '(?:' + APICE + ')?|' + APICE + '(?:_' + E + ')?)';
  const BASE = '(?:(?<![' + P + '.])(?:\\(?(?:\\d+\\p{L}(?=\\^|_[\\p{L}\\d](?![\\p{L}\\d]))|(?![aeio]_\\p{L}{4})\\p{L}|\\p{Ll}?(?:\\p{Lu}\\p{Ll}?){2,}(?=_\\d+(?![\\p{L}\\d]))|(?:\\p{Lu}\\p{Ll}?|\\p{Lu}{2,6}|log|lim)(?!_\\p{L}{2})|\\p{L}{2,3}(?=\\^[+−-]?\\d))|\\d+(?=\\^))|(?<=\\S)\\)(?=\\^|_\\d))';
  // ogni ripetizione ha un tetto e gli indirizzi si cercano solo da inizio parola: un testo storto non blocca la pagina
  const SALTA = '<code>.*?<\\/code>|<[^>]*>|`[^`]*`|(?<![^\\s>])(?:[.\\/]|[^\\s<]*\\/[^\\s<]*\\/)[^\\s<]*|(?<![^\\s>])[^\\s<]*(?::\\/\\/|www\\.|@|\\\\|\\.\\p{Ll}[\\p{Ll}\\d]{1,3}(?![\\p{L}\\d]))[^\\s<]*';
  const PAROLE = '(?<![' + P + "'’;])(?![aeioè] )\\p{L}(?: con| with)? (?:pedice|subscript) (?:\\p{Lu}|[b-df-hj-np-z]|[aeio](?=\\s*(?:[,.;:)=+−]|$))|\\d{1,3}|max|min)(?![" + P + "'’])";
  const RE = RegExp('(' + SALTA + ')|' + BASE + S + '(?:(?:\\p{Lu}\\p{Ll}?|[\\d()]){1,6}' + S + '){0,8}(?:\\p{Lu}\\p{Ll}?){0,4}(?![' + P + ']|\\.[\\p{L}\\d])|' + PAROLE, 'gu');
  const SEGNO = RegExp('([_^])([+−-]?' + E + '[+−-]?|[+−-])', 'gu'), su = (k: string, y: string) => k === '_' ? '<sub>' + y + '</sub>' : '<sup>' + y + '</sup>';
  /* 1/1: il segno sta nella pagina ma non si vede. Non `hidden`, che è display:none: il browser non copia ciò che non disegna,
     e «10^6» copiato diventava «106», un numero falso (115 testi su 260, misura di D). Con font-size 0 la selezione lo prende.
     Non è `.solo-lettori`, che serve al contrario: quella si fa leggere dai lettori di schermo, questa tace. */
  const SG = '<i class="segno" aria-hidden="true">', FS = '</i>';
  /** Da testo già passato da esc() (o da md()) a HTML. `segni`: anche le graffe di V_{max} restano nascoste nella pagina (lezione); i quiz le hanno sempre tolte. */
  const html = (s: string, segni?: boolean) => !/[_^]|pedice|subscript/.test(s) ? s
    : s.replace(RE, (x, salta?: string) => salta ? x : / /.test(x) ? x.replace(/^(\S)( .* )(\S+)$/, '$1<span class="solo-lettori">$2</span><sub>$3</sub>') : x.replace(SEGNO, (_, k, y) => SG + k + FS + su(k, y)))
      .replace(/([_^])\{([^{}]*)\}/g, (_, k, y) => segni ? SG + k + '{' + FS + su(k, y) + SG + '}' + FS : su(k, y));
  /** Il testo di una lezione, da mettere nella pagina. */
  const nodi = (s: string): Node | string => { const e = esc(s), x = html(e, true); return x === e ? s : document.createRange().createContextualFragment(x); };
  /** Carte e appunti disegnati prima che questo file arrivasse. */
  const pagina = () => document.querySelectorAll('.carta-faccia,.carta-risposta,.carta-anteprima,.ap-pezzo').forEach(el => {
    const w = document.createTreeWalker(el, 4 /* SHOW_TEXT */), a: Text[] = []; for (let n: Node | null; (n = w.nextNode());) if (!n.parentElement!.closest('code,sub,sup,a,textarea')) a.push(n as Text);
    for (const n of a) { const x = nodi(n.data); if (typeof x !== 'string') n.replaceWith(x); } });
  return { html, nodi, pagina };
})();
