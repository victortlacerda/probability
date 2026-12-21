"""Recalcula os exemplos resolvidos do curso para conferir os valores do caderno."""
import numpy as np
from scipy import stats, optimize

Phi = stats.norm.cdf
out = {}

def rec(k, v):
    out[k] = v
    print(f"{k:55s} {v}")

# ---------- utilidades ----------
def ln_par(m, s):
    z = np.sqrt(np.log(1 + (s / m) ** 2)); return np.log(m) - 0.5 * z * z, z

def form(g, mu, sd, R=None, dist=None):
    """FORM no espaço n (Low & Tang): min n^T R^-1 n s.a. g(x(n))=0."""
    k = len(mu); R = np.eye(k) if R is None else np.array(R, float)
    dist = dist or ['N'] * k
    Ri = np.linalg.inv(R)
    def x_of(n):
        x = np.empty(k)
        for i in range(k):
            if dist[i] == 'N': x[i] = mu[i] + n[i] * sd[i]
            else:
                l, z = ln_par(mu[i], sd[i]); x[i] = np.exp(l + n[i] * z)
        return x
    res = optimize.minimize(lambda n: n @ Ri @ n, np.zeros(k) - 0.1,
                            constraints=[{'type': 'eq', 'fun': lambda n: g(x_of(n))}],
                            method='SLSQP', options={'ftol': 1e-12, 'maxiter': 500})
    b = np.sqrt(res.fun); return b, x_of(res.x)

def fosm(g, mu, sd, R=None, h=1e-5):
    mu = np.array(mu, float); sd = np.array(sd, float); k = len(mu)
    R = np.eye(k) if R is None else np.array(R, float)
    C = np.outer(sd, sd) * R
    G = np.array([(g(mu + h * np.eye(k)[i]) - g(mu - h * np.eye(k)[i])) / (2 * h) for i in range(k)])
    m = g(mu); s = np.sqrt(G @ C @ G); return m, s, m / s, G

def pem(g, mu, sd, R=None):
    import itertools
    k = len(mu); R = np.eye(k) if R is None else np.array(R, float)
    E1 = E2 = 0
    for sgn in itertools.product([1, -1], repeat=k):
        p = (1 + sum(sgn[i] * sgn[j] * R[i, j] for i in range(k) for j in range(i + 1, k))) / 2 ** k
        y = g(np.array(mu) + np.array(sgn) * np.array(sd)); E1 += p * y; E2 += p * y * y
    return E1, np.sqrt(E2 - E1 ** 2)

def qu_hansen(c, phi_deg, B, Df, gs):
    f = np.radians(phi_deg)
    Nq = np.tan(np.pi / 4 + f / 2) ** 2 * np.exp(np.pi * np.tan(f))
    Nc = (Nq - 1) / np.tan(f); Ng = 1.8 * (Nq - 1) * np.tan(f)
    return 0.5 * gs * B * Ng + c * Nc + gs * Df * Nq

# ---------- capítulo 4 ----------
sS = np.sqrt(.3**2 + .8**2 + .7**2)
rec('4.1 coluna P(S>18)', round(1 - Phi((18 - 14.1) / sS), 6))
rec('4.1 coluna pf (FS=1,5, CV_R=0,15)', round(Phi(-(21.15 - 14.1) / np.hypot(sS, 3.1725)), 4))
A = np.array([1, -4]); C = np.array([[4, -2], [-2, 4]])
rec('4.1 z=x1-4x2  sigma_z / pf', (round(np.sqrt(A @ C @ A), 3), round(Phi(-2 / np.sqrt(A @ C @ A)), 3)))
m, s, b, _ = fosm(lambda x: x[0] * x[1] + x[0] ** 2, [1, 2], [2, 2], [[1, -.5], [-.5, 1]])
rec('4.2 z=x1x2+x1^2  beta (falha z<0)', round(b, 3))
gsap = lambda x: qu_hansen(x[0], x[1], 2, .5, 20) / 500
m, s, b, G = fosm(gsap, [8, 30], [2, 3], [[1, -.4], [-.4, 1]], h=1e-3)
rec('4.2 sapata FOSM  muFS, sigmaFS, beta, pf', (round(m, 3), round(s, 3), round((m - 1) / s, 3), round(Phi(-(m - 1) / s), 3)))
m, s = pem(gsap, [8, 30], [2, 3], [[1, -.4], [-.4, 1]])
rec('4.3 sapata PEM   muFS, sigmaFS, beta, pf', (round(m, 3), round(s, 3), round((m - 1) / s, 3), round(Phi(-(m - 1) / s), 3)))

