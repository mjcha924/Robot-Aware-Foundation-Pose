"""Local PointNet++-style set abstraction and residual cross-attention.

Tensor-only reference backend, no additional custom CUDA extension. Hierarchical
sampling/grouping follows Qi et al., PointNet++ (2017); independently implemented.
"""
import torch
from torch import nn


def gather(points, indices):
    batch = torch.arange(points.shape[0], device=points.device)
    return points[batch.reshape((-1,) + (1,) * (indices.ndim - 1)), indices]


@torch.no_grad()
def farthest_points(xyz, count):
    count = min(count, xyz.shape[1])
    chosen = torch.zeros((len(xyz), count), dtype=torch.long, device=xyz.device)
    distance = torch.full(xyz.shape[:2], float('inf'), device=xyz.device)
    current = (xyz - xyz.mean(1, keepdim=True)).square().sum(-1).argmax(-1)
    for i in range(count):
        chosen[:, i] = current
        center = gather(xyz, current[:, None])
        distance = torch.minimum(distance, (xyz - center).square().sum(-1))
        current = distance.argmax(-1)
    return chosen


def group(xyz, count, radius, neighbors):
    """Shared FPS centres + k-nearest neighbours with radius mask (both encoders).

    Returns centre indices [B,S], centres [B,S,3], neighbour indices [B,S,K] and the
    radius validity mask [B,S,K]; K = min(neighbors, P). Radius is in the caller's
    (diameter-normalised) coordinates.
    """
    centers_idx = farthest_points(xyz, count)
    centers = gather(xyz, centers_idx)
    distance = torch.cdist(centers, xyz)
    distances, idx = distance.topk(min(neighbors, xyz.shape[1]), largest=False)
    return centers_idx, centers, idx, distances <= radius


class SetAbstraction(nn.Module):
    def __init__(self, feature_dim, width, count, radius, neighbors=16):
        super().__init__()
        self.count, self.radius, self.neighbors = count, radius, neighbors
        self.mlp = nn.Sequential(nn.Linear(feature_dim + 3, width), nn.LayerNorm(width),
                                 nn.GELU(), nn.Linear(width, width), nn.GELU())

    def forward(self, xyz, features):
        _, centers, idx, valid = group(xyz, self.count, self.radius, self.neighbors)
        local = torch.cat((gather(xyz, idx) - centers[:, :, None], gather(features, idx)), -1)
        encoded = self.mlp(local).masked_fill(~valid[..., None], -torch.inf)
        return centers, encoded.max(2).values  # centers are sampled points: >=1 valid neighbor


class RobotEncoder(nn.Module):
    """PointNet++-style encoder (independent implementation): point_encoder='pointnet2'."""
    def __init__(self, dim=512, counts=(128, 32)):
        super().__init__()
        self.sa1 = SetAbstraction(8, 64, counts[0], .15)
        self.sa2 = SetAbstraction(64, 128, counts[1], .35)
        self.project = nn.Linear(128, dim)
        self.position = nn.Sequential(nn.Linear(3, dim), nn.GELU(), nn.Linear(dim, dim))

    def forward(self, points):
        check_points(points)
        xyz, features = self.sa1(points[..., :3], points[..., 3:])
        xyz, features = self.sa2(xyz, features)
        return self.project(features) + self.position(xyz)


def check_points(points):
    if points.ndim != 3 or points.shape[-1] != 11 or points.shape[1] == 0:
        raise ValueError('expected nonempty [B,P,11] point features')
    if not torch.isfinite(points).all():
        raise ValueError('non-finite points')


