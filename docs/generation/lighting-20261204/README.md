# Complete lighting coverage for the accepted collection

**34 physical sequences × 3 illumination recipes = 102 sequence variants / 46,287 observation frame views.**

This release adds **68 qualified lighting derivatives / 30,858 rendered frame views**. It adds zero physical executions. Every sequence in the declared input physical collection now has both lighting variants; these variants are separate from the original baseline observations.

[Pipeline design, acceptance policy and reproduction](../LIGHTING.md) · [Data and checksums](DATA.md) · [Portable combined index](collection_index.json)

## What changed

The lighting stage now runs recorded-state rendering, independent image/geometry and temporal checks, cache-safe packaging, public-reader/schema/FK/video audits, checksum sealing, and complete-grid accounting. Lighting images are delivered as usable RGB-D sequences with the original geometry, poses and timestamps. Original physical reports remain separately identified as inherited evidence. No baseline dataset is overwritten.

Every accepted physical parent receives every declared lighting recipe. This balances lighting exposure within this collection without changing its underlying object/robot/motion imbalance or creating independent trials.

Weak diffuse illumination tests reduced illumination; side lighting changes direction, shading and shadow placement. Both preserve the camera, object, motion and context for each physical parent, enabling controlled appearance comparisons. Light values are simulator intensities, not measured lux. All lights remain constant during each episode.

## Completeness and correctness

![Every parent has every declared lighting condition](media/lighting_coverage.png)

The grid includes every robot, object, condition, motion, context and camera represented in the declared input physical collection, including the recently added viewpoint and motion/context cases. These are related development/train variants; the wider planned robot/camera/condition matrix is still incomplete.

![Measured lighting effects and consistency](media/lighting_quality.png)

All masks match the physical parents pixel-for-pixel. Replay depth validity matches, depth p95 error is at most 1 mm and maximum error at most 3 mm under the declared policy. Canonical samples retain the original depth/masks/labels after these checks. Every derivative also passes its exposure/visible-target and relative temporal-brightness checks, then the portable delivery audit. [Per-variant measurements](evidence/quality_summary.json).

Exposure thresholds are development quality checks, not a proof of photorealism, absence of every local flicker artifact, tracking improvement, or unbiased real-world performance. No model was trained or evaluated for this release.

The plotted depth differences compare exported uint16 millimetre images, after quantization. All 68 derivatives have identical exported depth values to their parents; the separate floating-point simulator replay checks are retained in the replay-evidence archives.

Across these derivatives, the mean absolute RGB change is 34.99–62.77 levels on the 8-bit scale. The largest adjacent log-luminance-ratio jump is 0.00443 (rounded up), below the 0.15 policy limit. These measure appearance change and relative temporal consistency, not tracking accuracy.

## What this collection varies, and why

The counts below describe physical parents before lighting replay. Each parent receives all three lighting settings. They are coverage counts, not balanced independent experimental trials. [Broader scenario design](../DIVERSITY.md) and [camera rationale](../CAMERAS.md) explain the physical pipeline choices.

| Factor | Delivered physical-parent counts | Reason for inclusion |
| --- | --- | --- |
| robot | omy: 31; franka_panda: 3 | Exercise the shared data contract across OMY and Panda kinematics; each robot still needs a qualified controller and asset configuration. |
| object | box: 20; cylinder: 14 | Vary box/cylinder shape and silhouettes, including cylindrical rotational ambiguity. |
| scenario | grasp_transport: 13; partial_occlusion: 11; release_retreat: 10 | Cover visibility loss without object motion, physical carry, and supported release with retreat. |
| motion | compact: 17; wide_arc: 9; pause_reverse: 8 | Vary movement extent and temporal behavior through compact paths, wider arcs, and pauses/reversals. |
| context | shelf_backdrop: 8; workbench: 11; desk: 15 | Vary nearby surfaces and backgrounds across workbench, desk, and shelf-backdrop scenes. |
| viewpoint | baseline: 19; oblique_right: 6; overhead: 2; oblique_left: 3; oblique_mid: 4 | Vary projected occlusion and visible surfaces using fixed calibrated cameras; the camera does not move within a clip. |

[Per-factor frame counts](evidence/factor_coverage.json) retain the uneven durations and coverage. Manipulation clips contribute more frames than short occlusion clips; equal lighting coverage does not remove that weighting. These recipes test lighting robustness across the delivered contexts, without establishing unbiased results or improved tracking.

## Matched-state examples

Columns are **baseline → weak diffuse → side lighting**, with identical recorded frame indices and 30 fps timing. GIFs preview at 4 fps. Full RGB comparison videos preserve timing. Every physical parent has a linked image grid below; representative animations cover each delivered robot/object/condition stratum.

**omy_box_grasp_transport_00_compact_shelf_backdrop**

![Matched lighting](media/omy_box_grasp_transport_00_compact_shelf_backdrop.gif)

[Full comparison video](media/omy_box_grasp_transport_00_compact_shelf_backdrop.mp4) · [Matched-state grid](media/omy_box_grasp_transport_00_compact_shelf_backdrop.png)

