// 31/12 (N82): pedici e apici a schermo (07-pedici.ts). Quali scritte diventano formule e quali restano com'erano, in italiano e in inglese, di più materie;
// il testo della pagina (textContent) resta uguale a quello salvato; un testo storto non blocca la pagina. Lo schermo vero: test/pedici_schermo.py.
import ts from 'typescript'; import { readFileSync } from 'fs';
const F = new Function('esc', ts.transpile(readFileSync(new URL('../src/su-richiesta/07-pedici.ts', import.meta.url), 'utf8'), { target: 99 }) + '\nreturn Pedici;')();
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
const testo = x => x.replace(/<[^>]*>/g, '').replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&gt;/g, '>').replace(/&lt;/g, '<').replace(/&amp;/g, '&');
const vista = x => x.replace(/<i hidden>.*?<\/i>/g, '').replace(/<span class="solo-lettori">.*?<\/span>/g, '').replace(/<(\/?)su([bp])>/g, (_, a, b) => a ? ']' : b === 'b' ? '↓[' : '↑[');
let ko = 0, n = 0; const t = (c, m) => { n++; if (!c) { ko++; console.log(' FAIL ' + m); } };
const SI = { 'V_A − V_B = f − r·i': 'V↓[A] − V↓[B] = f − r·i', 'L\'energia E_m è zero': 'L&#39;energia E↓[m] è zero', 'x^2-1 e 3x^2 + 2x': 'x↑[2]-1 e 3x↑[2] + 2x', 'E = mc^2': 'E = mc↑[2]', '10^-3 mol': '10↑[-3] mol',
  'Na^+ e Cl^-': 'Na↑[+] e Cl↑[-]', 'H_2O, H_2SO_4, C_6H_12O_6': 'H↓[2]O, H↓[2]SO↓[4], C↓[6]H↓[12]O↓[6]', 'SO_4^2- e Ca^2+': 'SO↓[4]↑[2-] e Ca↑[2+]', '(NH_4)_2SO_4': '(NH↓[4])↓[2]SO↓[4]', 'm/s^2, 5 cm^3': 'm/s↑[2], 5 cm↑[3]',
  'v_max e K_m': 'v↓[max] e K↓[m]', 'the GDP_t of year t, PIL_0': 'the GDP↓[t] of year t, PIL↓[0]', 'log_2 x': 'log↓[2] x', '(a+b)^2': '(a+b)↑[2]', 'V_{max} e x^{n+1}': 'V↓[max] e x↑[n+1]', 'x_i^2, σ_x, R_0 = 3': 'x↓[i]↑[2], σ↓[x], R↓[0] = 3',
  'E_m.[p. 3]': 'E↓[m].[p. 3]', 'V_A/V_B < 1 & x_1,x_2': 'V↓[A]/V↓[B] &lt; 1 &amp; x↓[1],x↓[2]', 'V con pedice A meno V con pedice B, vale f': 'V↓[A] meno V↓[B], vale f', 'V subscript A and P with subscript t': 'V↓[A] and P↓[t]', 'v con pedice i, che': 'v↓[i], che' };
for (const [a, b] of Object.entries(SI)) { const x = F.html(esc(a), true); t(vista(x) === b, a + ' → ' + vista(x) + ' (atteso ' + b + ')'); t(testo(x) === a, 'il testo nella pagina resta «' + a + '»: ' + testo(x)); }
for (const a of ['file_1.pdf', 'A_1.pdf', 'nome_cognome', 'img_1', 'IMG_2024.jpg', 'https://a.org/V_A_b?x_1=2', 'www.x.it/A_1', 'a@b_c.it', '`V_A`', 'snake_case_x', 'A_B_C', '10_000', '__init__', '_corsivo_', 'V e con pedice A', 'la lettera con pedice, poi', 'il pedice indica',
  'C' + ':\\V_A', 'MAX_LEN', 'tasso_di_cambio', 'x_train_1', 'ID_utente', 'ID_user', 'DB_name', 'e_mail', 'parola^1', 'testo_a', 'V con pedice i valori', '^^', 'a_', 'numero_1', 'the letter with subscript is', 'articolo 3, comma 2']) t(F.html(esc(a), true) === esc(a), 'non si tocca: ' + a + ' → ' + F.html(esc(a), true));
for (const a of ['<code>x_1</code>', '<a href="https://x.org/A_1" target="_blank">qui</a>']) t(F.html(a) === a, 'codice e indirizzi di un link restano: ' + F.html(a));
t(F.html('V_{max}') === 'V<sub>max</sub>', 'quiz: le graffe non tornano nella pagina, le evidenziazioni salvate per posizione restano giuste');
for (const a of ['___' + 'aB1('.repeat(2e4), '1'.repeat(5e4) + '_', 'a.'.repeat(3e4) + '^', '(_'.repeat(3e4), '`_ '.repeat(3e4)]) { const da = performance.now(); F.html(a); const ms = performance.now() - da; t(ms < 1500, 'un testo storto non blocca: «' + a.slice(0, 9) + '…» ' + Math.round(ms) + ' ms'); }
console.log(ko ? ko + ' FALLITI su ' + n : 'TUTTO OK (' + n + ')'); process.exit(ko ? 1 : 0);