class LocalVectorAttentionAbstraction(nn.Module):
    """PTv1-inspired local vector attention over the same FPS/kNN/radius groups.

    Not the full Point Transformer backbone (docs/OMY_POINT_TRANSFORMER_DESIGN.md 3):
      h = GELU(LN(Linear(D,W) f));  hc = h[centre];  hj = h[neighbour]
      delta = MLP_pos(centre_xyz - neighbour_xyz)
      logits = MLP_w(Q hc - K hj + delta);  masked neighbours -> -inf
      a = softmax over the neighbour axis, independently per channel
      out = GELU(LN(Linear(W,W)(sum_j a * (V hj + delta)) + hc))
    """
    def __init__(self, feature_dim, width, count, radius, neighbors=16):
        super().__init__()
        self.count, self.radius, self.neighbors = count, radius, neighbors
        self.input = nn.Sequential(nn.Linear(feature_dim, width), nn.LayerNorm(width), nn.GELU())
        self.query, self.key, self.value = (nn.Linear(width, width) for _ in range(3))
        self.delta = nn.Sequential(nn.Linear(3, width), nn.GELU(), nn.Linear(width, width))
        self.weight = nn.Sequential(nn.Linear(width, width), nn.GELU(), nn.Linear(width, width))
        self.output = nn.Linear(width, width)
        self.norm = nn.LayerNorm(width)
        self.last_attention = None  # set only when record_attention is True (tests/diagnostics)
        self.record_attention = False

    def attend(self, xyz, h, centers_idx, centers, idx, valid):
        """Aggregation for given groups; exposed so tests can fix the neighbour tensors."""
        if not valid.any(-1).all():
            raise ValueError('local attention: a centre has no valid neighbour within the radius')
        hc, hj = gather(h, centers_idx), gather(h, idx)
        delta = self.delta(centers[:, :, None] - gather(xyz, idx))
        logits = self.weight(self.query(hc)[:, :, None] - self.key(hj) + delta)
        attention = logits.masked_fill(~valid[..., None], -torch.inf).softmax(2)
        if self.record_attention:
            self.last_attention = attention.detach()
        aggregate = (attention * (self.value(hj) + delta)).sum(2)
        return nn.functional.gelu(self.norm(self.output(aggregate) + hc))

    def forward(self, xyz, features):
        centers_idx, centers, idx, valid = group(xyz, self.count, self.radius, self.neighbors)
        return centers, self.attend(xyz, self.input(features), centers_idx, centers, idx, valid)


class PointTransformerEncoder(nn.Module):
    """point_encoder='point_transformer_local': same centres/neighbours/widths/output as RobotEncoder."""
    def __init__(self, dim=512, counts=(128, 32)):
        super().__init__()
        self.sa1 = LocalVectorAttentionAbstraction(8, 64, counts[0], .15)
        self.sa2 = LocalVectorAttentionAbstraction(64, 128, counts[1], .35)
        self.project = nn.Linear(128, dim)
        self.position = nn.Sequential(nn.Linear(3, dim), nn.GELU(), nn.Linear(dim, dim))

    def forward(self, points):
        check_points(points)
        xyz, features = self.sa1(points[..., :3], points[..., 3:])
        xyz, features = self.sa2(xyz, features)
        return self.project(features) + self.position(xyz)


# Robot-representation ablation (docs/OMY_ROBOT_REPR_PLAN.md). Robot rows come first, ordered by sorted
# link name with these per-link counts (omy_sequence: 512 rows over 11 OMY links incl. 'world').
OMY_LINK_COUNTS = (47,) * 6 + (46,) * 5
REPR_INIT_SEED_OFFSET = 0x52455052


class LinkTokenEncoder(nn.Module):
    """point_encoder='link_tokens': robot rows -> one token per link from per-link summary statistics
    (centroid, 6 second moments about the centroid, mean normal; hypothesis frame / diameter) + link embedding;
    CAD rows -> the pointnet2 RobotEncoder (same module/initialisation as the reference arm)."""
    def __init__(self, cad_encoder, dim=512, link_counts=OMY_LINK_COUNTS):
        super().__init__()
        self.cad_encoder, self.link_counts = cad_encoder, tuple(link_counts)
        self.mlp = nn.Sequential(nn.Linear(12, 128), nn.GELU(), nn.Linear(128, dim))
        self.embedding = nn.Parameter(torch.randn(len(self.link_counts), dim) * .02)

    def link_stats(self, points):
        flag = points[..., 9]
        n = sum(self.link_counts)
        if points.shape[1] < n or not bool((flag[:, :n] == 1).all()) or not bool((flag[:, n:] == 0).all()):
            raise ValueError(f'link_tokens needs {n} leading robot rows followed by CAD rows')
        stats = []
        for chunk in points[:, :n].split(self.link_counts, 1):
            xyz, normal = chunk[..., :3], chunk[..., 3:6]
            mean = xyz.mean(1)
            d = xyz - mean[:, None]
            cov = torch.einsum('bpi,bpj->bij', d, d) / chunk.shape[1]
            iu = torch.triu_indices(3, 3)
            stats.append(torch.cat((mean, cov[:, iu[0], iu[1]], normal.mean(1)), -1))
        return torch.stack(stats, 1)

    def forward(self, points):
        check_points(points)
        n = sum(self.link_counts)
        links = self.mlp(self.link_stats(points)) + self.embedding
        return torch.cat((links, self.cad_encoder(points[:, n:])), 1)


