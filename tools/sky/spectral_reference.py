"""Spectral reference atmosphere for src/sky (not shipped; only its fitted constants are).

Computes clear-sky radiance at 41 wavelengths with the Hillaire 2020 scheme (single scattering + isotropic
multiple scattering), converts it to linear sRGB with the CIE 1931 observer, and
  1. fits the 4-wavelength -> linear sRGB matrix used by the shaders,
  2. prints sun and sky illuminance against sun elevation, used to check the GPU version and to design the twilight gain.

Run:  .cache/tools/venv/Scripts/python.exe -I -X utf8 tools/sky/spectral_reference.py
Data: solar spectrum ASTM G173 (extraterrestrial), ozone cross-section Serdyuchenko et al. 2014 at 10 nm, CIE fits Wyman et al. 2013.
"""
import numpy as np

LAM = np.arange(380, 781, 10).astype(float)
# 360..830 nm, 10 nm step
SOLAR = np.array([1.11776, 1.14259, 1.01249, 1.14716, 1.72765, 1.73054, 1.6887, 1.61253, 1.91198, 2.03474, 2.02042, 2.02212, 1.93377, 1.95809,
                  1.91686, 1.8298, 1.8685, 1.8931, 1.85149, 1.8504, 1.8341, 1.8345, 1.8147, 1.78158, 1.7533, 1.6965, 1.68194, 1.64654, 1.6048,
                  1.52143, 1.55622, 1.5113, 1.474, 1.4482, 1.41018, 1.36775, 1.34188, 1.31429, 1.28303, 1.26758, 1.2367, 1.2082, 1.18737, 1.14683,
                  1.12362, 1.1058, 1.07124, 1.04992])
OZONE = np.array([1.18e-27, 2.182e-28, 2.818e-28, 6.636e-28, 1.527e-27, 2.763e-27, 5.52e-27, 8.451e-27, 1.582e-26, 2.316e-26, 3.669e-26,
                  4.924e-26, 7.752e-26, 9.016e-26, 1.48e-25, 1.602e-25, 2.139e-25, 2.755e-25, 3.091e-25, 3.5e-25, 4.266e-25, 4.672e-25,
                  4.398e-25, 4.701e-25, 5.019e-25, 4.305e-25, 3.74e-25, 3.215e-25, 2.662e-25, 2.238e-25, 1.852e-25, 1.473e-25, 1.209e-25,
                  9.423e-26, 7.455e-26, 6.566e-26, 5.105e-26, 4.15e-26, 4.228e-26, 3.237e-26, 2.451e-26, 2.801e-26, 2.534e-26, 1.624e-26,
                  1.465e-26, 2.078e-26, 1.383e-26, 7.105e-27])
SRC = np.arange(360, 831, 10).astype(float)
RG, RT = 6360.0, 6460.0  # km


def cie(lam):
    g = lambda m, a, b: np.exp(-0.5 * ((lam - m) / np.where(lam < m, a, b)) ** 2)
    x = 1.056 * g(599.8, 37.9, 31.0) + 0.362 * g(442.0, 16.0, 26.7) - 0.065 * g(501.1, 20.4, 26.2)
    y = 0.821 * g(568.8, 46.9, 40.5) + 0.286 * g(530.9, 16.3, 31.1)
    z = 1.217 * g(437.0, 11.8, 36.0) + 0.681 * g(459.0, 26.0, 13.8)
    return np.stack([x, y, z])


XYZ2RGB = np.array([[3.2404542, -1.5371385, -0.4985314], [-0.9692660, 1.8760108, 0.0415560], [0.0556434, -0.2040259, 1.0572252]])