**omy_box_partial_occlusion_00_compact_workbench**

![Matched lighting](media/omy_box_partial_occlusion_00_compact_workbench.gif)

[Full comparison video](media/omy_box_partial_occlusion_00_compact_workbench.mp4) · [Matched-state grid](media/omy_box_partial_occlusion_00_compact_workbench.png)

**omy_cylinder_release_retreat_00_wide_arc_shelf_backdrop**

![Matched lighting](media/omy_cylinder_release_retreat_00_wide_arc_shelf_backdrop.gif)

[Full comparison video](media/omy_cylinder_release_retreat_00_wide_arc_shelf_backdrop.mp4) · [Matched-state grid](media/omy_cylinder_release_retreat_00_wide_arc_shelf_backdrop.png)

**omy_cylinder_grasp_transport_00_pause_reverse_desk**

![Matched lighting](media/omy_cylinder_grasp_transport_00_pause_reverse_desk.gif)

[Full comparison video](media/omy_cylinder_grasp_transport_00_pause_reverse_desk.mp4) · [Matched-state grid](media/omy_cylinder_grasp_transport_00_pause_reverse_desk.png)

**omy_box_release_retreat_00_compact_desk**

![Matched lighting](media/omy_box_release_retreat_00_compact_desk.gif)

[Full comparison video](media/omy_box_release_retreat_00_compact_desk.mp4) · [Matched-state grid](media/omy_box_release_retreat_00_compact_desk.png)

**omy_cylinder_partial_occlusion_00_compact_workbench**

![Matched lighting](media/omy_cylinder_partial_occlusion_00_compact_workbench.gif)

[Full comparison video](media/omy_cylinder_partial_occlusion_00_compact_workbench.mp4) · [Matched-state grid](media/omy_cylinder_partial_occlusion_00_compact_workbench.png)

**franka_panda_box_grasp_transport_00_compact_desk**

![Matched lighting](media/franka_panda_box_grasp_transport_00_compact_desk.gif)

[Full comparison video](media/franka_panda_box_grasp_transport_00_compact_desk.mp4) · [Matched-state grid](media/franka_panda_box_grasp_transport_00_compact_desk.png)

**franka_panda_box_release_retreat_00_compact_desk_view_oblique_mid**

![Matched lighting](media/franka_panda_box_release_retreat_00_compact_desk_view_oblique_mid.gif)

[Full comparison video](media/franka_panda_box_release_retreat_00_compact_desk_view_oblique_mid.mp4) · [Matched-state grid](media/franka_panda_box_release_retreat_00_compact_desk_view_oblique_mid.png)

## All physical parents

