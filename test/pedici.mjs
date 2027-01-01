// 31/12 (N82): pedici e apici a schermo (07-pedici.ts). Quali scritte diventano formule e quali restano com'erano, in italiano e in inglese, di più materie;
// il testo della pagina (textContent) resta uguale a quello salvato; un testo storto non blocca la pagina. Lo schermo vero: test/pedici_schermo.py.
import ts from 'typescript'; import { readFileSync } from 'fs';
const F = new Function('esc', ts.transpile(readFileSync(new URL('../src/su-richiesta/07-pedici.ts', import.meta.url), 'utf8'), { target: 99 }) + '\nreturn Pedici;')();
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
const testo = x => x.replace(/<[^>]*>/g, '').replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&gt;/g, '>').replace(/&lt;/g, '<').replace(/&amp;/g, '&');
const vista = x => x.replace(/<i class="segno" aria-hidden="true">.*?<\/i>/g, '').replace(/<span class="solo-lettori">.*?<\/span>/g, '').replace(/<(\/?)su([bp])>/g, (_, a, b) => a ? ']' : b === 'b' ? '↓[' : '↑[');
let ko = 0, n = 0; const t = (c, m) => { n++; if (!c) { ko++; console.log(' FAIL ' + m); } };
const SI = { 'V_A − V_B = f − r·i': 'V↓[A] − V↓[B] = f − r·i', 'L\'energia E_m è zero': 'L&#39;energia E↓[m] è zero', 'x^2-1 e 3x^2 + 2x': 'x↑[2]-1 e 3x↑[2] + 2x', 'E = mc^2': 'E = mc↑[2]', '10^-3 mol': '10↑[-3] mol',
  'Na^+ e Cl^-': 'Na↑[+] e Cl↑[-]', 'H_2O, H_2SO_4, C_6H_12O_6': 'H↓[2]O, H↓[2]SO↓[4], C↓[6]H↓[12]O↓[6]', 'SO_4^2- e Ca^2+': 'SO↓[4]↑[2-] e Ca↑[2+]', '(NH_4)_2SO_4': '(NH↓[4])↓[2]SO↓[4]', 'm/s^2, 5 cm^3': 'm/s↑[2], 5 cm↑[3]',
  'v_max e K_m': 'v↓[max] e K↓[m]', 'the GDP_t of year t, PIL_0': 'the GDP↓[t] of year t, PIL↓[0]', 'log_2 x': 'log↓[2] x', '(a+b)^2': '(a+b)↑[2]', 'V_{max} e x^{n+1}': 'V↓[max] e x↑[n+1]', 'x_i^2, σ_x, R_0 = 3': 'x↓[i]↑[2], σ↓[x], R↓[0] = 3',
  'E_m.[p. 3]': 'E↓[m].[p. 3]', 'V_A/V_B < 1 & x_1,x_2': 'V↓[A]/V↓[B] &lt; 1 &amp; x↓[1],x↓[2]', 'V con pedice A meno V con pedice B, vale f': 'V↓[A] meno V↓[B], vale f', 'V subscript A and P with subscript t': 'V↓[A] and P↓[t]', 'v con pedice i, che': 'v↓[i], che' };
