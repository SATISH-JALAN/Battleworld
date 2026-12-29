"""Which cloth beside a hanging hand must let go of it. Only numbers, no Blender, so that all people can be checked in seconds.

A person is dressed with the arms hanging. Trousers, belts and the hem of a jumper lie beside the hand there and were tied to it by mistake: they stretch like rubber when the hand rises. The way to find them is to raise the forearm and see which edges become long. Clothes that do not stretch are never touched."""
import numpy as np

ARM = {f"{b}{s}" for b in ("fore", "hand", "knuck", "tips", "side", "thumb", "nail") for s in "LR"}


def pieces(P, E):
    """Which points hang together. Seams hold every point twice, so points in one place count as one."""
    _, same = np.unique(np.round(P * 2000).astype(np.int64), axis=0, return_inverse=True); same = same.ravel(); a, b = same[E].T; own = np.arange(same.max() + 1)
    while True:
        low = np.minimum(own[a], own[b]); new = own.copy(); np.minimum.at(new, a, low); np.minimum.at(new, b, low); new = new[new]
        if (new == own).all():
            return own[same], same, a, b
        own = new


def stretched(P, E, tied, o):
    """Edges that become long when both forearms are lifted forward."""
    def lift(c):
        q = P - c; C, S = np.cos(1.7), np.sin(1.7); return np.c_[q[:, 0], q[:, 1] * C - q[:, 2] * S, q[:, 1] * S + q[:, 2] * C] + c
    R = np.where((P[:, 0] > 0)[:, None], lift(o["foreL"]), lift(o["foreR"])); Q = P * (1 - tied[:, None]) + R * tied[:, None]; a, b = E.T
    l0, l1 = np.linalg.norm(P[a] - P[b], axis=1), np.linalg.norm(Q[a] - Q[b], axis=1); return (l1 > 3.5 * l0) & (l1 > 0.035)


def axis(P, o, pairs):
    best, V, own = np.full(len(P), 9.0), np.zeros((len(P), 3)), np.zeros(len(P), int)
    for i, (a, b) in enumerate(pairs):
        v = o[b] - o[a]; t = np.clip(((P - o[a]) @ v) / (v @ v), 0, 1)[:, None]; w = P - o[a] - v * t; d = np.linalg.norm(w, axis=1); k = d < best; best[k], V[k], own[k] = d[k], w[k], i
    return best, V, own


LEGS = [(f"{a}{s}", f"{b}{s}") for s in "LR" for a, b in (("thigh", "shin"), ("shin", "foot"))] + [("hips", "spine"), ("spine", "chest")]


def free(P, N, E, tied, any_, o, tall):
    """True for each point that must let go, and the bone it belongs to instead. P in metres with z up; tied: how strongly a point follows forearm and hand; any_: the same with the upper arm."""
    piece, same, a, b = pieces(P, E); out = np.zeros(len(P), bool); now = tied.copy(); da, Va, _ = axis(P, o, [(f"{x}{s}", f"{y}{s}") for s in "LR" for x, y in (("arm", "fore"), ("fore", "hand"), ("hand", "tips"))]); _, _, own = axis(P, o, LEGS)
    bad = stretched(P, E, now, o)
    for k in np.unique(piece[E[bad, 0]]):
        q = piece == k
        if (any_[q] > 0.5).mean() > 0.62:
            continue  # a glove or a bracer
        if P[q, 2].max() < 0.76 * tall and (tied[q] > 0.5).mean() < 0.3:
            out |= q; continue  # trousers, a belt, a skirt
        low = q & (P[:, 2] < 0.64 * tall); vote = np.zeros(same.max() + 1); np.add.at(vote, same, np.where((N * Va).sum(1) < 0, 1.0, -1.0) * low); vote = np.sign(vote)
        loose = np.zeros_like(vote); np.add.at(loose, same, (q & (tied < 0.01)) * 1.0); vote[loose > 0] = 1.0; close = np.zeros_like(vote); np.add.at(close, same, (q & (da < 0.022 * tall)) * 1.0); vote[close > 0] = -1.0
        for _ in range(8):
            s = vote * 1.5; np.add.at(s, a, vote[b]); np.add.at(s, b, vote[a]); vote = np.sign(s); vote[loose > 0] = 1.0
        out |= low & (vote[same] > 0)
    now[out] = 0.0
    for _ in range(40):  # whatever still stretches lets go from its loose end, ring by ring
        bad = stretched(P, E, now, o)
        if not bad.any():
            break
        e = E[bad]; hi = np.where(now[e[:, 0]] > now[e[:, 1]], e[:, 0], e[:, 1]); hi = hi[(P[hi, 2] < 0.64 * tall) & np.isin(piece[hi], np.unique(piece[out]))]
        if not len(hi):
            break
        m = np.isin(same, same[hi]); out |= m; now[m] = 0.0
    return out, own
