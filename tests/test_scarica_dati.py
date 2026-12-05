"""Profilo · «Scarica i miei dati» (05/12/2026): backup JSON dell'account per Google Drive, creato nel browser (Blob + download).

Solo lettura con la sessione già aperta (client Supabase della pagina, RLS): righe complete di wallet_posizioni e wallet_movimenti,
metadati dell'utente (capitale, aliquota, capitale della strategia) senza email; id dell'utente, non l'email. Demo: dati finti con
«demo» nel nome. Non connesso: il pulsante dice cosa fare. Errore di rete: messaggio chiaro e nessun file.
Stesso finto Supabase di tests/test_wallet_b.py, con un id sull'utente e un interruttore per simulare la rete giù."""
import json
import unittest

from tests.test_wallet_b import Base, posizione

# dopo il finto Supabase di test_wallet_b: id sull'utente, sessione assente con window.__anon, letture in errore con window.__ko
EXTRA = """(() => { const cc = window.supabase.createClient; window.supabase.createClient = (...a) => { const c = cc(...a), g = c.auth.getSession, f = c.from;
  c.auth.getSession = async () => { if (window.__anon) return { data: { session: null } }; const r = await g(); r.data.session.user.id = "u-123"; return r; };
  c.from = t => { const x = f(t), s = x.select; x.select = (...q) => window.__ko ? { order: async () => ({ data: null, error: { message: "TypeError: Failed to fetch" } }) } : s(...q); return x; };
  return c; }; })();"""
# come il vero supabase-js: costruttore di query con order/range e al massimo 1.000 righe per risposta (max_rows del server), conteggio
# esatto; window.__koPag = n: la pagina che parte dalla riga n risponde con un errore di rete
PAGINE = """(() => { const cc = window.supabase.createClient; window.supabase.createClient = (...a) => { const c = cc(...a), f = c.from;
  window.__richieste = [];
  c.from = t => { if (!/^wallet_/.test(t)) return f(t); const x = f(t);
    x.select = (cols, o) => { const st = { ord: [], a: 0, b: null }, q = {
      order(k) { st.ord.push(k); return q; }, range(a, b) { st.a = a; st.b = b; return q; },
      then(ok, ko) { window.__richieste.push([t, st.a]);
        if (window.__koPag != null && st.a === window.__koPag) return Promise.resolve({ data: null, error: { message: "TypeError: Failed to fetch" } }).then(ok, ko);
        const T = window.__db[t].slice().sort((p, r) => st.ord.reduce((v, k) => v || (p[k] < r[k] ? -1 : p[k] > r[k] ? 1 : 0), 0));
        const fine = Math.min(st.b == null ? T.length - 1 : st.b, st.a + 999);
        return Promise.resolve({ data: T.slice(st.a, fine + 1).map(r => Object.assign({}, r)), count: o && o.count ? T.length : null, error: null }).then(ok, ko); } };
      return q; };
    return x; };
  return c; }; })();"""
N_MOV = 2345
META = {"capitale": 12500, "aliquota": 26, "strategia": {"cap": 20000, "btc": 60}, "email": "prova@example.org"}