# ---------- capítulo 5 ----------
rec('5.1 R-S normal beta', round(150 / np.hypot(150, 87.5), 3))
lR, zR = ln_par(500, 150); lS, zS = ln_par(350, 87.5)
rec('5.1 lnR-lnS (LN) beta exato', round((lR - lS) / np.hypot(zR, zS), 3))
m, s, b, _ = fosm(lambda x: np.log(x[0]) - np.log(x[1]), [500, 350], [150, 87.5])
rec('5.1 lnR-lnS FOSM beta', round(b, 3))
m, s, b, _ = fosm(lambda x: x[0] / x[1] - 1, [500, 350], [150, 87.5])
rec('5.1 R/S-1 FOSM beta', round(b, 3))
for rho in (0.5, -0.5):
    b, x = form(lambda x: np.exp(x[0] + 6) - x[1], [1, 2], [2, 2], [[1, rho], [rho, 1]])
    rec(f'5.3 exp(x1+6)-x2 FORM beta (rho={rho})', (round(b, 3), np.round(x, 3)))
for lab, mu, sd in [('enunciado c(15,5) phi(20,2) q(200,30)', [15, 20, 200], [5, 2, 30]),
                    ('planilha  c(15,3) phi(20,2) q(120,24)', [15, 20, 120], [3, 2, 24])]:
    b, x = form(lambda x: qu_hansen(x[0], x[1], 1.5, 0, 17) - x[2], mu, sd, dist=['LN'] * 3)
    rec(f'5.4 sapata LN {lab} beta', (round(b, 4), np.round(x, 2)))
b, x = form(lambda x: x[2] + x[3] - x[0] - x[1], [100, 300, 600, 200], [20, 30, 180, 60], dist=['LN'] * 4)
rec('5.4 estaca LN RS+RT-QL-QD beta', (round(b, 4), np.round(x, 1)))

# ---------- capítulo 6 ----------
g3 = lambda x: x[0] * x[1] - x[2]
b, x = form(g3, [10, 3, 25], [2, 2, 6]); rec('6.2 x1x2-x3 FORM exato beta', (round(b, 4), np.round(x, 3)))
gq = lambda x: qu_hansen(x[0], x[1], 2, .5, 20) - 120
b, x = form(gq, [8, 30], [2, 3]); rec('6.3 sapata q=120 FORM direto beta', (round(b, 4), np.round(x, 3)))

# ---------- capítulo 7 ----------
rng = np.random.default_rng(1)
N = 2_000_000
X = rng.normal([10, 3, 25], [2, 2, 6], size=(N, 3)); pf = np.mean(g3(X.T) < 0)
rec('7.4 x1x2-x3 MCS pf (N=2e6)', round(pf, 4))
C = np.outer([5, 6], [5, 6]) * np.array([[1, -.5], [-.5, 1]])
X = rng.multivariate_normal([20, 30], C, size=N)
X = X[X[:, 1] > 0]
pf = np.mean(qu_hansen(X[:, 0], X[:, 1], 2, .5, 20) / 500 < 1)
rec('7.4 sapata c N(20,5) phi N(30,6) rho -0,5 MCS pf', round(pf, 4))
b, x = form(lambda x: qu_hansen(x[0], x[1], 2, .5, 20) / 500 - 1, [20, 30], [5, 6], [[1, -.5], [-.5, 1]])
rec('7.5 mesma sapata FORM beta, pf, ponto', (round(b, 4), round(Phi(-b), 4), np.round(x, 2)))

