"""Kronos z pamiecia podreczna (KV): historia liczona raz dla wszystkich sciezek, potem tylko nowa swieca. Te same wagi i wzory co kod/model; zgodnosc: python szybki.py"""
import sys, os; KD = os.environ.get("KRONOS", "/root/kronos"); sys.path[:0] = [KD + "/lib", KD + "/kod"]; os.environ["HF_HUB_OFFLINE"] = "1"
import torch, torch.nn.functional as F
from model import Kronos, KronosTokenizer
from model.kronos import sample_from_logits
def obrot(x, poz, inv):
    e = torch.outer(poz.float(), inv); e = torch.cat((e, e), -1); a, b = x.chunk(2, -1); return x * e.cos() + torch.cat((-b, a), -1) * e.sin()
def krok(mod, s1, s2, st, kv, od):
    """przebieg po nowych swiecach (od pozycji od); kv = lista (k, v) warstw albo None"""
    x = mod.embedding([s1, s2]) + mod.time_emb(st); B, n, _ = x.shape; poz = torch.arange(od, od + n); nkv = []
    for i, w in enumerate(mod.transformer):
        a = w.self_attn; y = w.norm1(x); q, k, v = [f(y).view(B, n, a.n_heads, a.head_dim).transpose(1, 2) for f in (a.q_proj, a.k_proj, a.v_proj)]; q, k = obrot(q, poz, a.rotary.inv_freq), obrot(k, poz, a.rotary.inv_freq)
        if kv is not None: k, v = torch.cat((kv[i][0], k), 2), torch.cat((kv[i][1], v), 2)
        nkv.append((k, v)); assert kv is None or n == 1; o = F.scaled_dot_product_attention(q, k, v, is_causal=kv is None); x = x + a.out_proj(o.transpose(1, 2).reshape(B, n, -1)); x = x + w.ffn(w.norm2(x))
    x = mod.norm(x); return mod.head(x[:, -1:])[:, 0], x, nkv
def drugi(mod, h, p, KV):
    """decode_s2 tylko dla ostatniej swiecy; KV = klucze i wartosci calej historii (oryginal daje kluczom pozycje 0, wiec bez obrotu)"""
    a = mod.dep_layer.cross_attn; B = len(p); q = a.q_proj(mod.embedding.emb_s1(p)).view(B, 1, a.n_heads, a.head_dim).transpose(1, 2); o = F.scaled_dot_product_attention(q, *KV)
    return mod.head.cond_forward(mod.dep_layer.norm(h + a.out_proj(o.transpose(1, 2).reshape(B, 1, -1))))[:, -1]
def klucze(mod, c): a = mod.dep_layer.cross_attn; return [f(c).view(*c.shape[:2], a.n_heads, a.head_dim).transpose(1, 2) for f in (a.k_proj, a.v_proj)]
@torch.no_grad()
def sciezki(tok, mod, z, sx, sy, SC, T=1.0, top_p=.9):
    """z: (L, 6) znormalizowane; sx, sy: znaczniki czasu; zwraca (SC, H, 6)"""
    L, Hh = len(z), len(sy); assert L + Hh <= 512; a, b = tok.encode(z[None], half=True); l, ctx, kv = krok(mod, a, b, sx[None], None, 0)
    KV = klucze(mod, ctx); R = lambda t: t.expand(SC, *t.shape[1:]); KV = [R(t) for t in KV]; ctx = ctx[:, -1:]; L2 = []; l, ctx, kv, a, b = R(l), R(ctx), [(R(k), R(v)) for k, v in kv], R(a), R(b); LG = []
    for i in range(Hh):
        LG.append(l); p = sample_from_logits(l.clone(), T, 0, top_p); l2 = drugi(mod, ctx, p, KV); L2.append(l2.clone()); q = sample_from_logits(l2, T, 0, top_p); a, b = torch.cat((a, p), 1), torch.cat((b, q), 1)
        if i + 1 < Hh: l, ctx, kv = krok(mod, p, q, sy[i][None, None].expand(SC, 1, -1), kv, L + i); KV = [torch.cat(t, 2) for t in zip(KV, klucze(mod, ctx))]
    return tok.decode([a, b], half=True)[:, -Hh:], a, b, (LG, L2)
def laduj(): return KronosTokenizer.from_pretrained(KD + "/wagi/tok").eval(), Kronos.from_pretrained(KD + "/wagi/small").eval()
if __name__ == "__main__":
    import time; torch.set_num_threads(1); tok, mod = laduj(); torch.manual_seed(0); z = torch.randn(480, 6).cumsum(0) / 20; sx = torch.stack([torch.randint(0, m, (504,)) for m in (2, 24, 7, 28, 12)], 1).float(); t = time.time(); o, a, b, LG = sciezki(tok, mod, z, sx[:480], sx[480:], 40); print("szybki", round(time.time() - t, 1), "s")
    with torch.no_grad(): l, c = mod.decode_s1(a[:3, :503], b[:3, :503], sx[:503][None].expand(3, -1, -1)); d2 = max(float((mod.decode_s2(c[:, :480 + i], a[:3, 480 + i:481 + i])[:, -1] - LG[1][i][:3]).abs().max()) for i in (0, 11, 23))
    print("najwieksza roznica od oryginalu:", max(float((l[:, 479 + i] - LG[0][i][:3]).abs().max()) for i in range(24)), "drugi krok:", d2, "skala", float(l.abs().max()))