class ScaricaDati(Base):
    def apri(self, q="", init=""):
        P1 = posizione("BTC", lato="short", leva=3, prezzo=65000.0, quantita=0.2, margine=4333.0, strategia="W3.2", i=1)
        P2 = posizione("SOL", prezzo=140.0, quantita=10.0, margine=280.0, i=2)
        pg = self.pagina(q, vista="profilo", pos=[P1, P2], meta=dict(META), init=EXTRA + init)
        self.scaricati = []
        pg.on("download", lambda d: self.scaricati.append(d))
        return pg

    def scarica(self, pg):
        pg.wait_for_selector("#prJson:not([disabled])", timeout=5000)
        self.assertEqual(pg.inner_text("#prJson").strip(), "Scarica i miei dati")
        with pg.expect_download(timeout=5000) as d:
            pg.click("#prJson")
        return d.value

    def test_contenuto_del_file(self):
        pg = self.apri()
        self.assertIn("Copia dei tuoi dati del Wallet e del capitale. Conservala in un posto sicuro (es. Google Drive).", pg.inner_text("#prDatiB"))
        d = self.scarica(pg)
        self.assertEqual(d.suggested_filename, "radar-dati-2026-12-04.json")
        txt = open(d.path(), encoding="utf-8").read()
        j = json.loads(txt)
        self.assertEqual(list(j), ["versione", "creato", "utente", "wallet_posizioni", "wallet_movimenti", "profilo"])
        self.assertEqual(j["versione"], 1)
        self.assertEqual(j["creato"], "2026-12-04T14:34:20.000Z")
        self.assertEqual(j["utente"], "u-123")
        db = pg.evaluate("window.__db")
        self.assertEqual(j["wallet_posizioni"], db["wallet_posizioni"])                     # righe complete, tutti i campi
        self.assertEqual(j["wallet_movimenti"], db["wallet_movimenti"])
        self.assertEqual(len(j["wallet_posizioni"]), 2)
        self.assertEqual(set(j["wallet_posizioni"][0]), {"id", "asset", "lato", "mercato", "leva", "exchange", "strategia", "segnale_data", "stato", "note", "created_at"})
        self.assertEqual(j["profilo"], {"capitale": 12500, "aliquota": 26, "strategia": {"cap": 20000, "btc": 60}})
        self.assertNotIn("prova@example.org", txt)                                           # niente email
        pg.wait_for_selector("#prJsonMsg:not([hidden])")
        self.assertIn("Scaricato radar-dati-2026-12-04.json: 2 posizioni, 2 movimenti.", pg.inner_text("#prJsonMsg"))
        self.assertEqual(self.errs, [])

    def test_demo(self):
        pg = self.pagina("?demo=1", vista="profilo")
        self.scaricati = []
        pg.evaluate("m => Object.assign(R, m)", {"weekly": {"signal_date": "2026-11-15", "entry": "2026-11-16"}})
        d = self.scarica(pg)
        self.assertEqual(d.suggested_filename, "radar-dati-demo-2026-12-04.json")
        j = json.loads(open(d.path(), encoding="utf-8").read())
        self.assertEqual(j["utente"], "demo")
        self.assertEqual(len(j["wallet_posizioni"]), 4)
        self.assertEqual(len(j["wallet_movimenti"]), 6)
        self.assertEqual(j["profilo"]["capitale"], 10000)
        self.assertNotIn("email", j["profilo"])
        self.assertIn("dati finti", pg.inner_text("#prDatiB"))
        self.assertEqual(self.errs, [])

    def test_non_connesso(self):
        pg = self.apri(init="window.__anon = true;")
        pg.wait_for_selector("#prJson", state="attached", timeout=5000)   # con AUTH_GATE la schermata di accesso copre la pagina
        pg.wait_for_timeout(300)
        self.assertEqual(pg.text_content("#prJson").strip(), "Accedi per scaricare")
        self.assertTrue(pg.is_disabled("#prJson"))
        self.assertIn("Accedi al tuo account (dal Wallet) per scaricare la copia dei tuoi dati.", pg.text_content("#prDatiB"))
        self.assertEqual(self.scaricati, [])
        self.assertEqual(self.errs, [])

    def test_errore_di_rete_nessun_file(self):
        pg = self.apri()
        pg.wait_for_selector("#prJson:not([disabled])", timeout=5000)
        pg.evaluate("window.__ko = true")
        pg.click("#prJson")
        pg.wait_for_selector("#prJsonMsg.err:not([hidden])", timeout=5000)
        self.assertEqual(pg.inner_text("#prJsonMsg").strip(), "Connessione non riuscita. Controlla la rete e riprova. Nessun file salvato.")
        pg.wait_for_timeout(300)
        self.assertEqual(self.scaricati, [])                                                  # nessun file parziale
        self.assertFalse(pg.is_disabled("#prJson"))                                           # si può riprovare
        pg.evaluate("window.__ko = false")
        d = self.scarica(pg)
        self.assertEqual(len(json.loads(open(d.path(), encoding="utf-8").read())["wallet_movimenti"]), 2)
        self.assertNotIn("err", pg.get_attribute("#prJsonMsg", "class"))
        self.assertEqual(self.errs, [])


class Pagine(Base):
    """Più di 1.000 righe: il Wallet e il backup le leggono tutte, a pagine; una pagina in errore non lascia dati parziali."""
    scarica = ScaricaDati.scarica

    def apri_molti(self, vista="profilo"):
        P, M = posizione("BTC", lato="short", leva=3, prezzo=65000.0, quantita=0.001, margine=21.7, strategia="W3.2", i=1)
        movs = [dict(M, id=f"m{k:05d}", tipo="ingresso" if k == 0 else "aggiunta", data=f"2026-12-01T09:{k // 60 % 60:02d}:{k % 60:02d}Z") for k in range(N_MOV)]
        pg = self.pagina(vista=vista, pos=[(P, movs[0])], meta=dict(META), init=EXTRA + PAGINE + f"window.__db.wallet_movimenti = {json.dumps(movs)};")
        self.scaricati = []
        pg.on("download", lambda d: self.scaricati.append(d))
        return pg

    def test_backup_con_2345_movimenti(self):
        pg = self.apri_molti()
        d = self.scarica(pg)
        j = json.loads(open(d.path(), encoding="utf-8").read())
        self.assertEqual(len(j["wallet_movimenti"]), N_MOV)
        self.assertEqual(len({m["id"] for m in j["wallet_movimenti"]}), N_MOV)                    # nessuna riga doppia o persa
        self.assertEqual(len(j["wallet_posizioni"]), 1)
        self.assertEqual(sorted(a for t, a in pg.evaluate("window.__richieste") if t == "wallet_movimenti"), [0, 1000, 2000])
        self.assertEqual(self.errs, [])

    def test_wallet_con_2345_movimenti(self):
        pg = self.apri_molti(vista="wallet")
        n = pg.evaluate("window.WalletAPI.rows().then(r => r.mov.length)")
        self.assertEqual(n, N_MOV)
        self.assertIn("2,345", pg.inner_text("#waOpen"))                     # quantità BTC = 2.345 × 0,001
        self.assertEqual(self.errs, [])

    def test_pagina_in_errore_nessun_file(self):
        pg = self.apri_molti()
        pg.wait_for_selector("#prJson:not([disabled])", timeout=5000)
        pg.evaluate("window.__koPag = 2000")
        pg.click("#prJson")
        pg.wait_for_selector("#prJsonMsg.err:not([hidden])", timeout=5000)
        self.assertIn("Nessun file salvato.", pg.inner_text("#prJsonMsg"))
        pg.wait_for_timeout(300)
        self.assertEqual(self.scaricati, [])


if __name__ == "__main__":
    unittest.main()
