"""Smaller, exact copies of a saved model output file (ang<N>.lp.npz: q uint8 [4 offsets, frames, 257]).
A: letters over time in 10 ms order, stored as the change from 10 ms before, less that frame's median change.
B: the change of each letter predicted from the letters stored before it, with a whole-number table kept in the
   file, so unpacking gives back every byte on any machine. Both then packed with LZMA (Python standard library)."""
import io, lzma
import numpy as np
S, BL = 12, 32


def enc_a(q):
    P, M, V = q.shape
    t = q.transpose(1, 0, 2).reshape(-1, V).astype(np.int16)
    D = np.diff(t, axis=0, prepend=np.int16(0)); m = np.round(np.median(D, axis=1)).astype(np.int16)
    b = io.BytesIO(); np.savez(b, r=((D - m[:, None]) & 255).astype(np.uint8).T.copy(), m=m, shape=np.array(q.shape))
    return lzma.compress(b.getvalue(), preset=6)


def dec_a(b):
    z = np.load(io.BytesIO(lzma.decompress(b))); P, M, V = z['shape']
    D = z['r'].T + (z['m'][:, None] & 255).astype(np.uint8)
    return np.cumsum(D, axis=0, dtype=np.uint8).reshape(M, P, V).transpose(1, 0, 2)


def enc_b(q):
    P, M, V = q.shape
    t = q.transpose(1, 0, 2).reshape(-1, V)[:, ::-1].astype(np.float64)
    D = np.diff(t, axis=0, prepend=0.0); n = len(D); w = 1 / (1 + np.abs(D).mean(1)); w[0] = 0
    A = np.hstack([np.ones((n, 1)), D]); G = (A * w[:, None]).T @ A; C = np.zeros((V, V + 1), np.int32)
    for j in range(V):
        C[j, :j + 1] = np.round(np.linalg.solve(G[:j + 1, :j + 1] + np.eye(j + 1) * 5, G[:j + 1, j + 1]) * 2 ** S)
    p = np.floor((A @ C.T.astype(float) + 2 ** (S - 1)) / 2 ** S)   # whole numbers under 2^53: exact
    b = io.BytesIO(); np.savez(b, r=((D - p).astype(np.int64) & 255).astype(np.uint8).T.copy(), C=C, shape=np.array(q.shape))
    return lzma.compress(b.getvalue(), preset=6)


def dec_b(b):
    z = np.load(io.BytesIO(lzma.decompress(b))); P, M, V = z['shape']; r = z['r']; C = z['C'].astype(float); n = r.shape[1]
    T = np.zeros((V, n), np.uint8); H = np.repeat(C[:, :1] + 2 ** (S - 1), n, axis=1)   # H[j]: prediction so far, letters below the block
    for j0 in range(0, V, BL):
        j1 = min(V, j0 + BL); X = np.zeros((j1 - j0, n))
        for j in range(j0, j1):
            h = H[j] + C[j, j0 + 1:j + 1] @ X[:j - j0] if j > j0 else H[j]
            T[j] = np.cumsum(((h // 2 ** S).astype(np.int64) + r[j]) & 255) & 255
            X[j - j0, 0] = T[j, 0]; X[j - j0, 1:] = np.diff(T[j].astype(np.int16))
        if j1 < V: H[j1:] += C[j1:, j0 + 1:j1 + 1] @ X
    return T[::-1].T.reshape(M, P, V).transpose(1, 0, 2)
