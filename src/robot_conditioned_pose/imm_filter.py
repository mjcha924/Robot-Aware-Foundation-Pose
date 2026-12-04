"""Two-mode IMM filter on object pose (docs/OMY_IMM_FILTER_PLAN.md). numpy, float64, runtime inputs only.

State: world object pose (R, t) with error state xi = [w, v] in R^6: R = R_hat Exp(w) (body-frame rotation),
t = t_hat + v (world-frame translation). Modes: 0 static (T_k = T_{k-1}), 1 held (T_k = M T_{k-1}, M = E_k E_{k-1}^-1).
Measurement: a full pose z (the refinement), H = I.
"""
import numpy as np

STATIC, HELD = 0, 1


def so3_exp(w):
    th = np.linalg.norm(w)
    K = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])
    if th < 1e-12:
        return np.eye(3) + K
    return np.eye(3) + np.sin(th)/th*K + (1-np.cos(th))/th**2*K@K


def so3_log(R):
    c = np.clip((np.trace(R)-1)/2, -1, 1); th = np.arccos(c)
    v = np.array([R[2, 1]-R[1, 2], R[0, 2]-R[2, 0], R[1, 0]-R[0, 1]])
    if th < 1e-9:
        return v/2
    if np.pi-th < 1e-6:   # near pi: axis from the symmetric part
        A = (R+np.eye(3))/2; k = int(np.argmax(np.diag(A)))
        ax = A[:, k]/np.sqrt(max(A[k, k], 1e-12))
        return th*ax/np.linalg.norm(ax)
    return th/(2*np.sin(th))*v


def boxplus(T, xi):
    out = T.copy(); out[:3, :3] = T[:3, :3] @ so3_exp(xi[:3]); out[:3, 3] = T[:3, 3]+xi[3:]
    return out


def boxminus(A, B):
    """xi such that A = B boxplus xi."""
    return np.r_[so3_log(B[:3, :3].T @ A[:3, :3]), A[:3, 3]-B[:3, 3]]


class IMMParams:
    """Fixed parameters (TRAIN-derived); see from_json for the file layout."""
    def __init__(self, switch_closed, switch_open, q_rot_deg, q_trans_mm, r_bins, r_trans_mm, r_rot_deg, r_scale=None):
        self.switch = dict(closed=np.asarray(switch_closed, float), open=np.asarray(switch_open, float))
        self.q_rot = {m: np.radians(np.asarray(q_rot_deg[m], float))**2 for m in (STATIC, HELD)}
        self.q_trans = {m: (np.asarray(q_trans_mm[m], float)/1000)**2 for m in (STATIC, HELD)}
        self.r_bins = np.asarray(r_bins, float)   # lower edges
        self.r_trans = (np.asarray(r_trans_mm, float)/1000)**2
        self.r_rot = np.radians(np.asarray(r_rot_deg, float))**2
        self.r_scale = np.ones(len(self.r_bins)) if r_scale is None else np.asarray(r_scale, float)

    def R(self, h):
        k = int(np.searchsorted(self.r_bins, h, side='right'))-1
        k = min(max(k, 0), len(self.r_bins)-1)
        return np.diag(np.r_[[self.r_rot[k]]*3, [self.r_trans[k]]*3])*self.r_scale[k]

    def Q(self, mode, R_hat):
        """Body-frame process stats; translation rotated into the world frame."""
        Qt = R_hat @ np.diag(self.q_trans[mode]) @ R_hat.T
        Q = np.zeros((6, 6)); Q[:3, :3] = np.diag(self.q_rot[mode]); Q[3:, 3:] = Qt
        return Q