class Atmosphere:
    def __init__(self, lam, aod550=0.10, angstrom=1.4, ssa=0.94, haer=1.6, du=300.0, albedo=0.15):
        self.lam = lam; self.sol = np.interp(lam, SRC, SOLAR)
        self.bR = 1.24062e-6 * (lam / 1000.0) ** -4 * 1e3 * 0.965  # 1/km at Atlanta's 300 m
        self.bM = aod550 * (lam / 550.0) ** -angstrom / haer        # extinction, 1/km
        self.ssa = ssa; self.haer = haer; self.albedo = albedo
        self.bO = np.interp(lam, SRC, OZONE) * (du * 2.687e20 / 15000.0) * 1e3
        self._ms()

    def dens(self, h):
        h = np.maximum(h, 0.0)
        return np.exp(-h / 8.0), np.exp(-h / self.haer), np.clip(1.0 - np.abs(h - 25.0) / 15.0, 0, None)

    def ext(self, h):
        r, m, o = self.dens(h)
        return r[..., None] * self.bR + m[..., None] * self.bM + o[..., None] * self.bO

    def trans(self, r, mu, n=64):
        """Transmittance to space from radius r along cos zenith mu; zero if the ray meets the ground."""
        r = np.asarray(r, float); mu = np.asarray(mu, float)
        disc = r * r * (mu * mu - 1) + RT * RT; d = np.maximum(-r * mu + np.sqrt(np.maximum(disc, 0)), 0)
        hit = (mu < 0) & (r * r * (mu * mu - 1) + RG * RG > 0)
        x, w = np.polynomial.legendre.leggauss(n); x = 0.5 * (x + 1); w = 0.5 * w
        # quadratic spacing keeps samples near the observer, where density is highest
        t = d[..., None] * x ** 2; dt = d[..., None] * w * 2 * x
        h = np.sqrt(r[..., None] ** 2 + t * t + 2 * r[..., None] * mu[..., None] * t) - RG
        a, b, c = self.dens(h)
        od = (a * dt).sum(-1)[..., None] * self.bR + (b * dt).sum(-1)[..., None] * self.bM + (c * dt).sum(-1)[..., None] * self.bO
        return np.where(hit[..., None], 0.0, np.exp(-od))

    def _ms(self, nmu=24, nr=16, ndir=64, nstep=24):
        self.ms_mu = np.linspace(-0.35, 1, nmu); self.ms_h = np.linspace(0.0, 1, nr) ** 2 * 99.0 + 0.02
        i = np.arange(ndir) + 0.5; ct = 1 - 2 * i / ndir; ph = np.pi * (1 + 5 ** 0.5) * i; st = np.sqrt(1 - ct * ct)
        dirs = np.stack([st * np.cos(ph), ct, st * np.sin(ph)], -1)
        out = np.zeros((nr, nmu, len(self.lam)))
        for a, h0 in enumerate(self.ms_h):
            r0 = RG + h0
            for b, ms in enumerate(self.ms_mu):
                sun = np.array([np.sqrt(max(0, 1 - ms * ms)), ms, 0.0])
                L, F = self._march(np.array([0, r0, 0.0]), dirs, sun, nstep, iso=True)
                out[a, b] = L.mean(0) / (1 - F.mean(0))
        self.ms = out

    def ms_at(self, h, mu):
        fi = np.interp(np.sqrt(np.clip((h - 0.02) / 99.0, 0, 1)), np.linspace(0, 1, len(self.ms_h)), np.arange(len(self.ms_h)))
        fj = np.interp(mu, self.ms_mu, np.arange(len(self.ms_mu)))
        i0 = np.minimum(fi.astype(int), len(self.ms_h) - 2); j0 = np.minimum(fj.astype(int), len(self.ms_mu) - 2)
        a = (fi - i0)[..., None]; b = (fj - j0)[..., None]
        return (1 - a) * ((1 - b) * self.ms[i0, j0] + b * self.ms[i0, j0 + 1]) + a * ((1 - b) * self.ms[i0 + 1, j0] + b * self.ms[i0 + 1, j0 + 1])

    def _march(self, o, dirs, sun, n, iso=False):
        r0 = np.linalg.norm(o); mu = dirs @ o / r0
        dt_ = -r0 * mu + np.sqrt(np.maximum(r0 * r0 * (mu * mu - 1) + RT * RT, 0))
        g = r0 * r0 * (mu * mu - 1) + RG * RG; hit = (mu < 0) & (g > 0)
        tmax = np.where(hit, -r0 * mu - np.sqrt(np.maximum(g, 0)), dt_)
        e = np.linspace(0, 1, n + 1) ** 2; tm = 0.5 * (e[1:] + e[:-1]); dw = np.diff(e)
        ct = dirs @ sun
        pR = 3 / (16 * np.pi) * (1 + ct * ct); pM = phase_aer(ct)
        if iso: pR = pM = np.full_like(ct, 1 / (4 * np.pi))
        T = np.ones((len(dirs), len(self.lam))); L = np.zeros_like(T); F = np.zeros_like(T)
        for k in range(n):
            t = tmax * tm[k]; d = tmax * dw[k]; p = o + dirs * t[:, None]; r = np.linalg.norm(p, axis=1); h = r - RG; ms = p @ sun / r
            a, b, c = self.dens(h); sR = a[:, None] * self.bR; sM = b[:, None] * self.bM * self.ssa
            ex = sR + b[:, None] * self.bM + c[:, None] * self.bO; st = np.exp(-ex * d[:, None])
            Ts = self.trans(r, ms, 24)
            S = Ts * (sR * pR[:, None] + sM * pM[:, None])
            if not iso: S = S + (sR + sM) * self.ms_at(h, ms)
            L += T * (S - S * st) / np.maximum(ex, 1e-9); sc = sR + sM; F += T * (sc - sc * st) / np.maximum(ex, 1e-9); T = T * st
        if iso or True:
            p = o + dirs * tmax[:, None]; r = np.linalg.norm(p, axis=1); ms = p @ sun / r
            G = self.trans(r + 1e-3, ms, 24) * np.maximum(ms, 0)[:, None] * self.albedo / np.pi
            L += np.where(hit[:, None], T * G, 0)
        return L, F

    def sky(self, dirs, sun_el, n=48, h=0.02):
        s = np.array([np.cos(np.radians(sun_el)), np.sin(np.radians(sun_el)), 0.0])
        return self._march(np.array([0, RG + h, 0.0]), dirs, s, n)[0] * self.sol