// 01/01 (N82, secondo giro, difetti trovati da D): il pedice alfanumerico intero dopo una sigla di due o piu maiuscole
// (5-HT_2A, non «5-HT₂A» con la A fuori), le sigle lunghe (GABA_A), e tre forme che NON sono formule: un pezzo che
// comincia con la barra, una parola Maiuscola+due minuscole davanti a una cifra (Liv_2), un pedice di quattro lettere o
// piu senza graffe (A_rossa, t_test). Casi di psichiatria, biologia, economia, fisica e statistica, in due lingue.
Object.assign(SI, {
  '5-HT_2A e 5-HT_1A': '5-HT\u2193[2A] e 5-HT\u2193[1A]', 'GABA_A': 'GABA\u2193[A]', 'NMDA_R e AMPA_R': 'NMDA\u2193[R] e AMPA\u2193[R]',
  'the D_2 receptor and D_4': 'the D\u2193[2] receptor and D\u2193[4]', 'Hb_A e Hb_F': 'Hb\u2193[A] e Hb\u2193[F]',
  'CO_2 e O_2 nel sangue': 'CO\u2193[2] e O\u2193[2] nel sangue', 'GDP_t, CPI_t and M_1': 'GDP\u2193[t], CPI\u2193[t] and M\u2193[1]',
  'PaO_2 e pCO_2 del paziente': 'PaO\u2193[2] e pCO\u2193[2] del paziente', 'SiO_2 e CaCl_2': 'SiO\u2193[2] e CaCl\u2193[2]',
  'NaOH_2, CaCO_3, KMnO_4, NaHCO_3': 'NaOH\u2193[2], CaCO\u2193[3], KMnO\u2193[4], NaHCO\u2193[3]', 'Fe_2O_3 e Na_2CO_3': 'Fe\u2193[2]O\u2193[3] e Na\u2193[2]CO\u2193[3]',
  'il recettore \u03b1_1A e \u03b2_2': 'il recettore \u03b1\u2193[1A] e \u03b2\u2193[2]', '\u03b3_3, \u0394_9, \u03bc_1 e \u03c3_x': '\u03b3\u2193[3], \u0394\u2193[9], \u03bc\u2193[1] e \u03c3\u2193[x]',
  'PIP_2 e PIP_3 nella trasduzione': 'PIP\u2193[2] e PIP\u2193[3] nella trasduzione',
  'la forza F_g e l\'energia E_k': 'la forza F\u2193[g] e l&#39;energia E\u2193[k]', 'R^2 = 0,81 e IC_95': 'R\u2191[2] = 0,81 e IC\u2193[95]',
});
const NO2 = ['docs/x_2/y', '../k_2/z', './a_1/b', '2A_bis', '3B_ter', 'HbA_1c', 'pH_7', '\u03b1_rossa', '\u03b2_lunga', 'JavaFX_2', 'Ca_v1.2', 'Na_v1.7', 'K_v7.2', 'il canale Ca_v1.2 del cuore', 'DSM-5', 'ICD-11', 'GLP-1', 'IL-6', 'COVID-19', 'V_total', 'p_0.05', '/var/x_1/y', 'la cartella /Users/x/Doc_1', 'Liv_2', 'Tom_2', 'Cap_3', 'Lez_2', 'Mod_4', 'Tab_1', 'Fig_2', 'Dott_Rossi', 'Prof_Bianchi',
  'A_rossa', 'b_lungo', 't_test', 'Box_grande', 'x_medio', 'alpha_grande', 'MAX_INT', 'API_KEY', 'N_MAX', 'MIN_VAL', 'HTTP_HOST', 'Alt_Gr', 'ATP_ase'];
for (const [a, b] of Object.entries(SI)) { const x = F.html(esc(a), true); t(vista(x) === b, a + ' → ' + vista(x) + ' (atteso ' + b + ')'); t(testo(x) === a, 'il testo nella pagina resta «' + a + '»: ' + testo(x)); }
for (const a of ['file_1.pdf', 'A_1.pdf', 'nome_cognome', 'img_1', 'IMG_2024.jpg', 'https://a.org/V_A_b?x_1=2', 'www.x.it/A_1', 'a@b_c.it', '`V_A`', 'snake_case_x', 'A_B_C', '10_000', '__init__', '_corsivo_', 'V e con pedice A', 'la lettera con pedice, poi', 'il pedice indica',
  'apri C:\\V_A', 'MAX_LEN', 'tasso_di_cambio', 'x_train_1', 'ID_utente', 'ID_user', 'DB_name', 'e_mail', 'parola^1', 'testo_a', 'V con pedice i valori', '^^', 'a_', 'numero_1', 'the letter with subscript is', 'articolo 3, comma 2']) t(F.html(esc(a), true) === esc(a), 'non si tocca: ' + a + ' → ' + F.html(esc(a), true));
for (const a of ['<code>x_1</code>', '<a href="https://x.org/A_1" target="_blank">qui</a>']) t(F.html(a) === a, 'codice e indirizzi di un link restano: ' + F.html(a));
t(F.html('V_{max}') === 'V<sub>max</sub>', 'quiz: le graffe non tornano nella pagina, le evidenziazioni salvate per posizione restano giuste');
for (const a of ['___' + 'aB1('.repeat(2e4), '1'.repeat(5e4) + '_', 'a.'.repeat(3e4) + '^', '(_'.repeat(3e4), '`_ '.repeat(3e4)]) { const da = performance.now(); F.html(a); const ms = performance.now() - da; t(ms < 1500, 'un testo storto non blocca: «' + a.slice(0, 9) + '…» ' + Math.round(ms) + ' ms'); }
for (const a of NO2) t(F.html(esc(a), true) === esc(a), 'resta com\'era: ' + a + ' → ' + F.html(esc(a), true));
console.log(ko ? ko + ' FALLITI su ' + n : 'TUTTO OK (' + n + ')'); process.exit(ko ? 1 : 0);