# ---------- capítulo 8 ----------
def covQ(rho, cd, cl): return np.sqrt(cd**2 + rho**2 * cl**2) / (1 + rho)
def beta_mu(muF, cov): return np.log(muF / np.sqrt(1 + cov**2)) / np.sqrt(np.log(1 + cov**2))
def muF_beta(b, cov): return np.sqrt(1 + cov**2) * np.exp(b * np.sqrt(np.log(1 + cov**2)))
cq = covQ(.2, .07, .29); cf = np.hypot(.2, cq)
rec('8.1 COV_Q, COV_FS', (round(cq, 4), round(cf, 4)))
rec('8.2 beta para muFS=2,5', round(beta_mu(2.5, cf), 3))
rec('8.3 fator multiplicativo (internacional) beta=3', round(1 / muF_beta(3, cf), 3))
tab = {'cravada-prova': (1, .087), 'cravada-tabela': (1.025, .168), 'cravada-CPT': (1.006, .127),
       'escavada-prova': (1, .093), 'escavada-tabela': (.952, .196)}
for gD, gL, lab in [(1, 1, 'MOE2002 gD=gL=1'), (1.2, 1.4, 'MOE1989 gD=1,2 gL=1,4')]:
    r = {}
    for k, (lr, cr) in tab.items():
        cfs = np.hypot(cr, cq); r[k] = round(muF_beta(3.7, cfs) * 1.2 / lr / (gD + .2 * gL), 2)
    rec(f'8.4 gamma_R (Rn/gamma_R) beta=3,7 {lab}', r)
for lab, gR, gD, gL in [('codigo antigo gR=1,6 gD=1,2 gL=1,4', {k: 1.6 for k in tab}, 1.2, 1.4),
                        ('sugerido gD=gL=1', dict(zip(tab, [1.8, 2.0, 2.0, 1.9, 2.0])), 1, 1)]:
    r = {}
    for k, (lr, cr) in tab.items():
        muF = lr * gR[k] * (gD + .2 * gL) / 1.2  # mu_FS = lambda_R gR (gD+rho gL)/(1+rho)
        r[k] = round(beta_mu(muF, np.hypot(cr, cq)), 2)
    rec(f'8.4 beta {lab} (rho=0,2)', r)

# ---------- capítulo 9 ----------
lQD, lQL = 1.08, 1.15
b, x = form(lambda x: x[2] + x[3] - x[0] - x[1], [75.96, 379.8, 600, 200], [.29 * 75.96, .07 * 379.8, 120, 60], dist=['LN'] * 4)
xn = np.array([75.96 / lQL, 379.8 / lQD, 600, 200])
rec('9 estaca 2 resist. beta, gamma (QL,QD,RS,RT)', (round(b, 3), np.round(x / xn, 3)))

# ---------- capítulo 11 ----------
def gR11(lam, cov): return lam * (1 + .2) / 1.2 / muF_beta(3, np.hypot(cov, cq))
sy = np.hypot(.15, .2); mx = np.exp(.5 * sy**2); sx = mx * np.sqrt(np.exp(sy**2) - 1)
rec('11.3 priori: mu_x, COV_x, fator (internacional)', (round(mx, 3), round(sx / mx, 3), round(gR11(mx, sx / mx), 3)))
d = np.mean(np.log([1.1, .9, 1.05])); n = 3
mpost = (0 * .2**2 / n + d * .15**2) / (.2**2 / n + .15**2); spost = np.sqrt(.15**2 * .2**2 / n / (.2**2 / n + .15**2))
sy = np.hypot(spost, .2); mx = np.exp(mpost + .5 * sy**2); sx = mx * np.sqrt(np.exp(sy**2) - 1)
rec('11.3 posteriori: mu_mu, s_mu, mu_x, COV_x, fator', (round(mpost, 3), round(spost, 3), round(mx, 3), round(sx / mx, 3), round(gR11(mx, sx / mx), 3)))