class GlobalPointNet(nn.Module):
    """point_encoder='pointnet_global': vanilla PointNet (shared per-point MLP over all 11 channels, max pool)
    -> a single global token; no sampling, grouping or locality."""
    def __init__(self, dim=512):
        super().__init__()
        self.mlp = nn.Sequential(nn.Linear(11, 64), nn.LayerNorm(64), nn.GELU(), nn.Linear(64, 128), nn.GELU(),
                                 nn.Linear(128, dim))

    def forward(self, points):
        check_points(points)
        return self.mlp(points).max(1, keepdim=True).values


POINT_ENCODERS = ('pointnet2', 'point_transformer_local', 'link_tokens', 'pointnet_global')
POINT_ENCODER_VERSION = {'pointnet2': 'pointnet2-ssg-mlp-max-v1',
                         'point_transformer_local': 'ptv1-local-vector-attention-v1',
                         'link_tokens': 'link-summary-tokens-v1', 'pointnet_global': 'pointnet-global-max-v1'}
# Seed offset for the encoder-specific layers of point_transformer_local (independent RNG stream).
PT_INIT_SEED_OFFSET = 0x50547631


def encoder_architecture(point_encoder='pointnet2', dim=512, counts=(128, 32)):
    if point_encoder not in POINT_ENCODERS:
        raise ValueError('unknown point encoder: ' + repr(point_encoder))
    meta = dict(point_encoder=point_encoder, point_encoder_version=POINT_ENCODER_VERSION[point_encoder],
                point_dim=int(dim), point_counts=[int(c) for c in counts], point_widths=[64, 128],
                point_radii=[.15, .35], point_neighbors=16, point_input='[B,P,11] xyz/diameter, normal, velocity, robot flag, velocity validity',
                point_centers='farthest point sampling, shared with pointnet2')
    if point_encoder == 'pointnet2':
        meta.update(point_relative_xyz='neighbour - centre', point_aggregation='MLP then max over valid neighbours')
    elif point_encoder == 'link_tokens':
        meta.update(point_link_counts=list(OMY_LINK_COUNTS),
                    point_aggregation='robot: per-link [centroid, second moments, mean normal] -> MLP(12,128,dim) + link embedding; '
                                      'CAD rows: pointnet2 encoder (shared init)',
                    point_init='pointnet2 built first under the run seed; link layers from torch.initial_seed()+0x52455052 in a forked RNG')
    elif point_encoder == 'pointnet_global':
        meta.update(point_aggregation='shared MLP(11,64,128,dim) over all rows, max pool -> 1 token',
                    point_init='pointnet2 built first under the run seed (unused); global layers from torch.initial_seed()+0x52455052 in a forked RNG')
    else:
        meta.update(point_relative_xyz='centre - neighbour',
                    point_aggregation='vector attention: softmax over neighbours per channel, value + delta',
                    point_init='project/position copied from pointnet2 init under the shared seed; '
                               'attention layers from torch.initial_seed() + 0x50547631 in a forked RNG')
    return meta


MODES = ('visual', 'cad-only', 'cad-only-768', 'geometry', 'geometry-random-robot', 'geometry-shuffled-robot', 'motion', 'robot-only')
# Geometry-channel models (motion channels zeroed); the variants differ only in their robot-row data.
GEOMETRY_MODES = ('geometry', 'geometry-random-robot', 'geometry-shuffled-robot')
# Modes whose input CAD rows differ from the cached 256; value = required CAD row count.
CAD_INPUT_POINTS = {'cad-only-768': 768}

# Fusion gate (docs/OMY_FRAME_GATE_HANDOFF.md 2.1). 'none' is the legacy F = V + alpha*C.
FUSION_GATES = ('none', 'frame', 'constant')
GATE_VERSION = 'frame-scalar-gate-v1'