class IMMFilter:
    def __init__(self, params, T0_world, h0=0.0, R_override=None):
        self.p = params
        self.R_of = R_override or params.R
        P0 = self.R_of(h0)
        self.x = [T0_world.copy(), T0_world.copy()]
        self.P = [P0.copy(), P0.copy()]
        self.mu = np.array([1.0, 0.0])
        self.prior = None

    def predict(self, M_effector, closed):
        """Mix, then propagate each mode. M_effector = E_k E_{k-1}^-1 (world)."""
        Pi = self.p.switch['closed' if closed else 'open']   # Pi[i, j] = P(mode j at k | mode i at k-1)
        c = self.mu @ Pi
        xs, Ps = [], []
        for j in (STATIC, HELD):
            w = Pi[:, j]*self.mu/max(c[j], 1e-300)
            ref = self.x[int(np.argmax(w))]
            d = [boxminus(self.x[i], ref) for i in (STATIC, HELD)]
            mean = sum(w[i]*d[i] for i in (STATIC, HELD))
            xm = boxplus(ref, mean)
            Pm = sum(w[i]*(self.P[i]+np.outer(d[i]-mean, d[i]-mean)) for i in (STATIC, HELD))
            if j == HELD:
                F = np.eye(6); F[3:, 3:] = M_effector[:3, :3]
                xm = M_effector @ xm; Pm = F @ Pm @ F.T
            xs.append(xm); Ps.append(Pm+self.p.Q(j, xm[:3, :3]))
        self.x, self.P, self.mu = xs, Ps, c/c.sum()
        self.prior = (int(np.argmax(self.mu)), [x.copy() for x in xs])
        return xs[int(np.argmax(self.mu))]

    def update(self, z_world, h, R=None):
        """R: optional full 6x6 measurement covariance (learned R, stage 3b); default R(h) from the parameters."""
        R = self.R_of(h) if R is None else R
        lik = np.zeros(2)
        for j in (STATIC, HELD):
            nu = boxminus(z_world, self.x[j]); S = self.P[j]+R
            if not np.all(np.isfinite(S)):        # R = inf: no update (degenerate hide case)
                lik[j] = 1.0; continue
            Si = np.linalg.inv(S); K = self.P[j] @ Si
            self.x[j] = boxplus(self.x[j], K @ nu)
            self.P[j] = (np.eye(6)-K) @ self.P[j]
            self.P[j] = (self.P[j]+self.P[j].T)/2
            lik[j] = np.exp(-.5*nu @ Si @ nu)/np.sqrt(np.linalg.det(2*np.pi*S))
        post = self.mu*lik
        if post.sum() > 0 and np.all(np.isfinite(post)):
            self.mu = post/post.sum()
        return self.output()

    def output(self):
        return self.x[int(np.argmax(self.mu))].copy()


class BiasParams:
    """Stage-3c AR(1) measurement-bias tables per h bin (scripts/fit_bias_params.py); isotropic rot / trans."""
    def __init__(self, bias):
        self.bins = np.asarray(bias['bins'], float)
        self.a = dict(rot=np.asarray(bias['a_rot'], float), trans=np.asarray(bias['a_trans'], float))
        self.sb2 = dict(rot=np.radians(np.asarray(bias['s_b_rot_deg'], float))**2, trans=(np.asarray(bias['s_b_trans_mm'], float)/1000)**2)
        self.sv2 = dict(rot=np.radians(np.asarray(bias['s_v_rot_deg'], float))**2, trans=(np.asarray(bias['s_v_trans_mm'], float)/1000)**2)

    def k(self, h):
        return min(max(int(np.searchsorted(self.bins, h, side='right'))-1, 0), len(self.bins)-1)

    def vec(self, table, h):
        k = self.k(h)
        return np.r_[[table['rot'][k]]*3, [table['trans'][k]]*3]


