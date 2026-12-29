#!/usr/bin/env python3
"""TYDZIEN 2 (29.12): jak zbr_tydzien, ale zasady WIERNE zywemu HAI (zbr_wiernosc29): 2. noga DEV/SNP do 24 h od wystawienia, zlecenia z osobnych instancji,
pierwsze nogi w 70% calego salda albo 1/4 stawki, 2. noga bez pulapu koszyka. Zapis: tydzien.json (ten sam uklad, czyta go tools/raport_tygodniowy.py)."""
import json as _json, os as _os
exec(open("zbr_wsp29.py").read())
_G = (UNI0, PC0); ustaw(ZYWE & M197[None]); UNI0, PC0 = UNI, PC      # SNP: zywa lista 197
_zr = open("zbr_wiernosc29.py").read(); KROK0 = KROK
exec(_zr[_zr.index("TPD = {}; ZASTAP"):_zr.index("def strefa(P_):")])
UNI0, PC0 = _G; wroc()
OD_ = pd.Timestamp(_os.environ.get("OD", "2026-12-28 12:00")); I_ = pd.DatetimeIndex(idx)
kon = int(np.flatnonzero(np.isfinite(c[:, jb]))[-1]); f0 = int(np.searchsorted(I_.asi8, pd.DatetimeIndex([OD_]).as_unit(I_.unit).asi8[0])); assert f0 < kon, (idx[kon], OD_)
Z_, tZ_ = zrobt(ZYWE & M61[None], dev_z); P_ = utnij(Z_, tZ_); TX["SNP"] = SZ
ZE = ZF = True; REG = dict(prz=0.10); reset(); TX["DEV"] = P_; mk_ = {k_: v_.f.to_numpy() >= f0 for k_, v_ in TX.items()}
W_, z_, ro_, _ = portfel3(UBP, maska=mk_, **POZ0); s_ = ro_[f0:kon + 1]
T_ = [dict(z={"NOW": "KRH"}.get(r.zr, r.zr), m=kol[int(r.j)][:-4], wej=str(idx[int(r.f)]), wyj=str(idx[min(int(r.ex), kon)]), otwarta=bool(r.ex >= kon - 1), usd=round(float(r.usd), 3), wklad=round(float(r.wklad), 2)) for r in W_.sort_values("f").itertuples()]
D_ = dict(od=str(idx[f0]), do=str(idx[kon]), saldo=round(float(s_[-1]), 2), spadek=round(float((s_ / np.maximum.accumulate(s_) - 1).min() * 100), 2), lista_dev=sorted(L61), zasady="wierne", tx=T_)
open("tydzien.json", "w").write(_json.dumps(D_)); print(_json.dumps({k_: v_ for k_, v_ in D_.items() if k_ != "lista_dev"}, indent=0)[:9000])