def gate_architecture(fusion_gate='none', hidden=128):
    """Gate part of the metadata (exactly the pre-encoder-option architecture dict)."""
    if fusion_gate not in FUSION_GATES:
        raise ValueError(fusion_gate)
    if fusion_gate == 'none':
        return dict(fusion_gate='none')
    return dict(fusion_gate=fusion_gate, gate_version=GATE_VERSION, gate_hidden=hidden,
                gate_pooling='mean over tokens of V and C, layer_norm affine=False eps=1e-5, concat',
                gate_input='ones' if fusion_gate == 'constant' else 'pooled V,C',
                gate_init='last Linear weight=0 bias=0 -> g=0.5', multiplier='m = 2*sigmoid(u)', g0=.5)


# Fusion ablation (docs/OMY_FUSION_ABLATION_PLAN.md). 'cross_attention' is the legacy fusion and adds
# no metadata, so legacy and point-encoder checkpoints keep exactly their stored architecture dict.
FUSIONS = ('cross_attention', 'film', 'concat', 'joint', 'bicross', 'late')
FUSION_VERSION = 'fusion-ablation-v1'
FUSION_INIT_SEED_OFFSET = 0x46555331
FUSION_DESCRIPTION = {
    'film': 'extra = (1+gamma)*LN(V) + beta, (gamma,beta) = MLP(mean_tokens(C)) - LN(V)',
    'concat': 'extra = MLP([LN(V), mean_tokens(C)]) per visual token',
    'joint': 'extra = TransformerEncoderLayer(pre-norm, 4 heads, ff 512, dropout 0)([LN(V)+e_v; C+e_c])[:V] - LN(V)',
    'bicross': 'C2 = LN(C + MHA(C, LN(V), LN(V))); extra = MHA_legacy(LN(V), C2, C2)',
    'late': 'fused = V; trans/rot outputs += alpha*MLP([mean LN(V), mean C]) (output-level fusion)',
}


def fusion_architecture(fusion='cross_attention', aux_head=False):
    if fusion not in FUSIONS:
        raise ValueError('unknown fusion: ' + repr(fusion))
    meta = {}
    if fusion != 'cross_attention':
        meta.update(fusion=fusion, fusion_version=FUSION_VERSION, fusion_rule=FUSION_DESCRIPTION[fusion],
                    fusion_init='legacy modules built first (same RNG stream); fusion layers from torch.initial_seed()+0x46555331 in a forked RNG')
    if aux_head:
        meta.update(aux_head='proximity-v1', aux_rule='MLP(mean_tokens(fused)) -> min distance (m) robot surface to object at the target pose; training-only output')
    return meta


def architecture(fusion_gate='none', hidden=128, point_encoder='pointnet2', dim=512, counts=(128, 32),
                 fusion='cross_attention', aux_head=False):
    """Architecture metadata stored in checkpoints (gate + point encoder [+ fusion ablation])."""
    return dict(gate_architecture(fusion_gate, hidden), **encoder_architecture(point_encoder, dim, counts),
                **fusion_architecture(fusion, aux_head))


def checkpoint_architecture(saved):
    """Normalised architecture of a saved checkpoint.

    No metadata (legacy) and gate-only metadata (frame-gate era) are exactly the
    production pointnet2 encoder. Unknown or mismatching metadata fails; it is
    never reinterpreted.
    """
    arch = saved.get('architecture')
    if arch is None:
        arch = dict(fusion_gate='none')
    if arch.get('fusion_gate') not in FUSION_GATES:
        raise ValueError('unknown fusion gate in checkpoint: ' + repr(arch))
    if 'point_encoder' not in arch:
        if arch != gate_architecture(arch['fusion_gate']):
            raise ValueError('checkpoint gate metadata does not match this code: ' + repr(arch))
        return architecture(arch['fusion_gate'])
    if arch['point_encoder'] not in POINT_ENCODERS:
        raise ValueError('unknown point encoder in checkpoint: ' + repr(arch['point_encoder']))
    expected = architecture(arch['fusion_gate'], point_encoder=arch['point_encoder'],
                            dim=arch.get('point_dim', 512), counts=arch.get('point_counts', (128, 32)),
                            fusion=arch.get('fusion', 'cross_attention'), aux_head='aux_head' in arch)
    if arch != expected:
        raise ValueError('checkpoint architecture metadata does not match this code: ' + repr(arch))
    return arch


