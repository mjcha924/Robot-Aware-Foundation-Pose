import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from robot_conditioned_pose.imm_filter import IMMFilter, IMMParams, boxplus, boxminus, so3_exp, so3_log  # noqa: E402


def params(**kw):
    d = dict(switch_closed=[[.995, .005], [.005, .995]], switch_open=[[.998, .002], [.2, .8]],
             q_rot_deg={0: [.5]*3, 1: [.5]*3}, q_trans_mm={0: [.3]*3, 1: [.3]*3},
             r_bins=[0, .5, .9], r_trans_mm=[.3, 1, 3], r_rot_deg=[1, 2, 3])
    d.update(kw)
    return IMMParams(**d)


def pose(t=(0, 0, 0), w=(0, 0, 0)):
    T = np.eye(4); T[:3, :3] = so3_exp(np.array(w, float)); T[:3, 3] = t
    return T


def test_boxplus_boxminus_roundtrip_and_log_near_pi():
    rng = np.random.default_rng(0)
    for _ in range(20):
        A = pose(rng.normal(size=3), rng.normal(size=3)); xi = rng.normal(size=6)*.3
        assert np.allclose(boxminus(boxplus(A, xi), A), xi, atol=1e-9)
    w = np.array([0, 0, np.pi-1e-8])
    assert np.allclose(so3_exp(so3_log(so3_exp(w))), so3_exp(w), atol=1e-6)


def test_degenerate_settings_reproduce_hide_hold_decisions():
    """R = 0 when visible -> output is the measurement; R = inf when hidden -> output is the static prediction."""
    R = lambda h: np.zeros((6, 6)) if h <= .85 else np.diag([np.inf]*6)
    f = IMMFilter(params(switch_closed=[[1, 0], [1, 0]], switch_open=[[1, 0], [1, 0]]), pose(), R_override=R)
    M = pose((.05, 0, 0))                          # hand moves; static-only model ignores it
    f.predict(M, True); z = pose((.001, .002, 0), (.01, 0, 0))
    assert np.allclose(f.update(z, .1), z, atol=1e-9)
    prior = f.predict(M, True)
    assert np.allclose(prior, z, atol=1e-12)        # static prediction = previous output
    assert np.allclose(f.update(pose((.3, 0, 0)), .95), z, atol=1e-12)


def test_mode_probability_moves_to_held_when_measurements_follow_the_hand():
    f = IMMFilter(params(), pose())
    T = pose(); M = pose((.004, 0, 0))
    for _ in range(30):
        f.predict(M, True); T = M @ T
        f.update(T, .1)
    assert f.mu[1] > .9 and np.allclose(f.output()[:3, 3], T[:3, 3], atol=1e-3)


def test_hidden_frames_trust_measurement_less():
    a = IMMFilter(params(), pose()); b = IMMFilter(params(), pose())
    for f in (a, b):
        f.predict(pose(), False)
    z = pose((.005, 0, 0))
    da = a.update(z, .1)[0, 3]; db = b.update(z, .95)[0, 3]
    assert 0 < db < da < .005


def test_explicit_R_matches_table_R():
    p = params()
    T0 = np.eye(4); z = boxplus(T0, np.r_[.01, 0, 0, .002, 0, 0])
    a, b = IMMFilter(p, T0), IMMFilter(p, T0)
    a.predict(np.eye(4), False); b.predict(np.eye(4), False)
    assert np.allclose(a.update(z, .5), b.update(z, .5, R=p.R(.5)))
    assert np.allclose(a.mu, b.mu)


def bias_params(a=.99, sb_t=5., sv_t=.3):
    from robot_conditioned_pose.imm_filter import BiasParams
    n = 2
    return BiasParams(dict(bins=[0, .85], a_rot=[0, a], a_trans=[0, a], s_b_rot_deg=[0, 3.], s_b_trans_mm=[0, sb_t],
                           s_v_rot_deg=[.5, .5], s_v_trans_mm=[sv_t, sv_t]))


