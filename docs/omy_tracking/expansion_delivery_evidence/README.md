# OMY expansion: 82 of 90 planned independent source sequences

Split counts {'validation': 16, 'train': 50, 'test': 16} (plan 54/18/18), three objects and five scenarios at 30 Hz.
Open slots (not generated to acceptance, listed in dataset_manifest.json open_slots): asymmetric_full_occlusion_00, asymmetric_full_occlusion_01, asymmetric_full_occlusion_02, asymmetric_full_occlusion_03, asymmetric_full_occlusion_04, asymmetric_full_occlusion_05, cylinder_full_occlusion_00, cylinder_grasp_transport_04.
Full-occlusion tiers: {'strict': 77, 'near_full_005': 5}; near_full_005 means the object is at most 5% visible
(amendment 2026-11-29); strict means zero visible pixels.
Use reader/read_omy_tracking_sample.py with the previous estimated object pose.
RGB-D, measured joints/base pose and calibration are model inputs. frames.jsonl,
validation/, object masks, event/force metadata and ground-truth link/object poses
are privileged supervision/evaluation data. Do not feed them into tracking.
Relative motion uses explicitly logged external PhysX forces, not physical slip.
The stationary full-occlusion condition is stratified by hidden duration.
Other scenarios report their actual measured visibility intervals; manipulation
may produce additional hidden intervals outside those controlled duration groups.
Camera is fixed within each sequence. See dataset_manifest.json for conventions.
asset_inventory.json preserves the inspected source URLs, versions, root-layer
hashes, and recorded asset terms; its early inspection fields are historical.
Per-sequence validation reports record the later physical and visual checks.
generation_plan.json preserves the assigned source IDs, seeds, and split plan.
Contact records aggregate physics events within each 30-Hz observation interval;
join their frame_id to privileged frames.jsonl for the interval-end timestamp.
Exact per-substep event timestamps and simulator link velocities were not recorded.
Measured joint velocities are included in robot_observations.jsonl. Task phases
are controller labels, not substitutes for measured contact or grasp success.
Original raw captures and rejected attempts remain outside this delivery.
Technical acceptance is not proof of tracking accuracy. Run the final delivery
checksum, media decode and reader-isolation audit before announcing completion.