# ---------- capítulo 12 ----------
rec('12.1 c: media e desvio a posteriori', (round((20 * 16 / 3 + 18 * 9) / (16 / 3 + 9), 2), round(np.sqrt(9 * 16 / 3 / (16 / 3 + 9)), 2)))
D = np.array([[10.3, 34.2], [12.2, 31.1], [8.5, 35.7], [14.2, 30.8]])
Cm = np.diag([9, 8]); Cx = np.diag([16, 9])
Cp = np.linalg.inv(np.linalg.inv(Cm) + 4 * np.linalg.inv(Cx))
mp = Cp @ (np.linalg.inv(Cm) @ [12, 28] + 4 * np.linalg.inv(Cx) @ D.mean(0))
rec('12.1 (c,phi) media a posteriori / desvios', (np.round(mp, 2), np.round(np.sqrt(np.diag(Cp)), 3)))
E0, sE, se = 100e9, 20e9, 1e-3
I = .05 * .1**3 / 12; gE = lambda E: 1000 * 4**3 / (3 * E * I)
res = optimize.minimize_scalar(lambda E: ((25e-3 - gE(E * 1e9)) / se) ** 2 + ((E * 1e9 - E0) / sE) ** 2, bounds=(50, 200), method='bounded')
Es = res.x * 1e9; G = (gE(Es * 1.0001) - gE(Es * .9999)) / (Es * .0002)
rec('12.3 viga E* (GPa) e desvio a posteriori (GPa)', (round(res.x, 2), round(1 / np.sqrt(G**2 / se**2 + 1 / sE**2) / 1e9, 2)))

# ---------- prova e exercícios ----------
m, s, b, _ = fosm(lambda x: x[0] * x[1] - x[2], [40, 50, 1600], [5, 2.5, 200])
rec('Prova P1 YZ-M FOSM mu, sigma, beta, pf', (round(m, 1), round(s, 1), round(b, 3), round(Phi(-b), 3)))
X = rng.normal([40, 50, 1600], [5, 2.5, 200], size=(N, 3)); rec('Prova P1 MCS pf (N=2e6)', round(np.mean(X[:, 0] * X[:, 1] - X[:, 2] < 0), 4))
b, _ = form(lambda x: x[0] * x[1] - x[2], [40, 50, 1600], [5, 2.5, 200]); rec('Prova P1 FORM beta', round(b, 3))
cf = np.hypot(.3, .15)
rec('Prova P2 beta (muFS=2) e fator p/ beta=3', (round(beta_mu(2, cf), 2), round(1.3 * 1.2 / 1.1 / muF_beta(3, cf), 3)))

# ---------- artigos brasileiros (roteiro Fase 3) ----------
def b_norm(F, vR, vS): return (1 - 1 / F) / np.sqrt(vR**2 + (vS / F) ** 2)
def b_logn(F, vR, vS): return np.log(F * np.sqrt((1 + vS**2) / (1 + vR**2))) / np.sqrt(np.log((1 + vR**2) * (1 + vS**2)))
for lab, F, vR, vS in [('Barros sol.1', 2.08, .117, .081), ('Barros sol.2', 2.00, .197, .081), ('Rubatino', 3.37, .215, .117)]:
    bn, bl = b_norm(F, vR, vS), b_logn(F, vR, vS)
    rec(f'{lab}: beta N, 1/pf N, beta LN, 1/pf LN', (round(bn, 2), round(1 / Phi(-bn)), round(bl, 2), round(1 / Phi(-bl))))

import json
json.dump({k: (v if isinstance(v, (int, float, dict, str)) else str(v)) for k, v in out.items()},
          open('verificacao_referencia.json', 'w'), indent=1, ensure_ascii=False, default=str)