def test_bias_filter_holds_pose_against_persistent_hidden_pull():
    from robot_conditioned_pose.imm_filter import IMMBiasFilter
    T0 = np.eye(4); z = pose(t=(.004, 0, 0))     # 4 mm persistent offset while hidden
    fb, fp = IMMBiasFilter(params(), bias_params(), T0), IMMFilter(params(), T0)
    for _ in range(60):
        fb.predict(np.eye(4), False); fp.predict(np.eye(4), False)
        ob = fb.update(z, .95); op = fp.update(z, .95)
    assert ob[0, 3] < .5*op[0, 3]       # plain filter is pulled toward z; the bias absorbs most of it


def test_bias_filter_follows_visible_measurements():
    from robot_conditioned_pose.imm_filter import IMMBiasFilter
    T0 = np.eye(4); z = pose(t=(.004, 0, 0))
    fb = IMMBiasFilter(params(), bias_params(), T0)
    for _ in range(30):
        fb.predict(np.eye(4), False); out = fb.update(z, 0.)
    assert abs(out[0, 3]-.004) < 5e-4


def test_scaled_bias_shrinks_when_occlusion_ends():
    from robot_conditioned_pose.imm_filter import IMMBiasFilter, BiasParams
    bp = BiasParams(dict(bins=[0, .85], a_rot=[.99, .99], a_trans=[.99, .99], s_b_rot_deg=[.5, 3.], s_b_trans_mm=[.3, 5.],
                         s_v_rot_deg=[.2, .5], s_v_trans_mm=[.1, .3]))
    T0 = np.eye(4); zh = pose(t=(.004, 0, 0))
    fs, fu = IMMBiasFilter(params(), bp, T0, scaled=True), IMMBiasFilter(params(), bp, T0)
    for _ in range(60):
        for f in (fs, fu):
            f.predict(np.eye(4), False); f.update(zh, .95)
    for _ in range(10):        # visible again, measurement at the true pose
        for f in (fs, fu):
            f.predict(np.eye(4), False); f.update(T0, 0.)
    bs, bu = abs(fs.b[0][3]), abs(fu.b[0][3])
    assert bs < .3*bu
    assert abs(fs.output()[0, 3]) < abs(fu.output()[0, 3])


def test_mode_freeze_ignores_hidden_likelihood():
    from robot_conditioned_pose.imm_filter import IMMBiasFilter
    M = pose(t=(.002, 0, 0))           # gripper moves 2 mm per frame; the hidden measurement follows it
    ff, fn = IMMBiasFilter(params(), bias_params(), np.eye(4), freeze_above=.85), IMMBiasFilter(params(), bias_params(), np.eye(4))
    zt = np.eye(4)
    for _ in range(40):
        zt = M @ zt
        for f in (ff, fn):
            f.predict(M, True); f.update(zt, .95)
    assert ff.mu[1] < fn.mu[1]
    assert abs(ff.output()[0, 3]) < abs(fn.output()[0, 3])


def test_default_bias_filter_unchanged_by_new_options():
    from robot_conditioned_pose.imm_filter import IMMBiasFilter
    a, b = IMMBiasFilter(params(), bias_params(), np.eye(4)), IMMBiasFilter(params(), bias_params(), np.eye(4), scaled=False, freeze_above=None)
    for k in range(20):
        z = pose(t=(.001*k, 0, 0))
        for f in (a, b):
            f.predict(np.eye(4), k % 2 == 0); f.update(z, .5 if k < 10 else .95)
    assert np.allclose(a.output(), b.output()) and np.allclose(a.mu, b.mu)


def test_gripper_closed_omy_unchanged_and_closed_below():
    from robot_conditioned_pose.tracking_policy import gripper_closed
    names = ['a', 'f1', 'f2']
    omy = dict(fingers=['f1', 'f2'], gripper_closed_threshold=.45)
    assert gripper_closed(names, [0, .8, .8], omy) and not gripper_closed(names, [0, .1, .1], omy)
    franka = dict(fingers=['f1', 'f2'], gripper_closed_threshold=.02, closed_below=True)
    assert gripper_closed(names, [0, .015, .015], franka) and not gripper_closed(names, [0, .04, .04], franka)


def test_grasp_handover_radius():
    from robot_conditioned_pose.tracking_policy import grasp_handover_radius
    assert abs(grasp_handover_radius(0.114) - 0.087) < 1e-12
