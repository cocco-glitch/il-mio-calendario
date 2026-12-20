// app.js dei casi di test/chunk_guardie_casi.mjs: un caso per rilievo della revisione di b6f90df (19/12)
function caricaChunk(file: string, pronto: () => boolean): Promise<void> { return pronto() ? Promise.resolve() : Promise.reject(new Error(file)); }
const pa = () => typeof OK3a !== 'undefined';

// 3. .finally(cb): cb gira anche se il caricamento fallisce. then(a, b): la promessa che ne esce si risolve anche dal ramo d'errore.
caricaChunk('a.js', pa).finally(() => G3f.x());
caricaChunk('a.js', pa).then(() => 0, () => 0).then(() => G3t.x());
caricaChunk('a.js', pa).finally(() => 0).then(() => OK3a.x());   // finally lascia passare il rifiuto: dopo, il chunk c'è
caricaChunk('a.js', pa).then(() => OK3b.x());

// 4. una funzione garantisce solo ciò che garantiscono TUTTI i suoi return
function carica4(ok: boolean) { if (ok) return caricaChunk('a.js', pa); return Promise.resolve(); }
carica4(true).then(() => G4.x());
function carica4ok() { return caricaChunk('a.js', pa); }
carica4ok().then(() => OK4.x());

// 5. un await dentro un if non garantisce il resto del blocco
async function f5(x: boolean) { if (x) await caricaChunk('a.js', pa); G5.x(); }
async function f5ok() { await caricaChunk('a.js', pa); OK5.x(); }
void f5(true); void f5ok();

// 6. ricorsione mutua: il risultato di r6 calcolato mentre q6 è in corso non si salva (perde il chiamante q6, senza guardia)
function q6() { H6.x(); r6(); }
function r6() { if (Math.random() < 0) q6(); G6.x(); }
caricaChunk('a.js', pa).then(() => r6());
q6();

// 7. caricaChunk con l'argomento non letterale: b.js si carica anche senza a.js, quindi b non dipende da a
const carica7 = (n: string) => caricaChunk(n, () => true);
caricaChunk('a.js', pa).then(() => caricaChunk('b.js', () => typeof usaB !== 'undefined'));
void carica7('b.js');

// 8. chiamanti che l'indice non vede: la funzione passata in un oggetto ({ f8 }, abbreviato) o presa con un indice (O['g']),
//    poi chiamata senza il chunk. f8ok ha solo il chiamante col chunk.
function f8() { G8.x(); }
function f8ok() { OK8.x(); }
function g8() { G8b.x(); }
caricaChunk('a.js', pa).then(() => { f8(); f8ok(); g8(); });
const T8 = { f8, g8 }; T8.f8(); T8['g8']();

// 9. un catch che rilancia non protegge: l'errore esce lo stesso
function f9() { try { G9.x(); } catch (e) { throw e; } }
function f9ok() { try { OK9.x(); } catch (_) { return; } }
f9(); f9ok();