class FrameGate(nn.Module):
    """One scalar per sample: m = 2*sigmoid(MLP(z)), m = 1 at initialization.

    frame:    z = [LN(mean_L V), LN(mean_L C)]   (inputs are model tokens only; no GT)
    constant: z = ones of the same shape (input-independent learned global multiplier)
    """
    def __init__(self, dim=512, hidden=128, constant=False):
        super().__init__()
        self.dim, self.constant = dim, constant
        self.mlp = nn.Sequential(nn.Linear(2*dim, hidden), nn.GELU(), nn.Linear(hidden, 1))
        nn.init.zeros_(self.mlp[2].weight)
        nn.init.zeros_(self.mlp[2].bias)

    def forward(self, visual, extra):
        if self.constant:
            z = visual.new_ones((visual.shape[0], 2*self.dim))
        else:
            v = nn.functional.layer_norm(visual.mean(1), (self.dim,), eps=1e-5)
            c = nn.functional.layer_norm(extra.mean(1), (self.dim,), eps=1e-5)
            z = torch.cat((v, c), -1)
        return torch.sigmoid(self.mlp(z))  # raw g in (0,1), [B,1]


def select_cad_rows(points):
    """Keep only object-CAD rows (is_robot channel 9 == 0), in their original order.

    Rows are chosen by the flag, never by position. CAD xyz/normal and their
    original zero robot-flag/velocity/validity channels are kept unchanged; no
    robot rows are zeroed, padded or moved. Every sample must hold the same
    nonzero number of CAD rows so the batch stays rectangular.
    """
    flag = points[..., 9]
    if not torch.all((flag == 0) | (flag == 1)):
        raise ValueError('is_robot channel must be exactly 0 or 1')
    cad = flag == 0
    counts = cad.sum(1)
    if (counts == 0).any() or (counts != counts[0]).any():
        raise ValueError(f'cad-only needs the same nonzero CAD row count per sample, got {counts.tolist()}')
    return points[cad].reshape(points.shape[0], int(counts[0]), points.shape[-1])