| Parent | Frames per lighting condition | Matched-state grid |
| --- | ---: | --- |
| omy_box_grasp_transport_00_compact_shelf_backdrop | 663 | [Compare all three](media/omy_box_grasp_transport_00_compact_shelf_backdrop.png) |
| omy_box_partial_occlusion_00_compact_workbench | 240 | [Compare all three](media/omy_box_partial_occlusion_00_compact_workbench.png) |
| omy_cylinder_release_retreat_00_wide_arc_shelf_backdrop | 339 | [Compare all three](media/omy_cylinder_release_retreat_00_wide_arc_shelf_backdrop.png) |
| omy_cylinder_grasp_transport_00_pause_reverse_desk | 722 | [Compare all three](media/omy_cylinder_grasp_transport_00_pause_reverse_desk.png) |
| omy_box_partial_occlusion_00_pause_reverse_shelf_backdrop | 240 | [Compare all three](media/omy_box_partial_occlusion_00_pause_reverse_shelf_backdrop.png) |
| omy_box_partial_occlusion_00_wide_arc_desk | 240 | [Compare all three](media/omy_box_partial_occlusion_00_wide_arc_desk.png) |
| omy_box_grasp_transport_00_pause_reverse_desk | 736 | [Compare all three](media/omy_box_grasp_transport_00_pause_reverse_desk.png) |
| omy_box_grasp_transport_00_wide_arc_workbench | 738 | [Compare all three](media/omy_box_grasp_transport_00_wide_arc_workbench.png) |
| omy_box_release_retreat_00_compact_desk | 304 | [Compare all three](media/omy_box_release_retreat_00_compact_desk.png) |
| omy_box_release_retreat_00_pause_reverse_workbench | 318 | [Compare all three](media/omy_box_release_retreat_00_pause_reverse_workbench.png) |
| omy_box_release_retreat_00_wide_arc_shelf_backdrop | 334 | [Compare all three](media/omy_box_release_retreat_00_wide_arc_shelf_backdrop.png) |
| omy_cylinder_grasp_transport_00_compact_shelf_backdrop | 650 | [Compare all three](media/omy_cylinder_grasp_transport_00_compact_shelf_backdrop.png) |
| omy_cylinder_grasp_transport_00_wide_arc_workbench | 725 | [Compare all three](media/omy_cylinder_grasp_transport_00_wide_arc_workbench.png) |
| omy_cylinder_partial_occlusion_00_compact_workbench | 240 | [Compare all three](media/omy_cylinder_partial_occlusion_00_compact_workbench.png) |
| omy_cylinder_partial_occlusion_00_pause_reverse_shelf_backdrop | 240 | [Compare all three](media/omy_cylinder_partial_occlusion_00_pause_reverse_shelf_backdrop.png) |
| omy_cylinder_partial_occlusion_00_wide_arc_desk | 240 | [Compare all three](media/omy_cylinder_partial_occlusion_00_wide_arc_desk.png) |
| omy_cylinder_release_retreat_00_compact_desk | 304 | [Compare all three](media/omy_cylinder_release_retreat_00_compact_desk.png) |
| omy_cylinder_release_retreat_00_pause_reverse_workbench | 319 | [Compare all three](media/omy_cylinder_release_retreat_00_pause_reverse_workbench.png) |
| franka_panda_box_grasp_transport_00_compact_desk | 844 | [Compare all three](media/franka_panda_box_grasp_transport_00_compact_desk.png) |
| omy_box_grasp_transport_00_compact_workbench_view_oblique_right | 663 | [Compare all three](media/omy_box_grasp_transport_00_compact_workbench_view_oblique_right.png) |
| omy_box_grasp_transport_00_compact_workbench_view_overhead | 663 | [Compare all three](media/omy_box_grasp_transport_00_compact_workbench_view_overhead.png) |
| omy_box_partial_occlusion_00_compact_workbench_view_oblique_left | 240 | [Compare all three](media/omy_box_partial_occlusion_00_compact_workbench_view_oblique_left.png) |
| omy_box_partial_occlusion_00_compact_workbench_view_oblique_right | 240 | [Compare all three](media/omy_box_partial_occlusion_00_compact_workbench_view_oblique_right.png) |
| franka_panda_box_grasp_transport_00_compact_desk_view_oblique_right | 844 | [Compare all three](media/franka_panda_box_grasp_transport_00_compact_desk_view_oblique_right.png) |
| omy_box_release_retreat_00_compact_workbench_view_oblique_mid | 304 | [Compare all three](media/omy_box_release_retreat_00_compact_workbench_view_oblique_mid.png) |
| omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left | 240 | [Compare all three](media/omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left.png) |
| omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_right | 240 | [Compare all three](media/omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_right.png) |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | 725 | [Compare all three](media/omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead.png) |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right | 725 | [Compare all three](media/omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right.png) |
| omy_box_grasp_transport_00_pause_reverse_shelf_backdrop_view_oblique_right | 736 | [Compare all three](media/omy_box_grasp_transport_00_pause_reverse_shelf_backdrop_view_oblique_right.png) |
| omy_box_release_retreat_00_wide_arc_desk_view_oblique_mid | 334 | [Compare all three](media/omy_box_release_retreat_00_wide_arc_desk_view_oblique_mid.png) |
| omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid | 304 | [Compare all three](media/omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid.png) |
| omy_box_partial_occlusion_00_pause_reverse_shelf_backdrop_view_oblique_left | 240 | [Compare all three](media/omy_box_partial_occlusion_00_pause_reverse_shelf_backdrop_view_oblique_left.png) |
| franka_panda_box_release_retreat_00_compact_desk_view_oblique_mid | 495 | [Compare all three](media/franka_panda_box_release_retreat_00_compact_desk_view_oblique_mid.png) |

## Remaining scope limits

Completeness here means the declared three-light grid for the accepted physical collection. It does not qualify rejected physical trials, all planned motion/camera combinations, arbitrary robot arms, dynamic lighting, all object materials, or a held-out test set. Keep physical parents and conservative robot/object/motion families together when defining future splits. The previously rejected 31-second Franka wide-arc clip remains excluded; lighting does not repair its duration failure.

## Interrupted renderer attempts

[Recovery record](evidence/recovery_events.json) documents interrupted rendering attempts. Failed attempts and their logs remain in replay evidence. Resume verified the pinned implementation, parents and completed file seals; the affected variants were rendered again and passed the same qualification gates before entering this complete collection. Interrupted attempts do not add accepted samples or physical executions.

## Verification

The final software suite ran **206 tests: 198 passed and 8 USD-dependent tests skipped** in the CPU environment. All **54 simulator-environment generation tests passed**, including those USD cases. The focused lighting/release suite passed all **23 tests**. Relocation checks for OMY box, OMY cylinder and Franka box read portable samples with the original capture unavailable and outside/privileged reads blocked.

All **408 comparison-image panels** match their stated source PNG pixels exactly. All **8 comparison videos** decode at 30 fps with their parent frame count and duration, and all PNG/GIF media decode. [Software tests](evidence/software_tests_release.log) · [Simulator tests](evidence/isaac_tests.log) · [Focused tests](evidence/lighting_release_tests.log) · [Relocated readers](evidence/relocated_reader_checks.json) · [Media verification](evidence/media_verification.json).