class IMMBiasFilter:
    """IMM over [pose error (6), measurement bias b (6)] (docs/OMY_BIAS_FILTER_PLAN.md).

    z boxminus x = xi + b + v. Bias: b_k = a(h_k) b_{k-1} + w, Var(w) = max(sb2(h_k) - a^2 sb2(h_{k-1}), (1-a^2) sb2(h_k)).
    Pose prediction, switching and Q as IMMFilter. Bias propagation is applied in update(), where h_k is known.
    """
    def __init__(self, params, bias, T0_world, h0=0.0, scaled=False, freeze_above=None):
        """scaled: stage 3d propagation, b/s_b(h) is AR(1) (docs/OMY_BIAS_FILTER2_PLAN.md).
        freeze_above: if set, mode probabilities are not updated from the likelihood when h > freeze_above."""
        self.p, self.bp = params, bias
        self.scaled, self.freeze_above = scaled, freeze_above
        P0 = np.zeros((12, 12)); P0[:6, :6] = params.R(h0); P0[6:, 6:] = np.diag(bias.vec(bias.sb2, h0))
        self.x = [T0_world.copy(), T0_world.copy()]
        self.b = [np.zeros(6), np.zeros(6)]
        self.P = [P0.copy(), P0.copy()]
        self.mu = np.array([1.0, 0.0])
        self.h_prev = h0
        self.prior = None

    def predict(self, M_effector, closed):
        Pi = self.p.switch['closed' if closed else 'open']
        c = self.mu @ Pi
        xs, bs, Ps = [], [], []
        for j in (STATIC, HELD):
            w = Pi[:, j]*self.mu/max(c[j], 1e-300)
            ref = self.x[int(np.argmax(w))]
            d = [np.r_[boxminus(self.x[i], ref), self.b[i]] for i in (STATIC, HELD)]
            mean = sum(w[i]*d[i] for i in (STATIC, HELD))
            xm = boxplus(ref, mean[:6]); bm = mean[6:].copy()
            Pm = sum(w[i]*(self.P[i]+np.outer(d[i]-mean, d[i]-mean)) for i in (STATIC, HELD))
            if j == HELD:
                F = np.eye(12); F[3:6, 3:6] = M_effector[:3, :3]
                xm = M_effector @ xm; Pm = F @ Pm @ F.T
            Pm = Pm.copy(); Pm[:6, :6] += self.p.Q(j, xm[:3, :3])
            xs.append(xm); bs.append(bm); Ps.append(Pm)
        self.x, self.b, self.P, self.mu = xs, bs, Ps, c/c.sum()
        self.prior = (int(np.argmax(self.mu)), [x.copy() for x in xs])
        return xs[int(np.argmax(self.mu))]

    def update(self, z_world, h):
        a = self.bp.vec(self.bp.a, h)
        sb2, sb2_prev = self.bp.vec(self.bp.sb2, h), self.bp.vec(self.bp.sb2, self.h_prev)
        if self.scaled:
            a = a*np.where(sb2_prev > 0, np.sqrt(sb2/np.where(sb2_prev > 0, sb2_prev, 1.)), 0.)
            qb = (1-self.bp.vec(self.bp.a, h)**2)*sb2
        else:
            qb = np.maximum(sb2-a**2*sb2_prev, (1-a**2)*sb2)
        Rv = np.diag(self.bp.vec(self.bp.sv2, h))
        F = np.eye(12); F[6:, 6:] = np.diag(a)
        H = np.hstack([np.eye(6), np.eye(6)])
        lik = np.zeros(2)
        for j in (STATIC, HELD):
            self.b[j] = a*self.b[j]
            P = F @ self.P[j] @ F.T; P[6:, 6:] += np.diag(qb)
            nu = boxminus(z_world, self.x[j])-self.b[j]
            S = H @ P @ H.T+Rv; Si = np.linalg.inv(S); K = P @ H.T @ Si
            dx = K @ nu
            self.x[j] = boxplus(self.x[j], dx[:6]); self.b[j] = self.b[j]+dx[6:]
            P = (np.eye(12)-K @ H) @ P
            self.P[j] = (P+P.T)/2
            lik[j] = np.exp(-.5*nu @ Si @ nu)/np.sqrt(np.linalg.det(2*np.pi*S))
        post = self.mu*lik
        frozen = self.freeze_above is not None and h > self.freeze_above
        if not frozen and post.sum() > 0 and np.all(np.isfinite(post)):
            self.mu = post/post.sum()
        self.h_prev = h
        return self.output()

    def output(self):
        return self.x[int(np.argmax(self.mu))].copy()