class RobotConditionedRefiner(nn.Module):
    def __init__(self, upstream, dim=512, counts=(128, 32), mode='motion', fusion_gate='none',
                 point_encoder='pointnet2', fusion='cross_attention', aux_head=False):
        super().__init__()
        if mode not in MODES:
            raise ValueError(mode)
        if fusion_gate not in FUSION_GATES:
            raise ValueError(fusion_gate)
        if point_encoder not in POINT_ENCODERS:
            raise ValueError('unknown point encoder: ' + repr(point_encoder))
        if fusion_gate != 'none' and mode not in GEOMETRY_MODES:
            raise ValueError('fusion gate is defined for geometry modes only')
        if fusion not in FUSIONS:
            raise ValueError('unknown fusion: ' + repr(fusion))
        if fusion != 'cross_attention' and fusion_gate != 'none':
            raise ValueError('fusion ablation is defined with fusion_gate none only')
        self.upstream, self.mode, self.fusion_gate = upstream, mode, fusion_gate
        self.point_encoder = point_encoder
        # The pointnet2 encoder is always constructed first so the global RNG stream (shared
        # norms/attention/alpha init, DataLoader shuffle, dropout) is identical across encoders.
        self.robot_encoder = RobotEncoder(dim, counts)
        if point_encoder == 'point_transformer_local':
            reference = self.robot_encoder
            devices = [torch.cuda.current_device()] if torch.cuda.is_available() else []
            with torch.random.fork_rng(devices=devices):
                torch.manual_seed((int(torch.initial_seed()) + PT_INIT_SEED_OFFSET) % 2**63)
                encoder = PointTransformerEncoder(dim, counts)
            # Paired init: same-shaped output projection / centre position MLP as the baseline arm.
            encoder.project.load_state_dict(reference.project.state_dict())
            encoder.position.load_state_dict(reference.position.state_dict())
            self.robot_encoder = encoder
        elif point_encoder in ('link_tokens', 'pointnet_global'):
            reference = self.robot_encoder
            devices = [torch.cuda.current_device()] if torch.cuda.is_available() else []
            with torch.random.fork_rng(devices=devices):
                torch.manual_seed((int(torch.initial_seed()) + REPR_INIT_SEED_OFFSET) % 2**63)
                self.robot_encoder = LinkTokenEncoder(reference, dim) if point_encoder == 'link_tokens' else GlobalPointNet(dim)
        self.visual_norm, self.robot_norm = nn.LayerNorm(dim), nn.LayerNorm(dim)
        self.attention = nn.MultiheadAttention(dim, 4, batch_first=True, dropout=0)
        self.residual_scale = nn.Parameter(torch.tensor(.01))
        if fusion_gate != 'none':
            # Created after all shared modules and inside a forked RNG scope, so the shared
            # initial tensors and the global RNG state (DataLoader shuffle, dropout) are
            # identical to the legacy model for the same seed.
            devices = [torch.cuda.current_device()] if torch.cuda.is_available() else []
            with torch.random.fork_rng(devices=devices):
                torch.manual_seed(int(torch.initial_seed()) % 2**63)
                self.gate = FrameGate(dim, constant=fusion_gate == 'constant')
        self.fusion, self.dim = fusion, dim
        if fusion != 'cross_attention' or aux_head:
            # Built after every legacy module, in a forked RNG: legacy initial tensors and the global
            # RNG stream (DataLoader shuffle, head dropout) are identical to the reference arm.
            devices = [torch.cuda.current_device()] if torch.cuda.is_available() else []
            with torch.random.fork_rng(devices=devices):
                torch.manual_seed((int(torch.initial_seed()) + FUSION_INIT_SEED_OFFSET) % 2**63)
                if fusion == 'film':
                    self.film = nn.Sequential(nn.Linear(dim, dim), nn.GELU(), nn.Linear(dim, 2*dim))
                elif fusion == 'concat':
                    self.concat = nn.Sequential(nn.Linear(2*dim, dim), nn.GELU(), nn.Linear(dim, dim))
                elif fusion == 'joint':
                    self.joint = nn.TransformerEncoderLayer(dim, 4, dim_feedforward=dim, dropout=0, batch_first=True, norm_first=True)
                    self.type_embedding = nn.Parameter(torch.zeros(2, dim))
                elif fusion == 'bicross':
                    self.back_attention = nn.MultiheadAttention(dim, 4, batch_first=True, dropout=0)
                    self.back_norm = nn.LayerNorm(dim)
                elif fusion == 'late':
                    self.late = nn.Sequential(nn.Linear(2*dim, dim), nn.GELU(), nn.Linear(dim, 6))
                if aux_head:
                    self.aux = nn.Sequential(nn.Linear(dim, dim // 4), nn.GELU(), nn.Linear(dim // 4, 1))
            if fusion in ('film', 'concat', 'joint', 'late'):
                del self.attention   # constructed only to keep the legacy RNG stream; unused by these fusions
        self.aux_head = aux_head
        self.branch_dropout, self.branch_generator = 0., None   # training-only option (trainer sets it)
        self.gate_override = None   # inference-only raw g in [0,1]; never stored as architecture
        self.gate_log = None        # list -> per-call detached diagnostics
        for name in ('encodeA', 'encodeAB'):
            getattr(self.upstream, name).requires_grad_(False)
        self.train()

    def train(self, mode=True):
        super().train(mode)
        self.upstream.encodeA.eval()
        self.upstream.encodeAB.eval()
        return self

    def set_head_training(self, enabled):
        self.upstream.trans_head.requires_grad_(enabled)
        self.upstream.rot_head.requires_grad_(enabled)

    @torch.no_grad()
    def encode_visual(self, a, b):
        n = len(a)
        shared = self.upstream.encodeA(torch.cat((a, b), 0))
        paired = self.upstream.encodeAB(torch.cat((shared[:n], shared[n:]), 1).contiguous())
        return self.upstream.pos_embed(paired.flatten(2).transpose(1, 2))

    def forward_tokens(self, visual, points, bypass=False):
        fused = visual
        if self.mode != 'visual' and not bypass:
            if self.mode in GEOMETRY_MODES:
                points = points.clone()
                points[..., 6:9] = 0
                points[..., 10] = 0
            elif self.mode == 'robot-only':
                # Same channels as geometry (motion zeroed); the object CAD rows are absent.
                flag = points[..., 9]
                robot_rows = flag == 1
                counts = robot_rows.sum(1)
                if (counts == 0).any() or (counts != counts[0]).any():
                    raise ValueError('robot-only needs the same nonzero robot row count per sample')
                points = points[robot_rows].reshape(points.shape[0], int(counts[0]), points.shape[-1]).clone()
                points[..., 6:9] = 0
                points[..., 10] = 0
            elif self.mode in ('cad-only', 'cad-only-768'):
                # Same encoder/fusion/heads as geometry; the robot rows are absent.
                points = select_cad_rows(points)
                need = CAD_INPUT_POINTS.get(self.mode)
                if need is not None and points.shape[1] != need:
                    raise ValueError(f'{self.mode} needs {need} CAD rows, got {points.shape[1]}')
            robot = self.robot_norm(self.robot_encoder(points))
            normed = self.visual_norm(visual)
            keep = None
            if self.training and self.branch_dropout > 0:
                # per-sample branch dropout from a separate generator (global RNG stream untouched)
                keep = (torch.rand(len(visual), generator=self.branch_generator) >= self.branch_dropout).to(visual)[:, None, None]
            if self.fusion == 'cross_attention':
                extra, _ = self.attention(normed, robot, robot, need_weights=False)
            elif self.fusion == 'film':
                gamma, beta = self.film(robot.mean(1)).chunk(2, -1)
                extra = gamma[:, None] * normed + beta[:, None]
            elif self.fusion == 'concat':
                pooled = robot.mean(1, keepdim=True).expand(-1, visual.shape[1], -1)
                extra = self.concat(torch.cat((normed, pooled), -1))
            elif self.fusion == 'joint':
                tokens = torch.cat((normed + self.type_embedding[0], robot + self.type_embedding[1]), 1)
                extra = self.joint(tokens)[:, :visual.shape[1]] - normed
            elif self.fusion == 'bicross':
                back, _ = self.back_attention(robot, normed, normed, need_weights=False)
                robot2 = self.back_norm(robot + back)
                extra, _ = self.attention(normed, robot2, robot2, need_weights=False)
            elif self.fusion == 'late':
                delta = self.residual_scale * self.late(torch.cat((normed.mean(1), robot.mean(1)), -1))
                if keep is not None:
                    delta = delta * keep[:, 0]
                extra = None
            if keep is not None and extra is not None:
                extra = extra * keep
            if extra is None:
                fused, g = visual, None
            elif self.fusion_gate == 'none' and self.gate_override is None:
                fused = visual + self.residual_scale * extra
                g = None
            else:
                if self.fusion_gate == 'none':
                    raise ValueError('gate override needs a gated checkpoint')
                g = self.gate(visual, extra)
                if self.gate_override is not None:
                    g = torch.full_like(g, float(self.gate_override))
                fused = visual + self.residual_scale * (2*g)[:, :, None] * extra
            if self.gate_log is not None and extra is not None:
                with torch.no_grad():
                    m = torch.ones((len(visual), 1), device=visual.device) if g is None else 2*g
                    contrib = (self.residual_scale * m[:, :, None] * extra).flatten(1).norm(dim=1)
                    ratio = contrib / (visual.flatten(1).norm(dim=1) + 1e-8)
                    self.gate_log.append(dict(g=None if g is None else g.detach().flatten().cpu().tolist(),
                                              m=m.detach().flatten().cpu().tolist(), alpha=float(self.residual_scale),
                                              residual_ratio=ratio.detach().cpu().tolist(),
                                              override=self.gate_override))
        out = {'trans': self.upstream.trans_head(fused).mean(1),
               'rot': self.upstream.rot_head(fused).mean(1)}
        if self.fusion == 'late' and self.mode != 'visual' and not bypass:
            out['trans'] = out['trans'] + delta[:, :3]
            out['rot'] = out['rot'] + delta[:, 3:]
        if self.aux_head:
            out['aux'] = self.aux(fused.mean(1))[:, 0]
        return out

    def forward(self, a, b, points, bypass=False):
        return self.forward_tokens(self.encode_visual(a, b), points, bypass)
