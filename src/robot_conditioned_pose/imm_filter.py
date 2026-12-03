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