def hg(ct, g): return (1 - g * g) / (4 * np.pi * (1 + g * g - 2 * g * ct) ** 1.5)
def phase_aer(ct): return 0.55 * hg(ct, 0.82) + 0.45 * hg(ct, 0.45)


def to_rgb(spec, lam):
    c = cie(lam); dl = lam[1] - lam[0]
    return (spec[..., None, :] * c).sum(-1) * dl @ XYZ2RGB.T


def hemi(nel=24, naz=24):
    y = (np.arange(nel) + 0.5) / nel; a = (np.arange(naz) + 0.5) / naz * 2 * np.pi
    Y, A = np.meshgrid(y, a, indexing='ij'); s = np.sqrt(1 - Y * Y)
    return np.stack([s * np.cos(A), Y, s * np.sin(A)], -1).reshape(-1, 3), 2 * np.pi / (nel * naz)


if __name__ == '__main__':
    lam4 = np.array([630.0, 560.0, 490.0, 430.0])
    E0 = to_rgb(np.interp(LAM, SRC, SOLAR), LAM); Y0 = E0 @ [0.2126, 0.7152, 0.0722]
    print('extraterrestrial sun: klux', 683 * Y0 / 1000, ' linear sRGB / Y', E0 / Y0)
    K = 6.6 / Y0  # radiometric unit: 6.6 = top-of-atmosphere sun, about 20 klux per unit
    X, W = [], []; Xs, Ys = [], []
    dirs, dw = hemi()
    for aod in (0.05, 0.12, 0.25, 0.45):
        full = Atmosphere(LAM, aod); four = Atmosphere(lam4, aod)
        for el in (75, 50, 30, 15, 8, 4, 1, -1, -3, -5, -7):
            a = to_rgb(full.sky(dirs, el, 32), LAM); b = four.sky(dirs, el, 32)
            w = 1 / np.maximum(a @ [0.2126, 0.7152, 0.0722], 1e-12); X.append(b * w[:, None]); W.append(a * w[:, None])
            if el > 0:
                Ts = to_rgb(full.trans(np.array([RG + .02]), np.array([np.sin(np.radians(el))]))[0] * full.sol, LAM); T4 = four.trans(np.array([RG + .02]), np.array([np.sin(np.radians(el))]))[0] * four.sol
                w = 1 / (Ts @ [0.2126, 0.7152, 0.0722]); Xs.append(T4 * w); Ys.append(Ts * w)
    X = np.concatenate(X); W = np.concatenate(W); M, *_ = np.linalg.lstsq(X, W, rcond=None)
    err = X @ M - W
    print('sky   4λ->sRGB matrix (rows = R,G,B; columns = 630,560,490,430), rms error', np.sqrt((err ** 2).mean(0)), 'max', np.abs(err).max(0)); print(np.array2string(M.T * K, precision=6))
    Xs = np.array(Xs); Ys = np.array(Ys); es = Xs @ M - Ys
    print('sun with the same matrix: rms', np.sqrt((es ** 2).mean(0)))
    np.save('.cache/sky/M.npy', M * K)
    print('solar4', np.interp(lam4, SRC, SOLAR), 'bR4', Atmosphere(lam4).bR, 'bO4', Atmosphere(lam4).bO)
    print('\nel   sunE(rgb)            sunY   skyE(rgb)            skyY  ratio  zenith(rgb)          horizon90(rgb)')
    for aod in (0.09, 0.22):
        A = Atmosphere(LAM, aod); print('AOD', aod)
        for el in (80, 60, 45, 30, 20, 12, 8, 5, 3, 1.5, 0, -1, -2, -3, -4, -5, -6, -8, -10, -12):
            sk = to_rgb(A.sky(dirs, el, 40), LAM) * K; Es = (sk * dirs[:, 1:2]).sum(0) * dw
            mu = np.sin(np.radians(el)); su = to_rgb(A.trans(np.array([RG + .02]), np.array([mu]))[0] * A.sol, LAM) * K
            z = to_rgb(A.sky(np.array([[0, 1.0, 0], [0, np.sin(.05), np.cos(.05)]]), el, 64), LAM) * K; lum = [0.2126, 0.7152, 0.0722]
            print(f'{el:5.1f}', np.array2string(su, precision=3), f'{su @ lum:7.4f}', np.array2string(Es, precision=5), f'{Es @ lum:9.6f}', f'{(su @ lum) * max(mu, 0) / (Es @ lum):6.2f}', np.array2string(z[0], precision=5), np.array2string(z[1], precision=5))
