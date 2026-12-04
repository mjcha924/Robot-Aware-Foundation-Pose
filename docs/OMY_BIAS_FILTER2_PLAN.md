# Stage 3d: bias filter with scaled bias propagation and mode freeze on hidden frames (plan, before any run)

## Why (from stage 3c, docs/OMY_BIAS_FILTER_RESULTS.md)

Two failure patterns were seen in the stage-3c validation16 logs (policy.jsonl: h, mu_held, bias).

1. **Stale bias after occlusion (relative_motion, partial occlusion).**
   - Example: registered geometry-none-s42 box_relative_motion_03. The bias grows to 5 mm while h is about 0.4. When the
     object becomes visible again (h = 0), the bias is still 0.8 mm, but s_b(h = 0) is 0.29 mm. With a = 0.99 the bias
     decays over about 100 frames, so the pose is offset by the stale bias after the occlusion.
   - The stage-3c propagation b_k = a b_{k-1} keeps the bias size when h changes.
   - TRAIN check (CPU, the same teacher-forced measurements used for fitting, geometry-none-s42, consecutive frames whose
     h bins differ by ≥ 2). Mean lag-1 product of errors (mm²):

     | transition | pairs | empirical | stage-3c model a s_b²(h_{k-1}) | scaled model a s_b(h_k) s_b(h_{k-1}) |
     |---|---:|---:|---:|---:|
     | toward visible | 1959 | 3.67 | 15.77 | 4.13 |
     | toward hidden | 1970 | 3.88 | 1.46 | 4.19 |

     The scaled model matches the TRAIN data; the stage-3c model does not.
2. **Wrong switch to HELD during full occlusion.**
   - Examples: registered geometry-frame-s43 and oracle geometry-M-s44, box_full_occlusion_03. The gripper is closed
     and moves in front of a static box. After h reaches 1.0, mu_held goes from 0.0 to 0.96 within about 40 frames, and
     the pose follows the gripper (error 96 mm).
   - Hidden measurements tend to follow the occluder, so their likelihood favours HELD. They carry no reliable
     evidence about the mode.

## Variants (both use the stage-3c parameter files unchanged; no refit)

- `imm-bias-s`, scaled propagation:
  - normalized bias u = b / s_b(h) is AR(1);
  - b_k = a(h_k) (s_b(h_k)/s_b(h_{k-1})) b_{k-1} + w, Var(w) = (1 - a²) s_b²(h_k);
  - the marginal bias variance is s_b²(h_k) at every frame.
- `imm-bias-sf`, imm-bias-s plus mode freeze:
  - when h > calibration hidden_threshold (0.85, the same TRAIN-calibrated flag as the hide rules), the mode
    probabilities are not updated from the measurement likelihood;
  - the Markov switching in predict() still applies;
  - pose and bias are still updated by the Kalman step.

Everything else is unchanged from stage 3c: Q, switching, s_v, the measurement model and the output.

## Evaluation

- validation16, both inits, same clips / checkpoints / initial poses / criteria as stages 2-3c.
- 2 variants x 2 inits x 16 models = 64 runs, outputs/omy_bias_filter_002.
- Adoption rule unchanged: c1 and c2 in both inits for geometry-none and FoundationPose, and the all-scenario mean not
  worse by > 0.5 mm than the current best (hide rules for geometry, imm-corr for FoundationPose).
- Reported regardless of outcome: rotation, failure clips (including crashes), and the stage-3c failure clips named above.
- Note: validation16 has now been used for several filter variants (stages 3, 3b, 3c, 3d). The two changes here come
  from looking at stage-3c validation logs; the first is backed by the TRAIN check above, the second is a design
  choice. Any adopted variant still needs a final test16 run (second use, labelled) that the user approves.

## Not done here

New parameters, a runaway guard, any learned network, test16.
