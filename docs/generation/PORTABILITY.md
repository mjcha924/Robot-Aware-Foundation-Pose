# Robot portability and qualification limits

The pipeline provides reusable infrastructure for robot-aware synthetic data.
It is not an automatic converter for arbitrary robot arms, and a passing render
does not establish useful tracking data.

The [new diversity qualification](diversity-20261202/README.md) demonstrates the selected OMY box/cylinder cells and one native Franka compact/desk trial with the additional numerical controller-Jacobian check. The [earlier Franka POC](franka-20261202/README.md) covers all three box conditions. Both remain configuration-specific evidence.

## What is shared

- Deterministic episode plans, parent groups, development split, and separate
  physics and appearance seeds.
- Stage execution, fresh attempt directories, source hashes, logs, explicit
  failure reports, and serialized GPU access.
- Synchronous RGB-D capture with measured image/physics timestamps.
- Tree kinematics with revolute, prismatic, and fixed joints, explicit base
  transforms, and measured positions for every moving joint.
- Canonical robot mesh export, measured-state geometry replay, and per-frame
  mask/depth checks.
- Public RGB-D and robot observations separated from privileged object poses,
  contacts, and phase labels.
- Packaging, visibility checks, review videos, and independent delivery audits.
- Lighting replay from recorded state, with physical geometry held fixed.

## What each robot still needs

| Requirement | Why it is robot-specific |
| --- | --- |
| Correct asset and joint inventory | Joint axes, frames, units, limits, collisions, inertia, and materials must match the actual simulated mechanism. |
| A native control adapter | Reachable trajectories, drive gains, grasp frames, and opening/closing commands differ between arms and grippers. |
| Canonical visual meshes | Each link needs body-local geometry checked against independent simulator observations. |
| A physical interaction contract | The current grasp validator expects two identified finger contact links. Suction, three-finger, or dexterous hands need different evidence and validators. |
| Object and scene qualification | A controller that holds one box has not thereby qualified cylinders, irregular objects, different friction, or different workspaces. |
| Full acceptance runs | Noncontact occlusion, grasp/transport, and supported release/retreat must each pass the applicable physical, visibility, geometry, and packaging checks. |

The Franka adapter currently permits the box only. The plan still lists the
larger intended object/repetition matrix; unsupported objects are rejected
before capture. A successful environment preflight confirms dependencies, not
physical or dataset correctness.

## Current assumptions

- The shared FK implementation requires an articulated **tree**. Closed loops,
  deformable links, tendon mechanics, and floating joints need additional support.
  Coupled or mimic joints must have measured states; FK does not invent them.
- Current task captures use a fixed-base arm, a rigid target, a table, and known
  scene paths such as `/World/Robot`, `/World/Target`, and `/World/sensor`.
- The OMY asset disables robot self-collisions. Target contact and table support
  are checked, but the current acceptance contract does not certify arm
  self-collision clearance. Qualifying a new arm also requires inspecting its
  collision filtering and authored collision shapes.
- Current packaging and qualification use a fixed pinhole camera, 640 × 480
  images, 30 Hz observations, and a 120 Hz physics configuration. These are
  explicit constraints, not a claim that arbitrary sensors are already supported.
- Current Franka physics is deterministic joint-drive execution. Its physics seed
  is recorded as episode provenance; changing that seed alone does not randomize
  friction, mass, or control. Configured target positions and repetitions supply
  the current physical variation. Broad domain randomization is not implemented.
- Revolute observations use radians; prismatic observations use metres. New
  typed-robot packages carry units in joint order under `robot_tracking`.
  Historical OMY packages retain their `omy_tracking` extension.
- Some shared tools retain historical OMY filenames for compatibility. Their
  support for typed inventories does not make every physical assumption generic.

## Evidence needed before a broader claim

1. Pass all three conditions on each supported robot/object configuration.
2. Complete multiple physical repetitions and audit episode grouping and splits.
3. Review lighting derivatives over time, package them portably, and regenerate
   any appearance-dependent feature caches.
4. Evaluate a tracking system with a controlled baseline and the new data,
   reporting failures as well as aggregate accuracy.
5. Test real sensor data before claiming simulation-to-real robustness.

The December 1 release is a development qualification snapshot. New qualification
results should be read alongside their recorded source hashes and acceptance
reports; they do not retroactively change that release's scope.
