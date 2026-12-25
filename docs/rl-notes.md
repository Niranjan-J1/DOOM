# RL notes: concepts as they show up in this project

Short notes tied to our own code. The **concept map** below is the big picture
(simple + math + why); the per-bucket sections after it add detail as we build.

**Goal (D-008):** a tiny net on the calculator, seeing only 64×40 grayscale pixels,
reaches E1M1's exit in at least 1 of 5 runs within 5 minutes, no PC connected.

## Concept map

| # | Concept | Simple | Math | In our code | Why it serves the goal |
|---|---|---|---|---|---|
| 1 | MDP / agent–env loop | See screen, press buttons, get scored, repeat | (S, A, P, R, γ); sₜ → aₜ → rₜ, sₜ₊₁ | `env.py` reset/step | RL needs an environment to learn in |
| 2 | POMDP (partial observability) | Agent only sees a blurry picture | oₜ = O(sₜ); memory via frame stack | `obs.py` 64×40 (D-012) | Pixels-only rule; model must cope |
| 3 | Policy | The brain: picture → buttons | π_θ(a∣o) | tiny CNN (later) | This is what runs on the calculator |
| 4 | Return & discount | Total future reward, far counts less | Gₜ = Σ γᵏ rₜ₊ₖ; maximise J = E[G₀] | `smoke_env.py` prints returns | "Max return" must equal "exit fast" |
| 5 | Terminated vs truncated | Real end vs clock ran out | after truncation bootstrap rₜ + γV(sₜ₊₁) | `env.py` flags | Honest learning with a 5-min cap |
| 6 | Baseline | What does random get? | E[G] under π = uniform | random agent = 0 | Floor for every training curve |
| 7 | Sparse reward, exploration, credit assignment | Exit-only reward is never found | p(exit) ≈ 0 ⇒ no gradient; credit ∝ γ^(T−t) | placeholder reward (2.5) | The main obstacle 2.7–2.8 remove |
| 8 | Value function & Bellman eq. | "How good is it here?" = walk distance | V*(s) = maxₐ E[r + γV*(s′)]; dist = minₙ[c + dist(n)] | `mapgrid.py` (D-016) | A perfect "how close?" measure |
| 9 | Potential-based shaping | Reward getting closer, charge for getting farther; loops pay 0 | F = Φ(s′) − Φ(s); Σ telescopes to Φ(s_T) − Φ(s₀) | `reward.py` (D-017) | Dense signal without changing "winning" |
| 10 | Privileged info in reward | Scorekeeper sees the map; player doesn't | r = R(s,…), a ~ π(·∣o) | position only in reward | Strong signal, pixels-only kept |
| 11 | Sim-to-real gap | Train world must look like real world | p_sim(o) vs p_real(o); domain randomization | frame dumps, D-015 | Pass test runs on the calculator |
| 12 | Sample efficiency | RL needs many tries; speed matters | 10⁶–10⁸ steps; frame skip k, N parallel envs | 904 tics/s | Hours vs weeks of training |
| 13 | PPO (next) | Make better-than-expected actions likelier, a little at a time | ∇J = E[∇log π · Â]; clip(ρ, 1±ε) | (later) | The learning algorithm |
| 14 | Curiosity (experiment) | Reward surprise instead of a map | r_int = ‖f̂(o,a) − φ(o′)‖² | (backlog) | Compare: what does shaping buy? |
| 15 | Deployment | Net must survive int8 + time budget | quantisation, distillation | (later) | Last step to the pass test |
| 16 | Generalisation gap | Doing well in training ≠ doing well in new situations | perf(train) − perf(held-out) | `eval.py` (D-021) | The calculator is a new situation |
| 17 | Domain randomization + sticky actions | Train on many variations so the real one is "just another" | sample env params per episode; repeat aₜ₋₁ w.p. p | `full1-dr` (D-022) | Fixed the timing fragility: 120/120 |
| 18 | Entropy collapse / memorisation | Policy becomes one fixed button sequence | H(π) → 0, identical trajectories | full1 (ent 0.03) | Signals "test robustness before trusting" |
| 19 | Open- vs closed-loop eval | Same answer on fixed frames ≠ same game when your actions change what you see | agreement % vs exit rate; covariate shift | `quantize.py`, `eval.py --int8` | int8 must play, not just agree |
| 20 | Quantisation | Integers × scales instead of floats | x ≈ s·x_q; acc→(acc·m+2²³)>>24 | `qnet.py` (D-023) | No FPU on the calculator |

## Bucket 2.5: the environment

**The loop.** RL is an *agent* interacting with an *environment*, one step at a time:

```
obs = env.reset()                    # start an episode, see the first frame
while not done:
    action = policy(obs)             # agent picks an action from what it sees
    obs, reward, terminated, truncated, info = env.step(action)
```
That's `phase2-agent/train/env.py`. Its `step()` returns the same 5-tuple as
Gymnasium, the standard Python API for RL environments.

**Pieces, in our terms**
- *Observation*: the 64×40 grayscale frame (`obs.py`, D-012). The agent sees only this.
- *Action*: a 9-bit button mask, one per tic (D-011). 2⁹ = 512 possible combinations;
  a later bucket will likely shrink this to a handful of useful ones, since fewer
  choices make learning faster.
- *Reward*: a number after each step saying how good it was. We design it.
- *Episode*: one attempt at E1M1, from spawn until exit, death or 5-minute timeout.
- *Return*: the total reward over an episode. RL's goal is to **maximise expected return**.
- *Policy*: the function from observation to action. Eventually the tiny CNN on the calculator.

**terminated vs truncated.** `terminated` means the episode truly ended (exit or
death): there is no future reward to expect. `truncated` means we cut it off at
the time limit, though the game could have continued. The difference matters when
training estimates "how much reward is still to come": after termination it's 0,
after truncation it isn't.

**Why the placeholder reward is hard to learn from.** Right now the reward is
+1 for reaching the exit, 0 otherwise: a *sparse* reward. A random agent almost
never reaches the exit, so every episode returns 0 and there is nothing to learn
from: no signal saying which actions were better. The fix is *reward shaping*:
small rewards for progress (e.g. moving closer to the exit). Shaping has a catch:
the agent maximises exactly what you reward, so a bad shaping term gets exploited
(e.g. rewarding movement → the agent runs in circles). That's the reward-design bucket.

**The reward can see more than the agent.** The agent only gets pixels (D-008), but
the reward function runs on the PC during training and can read game variables like
position. This is fine and common: the reward is only needed during training, and
the calculator never computes it.

**Random baseline.** `smoke_env.py` plays random buttons. Its return (expected 0) is
the baseline that any trained agent has to beat.

**One action per tic (for now).** ViZDoom can repeat an action for several tics
(*frame skip*). Agents often learn faster with skip 4 because each decision matters
more and episodes have fewer steps. We use 1 for now to match D-011; frame skip is a
training-bucket decision.

## Bucket 2.6: the sim-to-real gap

We train in one world (ViZDoom on the cluster) and deploy in another (nDoom on the
calculator). A policy only learns the images it was shown, so if the training world
looks different from the real one, a policy that works in training can fail on the
device. This is the **sim-to-real gap**, a classic RL deployment problem (robots
trained in simulators hit it all the time).

What we did: captured ground-truth frames on the device, reproduced the exact same
moment in ViZDoom, and measured the difference at the resolution the agent sees.
It found a real bug (ViZDoom used a wider field of view) that would have silently
hurt the deployed agent. After the fix the gap is ~4 gray levels out of 255.

Tools for a gap you can't remove:
- **Domain randomization**: vary brightness/contrast/noise during training so the
  policy can't depend on exact pixel values. The real world becomes "just another
  variation".
- **Measure on device**: the final test (D-008) runs on the calculator, not in sim,
  for exactly this reason.

## Bucket 2.7: reward shaping and value functions

**Sparse vs dense.** "+1 at the exit" is *sparse*: almost every episode returns 0, so
there's nothing to learn from. A *dense* reward gives feedback every step.

**Shaping done safely.** Pick a *potential* Phi(s) that says how good a state looks,
and add `Phi(s') - Phi(s)` to each step's reward. We use Phi = -(walking distance to
the exit). Stepping closer earns a little, stepping away costs the same amount.
Theorem (Ng, Harada & Russell 1999): this kind of shaping never changes which policy
is optimal, because over any path the shaping terms telescope to
`Phi(end) - Phi(start)`. Consequence: loops are worthless. Walk away and come back
and you net exactly 0. Contrast a naive "+0.01 per step moved" reward, which an agent
would farm by running in circles forever.

**Why walking distance, not straight-line.** E1M1 winds. Straight-line distance says
the wall nearest the exit is "close", so a shaped agent would get stuck pressed
against it: a *local optimum* the reward created.

**Shortest paths = value functions.** The distance map satisfies a Bellman equation:
`dist(cell) = min over neighbours [ step_cost + dist(neighbour) ]`. That's exactly the
optimal value function for a "know the map, reach the exit" problem. RL's value
iteration applies that update until nothing changes (Bellman-Ford style); Dijkstra
gets the same answer faster because costs are never negative. Later, PPO will learn
its *own* value estimate from pixels; this map is only used to compute rewards.

**Directed graph.** You can drop off a ledge but only step up 24 units, so some moves
are one-way. Dijkstra runs from the exit over *reversed* edges to get
"distance from every cell to the exit" in one pass.

**A bug worth remembering.** The first version leaked through walls: grid points sat
exactly on wall lines (Doom walls lie on multiples of 8/16), and "touching" didn't
count as "crossing". The picture caught it instantly. Visualize every reward signal
before training on it.

## Bucket 2.8: the reward in code, and trying to cheat it

**Reward decomposition.** Each tic's reward is a sum of named parts:
`progress` (shaping), `exit` (+50), `death` (−10), `time` (−0.0005). `env.step()`
returns the parts in `info["parts"]`, so training logs show *why* the agent scores.
When an agent does something weird, the parts usually reveal the reason.

**The γ trap in potential-based shaping.** The theorem uses F = γΦ(s′) − Φ(s). With
Φ = −dist/100 (negative) and γ = 0.99, standing still pays (γ−1)Φ ≈ +0.48 per tic at
the spawn, and if Φ(terminal) = 0 then dying at the spawn pays ≈ +47.7. In theory
these cancel (every policy gets the same constant added), so the optimal policy is
unchanged; in practice they're huge noisy signals that slow learning and look like
bugs. We use F = Φ(s′) − Φ(s) and skip shaping on the final tic: loops still net
exactly 0, death has no bonus. Trade-off: strict policy invariance only holds for
γ = 1, but with γ close to 1 the bias is tiny.

**Smoothness matters.** Snapping to the nearest grid point made the reward jump by
~30 units next to walls: a jittery signal the agent might learn to exploit by
wiggling. Bilinear blending of the reachable corners keeps every realistic step's
change ≤ ~8 units for a ≤ 5.7-unit move.

**Adversarial testing of a reward.** Before training, try the cheap cheats yourself
(`test_reward.py`): spin in place, walk back and forth, act randomly, kill yourself.
If any of them scores well, RL *will* find it. This is the reward-hacking problem.

**Greedy on V\* is a policy.** The "oracle" test agent just walks downhill on the
distance map. That's acting greedily with respect to the optimal value function:
π(s) = argmaxₐ [r + V*(s′)]. It shows the map leads to the exit, and it's the
behaviour we hope PPO discovers from pixels alone.

**The map must match the body.** The first distance map treated the player as a point.
Doom's player is a 16-unit-radius circle, so gaps under 32 units and wall-hugging
spots were "walkable" on the map but not in the game. The shaped reward then pointed
"downhill" into places the player can't reach: a reward-created dead end (a local
optimum). Lesson: a shaping potential must respect the agent's real dynamics, or
it actively misleads. We found it by running a scripted agent through the real game,
not by staring at the map.

**...and the objects in it.** Next the oracle stalled against an exploding barrel
standing in a narrow walkway: walls aren't the only obstacles. Solid decorations
now count too. (The barrel can also be shot, and a clever agent might learn that,
but the potential shouldn't *require* it.)

**Holding vs tapping a button.** The oracle held USE on every tic and stalled at the
first door. Doom only acts on USE when the button goes from *up to down* (a "press");
holding it does nothing more. The oracle's one press happened at the spawn, with
nothing in reach, so it never pressed again at the door. Tapping (press, release,
press) fixed it. The PPO agent faces the same mechanic: opening a door needs a USE
press *while facing the door*, which shapes the action set and frame skip (Bucket 2.9).
(An earlier version of this note blamed a door-closing toggle; that was wrong.)

**Validated end to end.** With taps, the oracle walked spawn → 187 units from the exit
in 55 s (+46.3 of ~48 possible progress), then died to monsters it never shot at.
Navigation alone isn't enough: the agent must also deal with enemies.

## Bucket 2.9: PPO, line by line (`ppo.py`)

**Actor-critic.** One network, two heads: the *actor* gives π(a|o), probabilities over
our 10 actions; the *critic* gives V(o), predicted future reward. Only the actor goes
on the calculator; the critic exists to make training stable.

**1. Rollout.** 8 games × 128 decisions with the current policy. Actions are *sampled*
from π, not argmaxed: sampling is the exploration, and it fades on its own as the
probabilities sharpen. (Frame skip 4 → each decision is held for 4 tics.)

**2. Truncation bootstrap.** If the clock cut an episode off, add γ·V(final obs) to the
last reward: the future wasn't worth 0, we just stopped watching.

**3. Advantage, with GAE.** δₜ = rₜ + γV(oₜ₊₁) − V(oₜ): "was this step better than the
critic expected?" GAE: Âₜ = Σₖ (γλ)ᵏ δₜ₊ₖ. λ = 0 trusts the critic fully (low variance,
biased while the critic is bad); λ = 1 uses real returns (unbiased, noisy). λ = 0.95.
Advantages are normalised per minibatch (mean 0, std 1) so the step size doesn't
depend on the reward's scale.

**4. The clipped objective.** Policy gradient says: raise log π(a|o) in proportion to
Â. PPO limits how far one batch can push: ratio ρ = π_new(a|o)/π_old(a|o),
L = −E[min(ρÂ, clip(ρ, 0.9, 1.1)Â)]. Once an action's probability has moved ~10%,
the gradient for it stops. Why: a single bad giant step can destroy a good policy,
and on-policy data can't be reused once the policy has drifted far from it.

**5. The rest of the loss.** + 0.5·(V − return)² trains the critic. − 0.01·entropy
pays the policy for staying a little random (entropy of 10 uniform actions = ln 10 ≈ 2.3).

**Health signals to watch.** *Entropy* should fall slowly (crashing early = stopped
exploring). *Approx KL* per update should stay small (≲ 0.02; big = steps too large).
*Clip fraction* = share of samples hitting the clip. *Return/progress* vs the random
baseline is the real test.

**Why the reward is divided by 10 in training.** Returns go up to ~+100; the critic
would chase huge targets and its loss would swamp the shared layers. Scaling
doesn't change which policy is best; it only changes the numbers the critic fits.

**Why frame skip + frame stack.** Skip: 4× fewer decisions, so credit assignment spans
fewer steps (γ = 0.99 per decision now looks ~100 decisions ≈ 11 s ahead). Stack: 4
frames let a feed-forward CNN see motion, a cheap answer to partial observability
that doesn't need recurrent state on the calculator.

## Side note: DQN vs PPO (from reading Dhoot, Khan & Konyi, "Playing DOOM using Deep RL", CS229)

**DQN family (what that report used).** Learn Q(s, a) = expected return of taking a
in s, act by argmax_a Q. Trained on the TD target y = r + γ·max_a′ Q_target(s′, a′),
with an *experience replay* pool (reuse old transitions, decorrelate batches) and a
*target network* copied every N steps (stable targets). ε-greedy exploration: random
action with probability ε, decayed 1.0 → 0.1.
- *Double DQN*: pick a′ with the online net, evaluate it with the target net,
  y = r + γ·Q_target(s′, argmax_a′ Q_online(s′, a′)). Fixes Q overestimation.
- *Dueling DQN*: Q(s, a) = V(s) + A(s, a) − mean_a′ A(s, a′). Learns "how good is
  this state" separately from "how much better is this action".

**PPO (what we use).** Learns the policy π(a|o) directly plus a value V(o) to compute
advantages; on-policy (each batch used for a few epochs, then thrown away).

**Trade-off.** DQN is more sample-efficient (replay reuses data); PPO is simpler and
steadier, and pairs naturally with many parallel environments. Our simulator gives
~1,400 tics/s per core, so data is cheap and PPO's simplicity wins. Both end up as a
small CNN mapping pixels → one action, so the calculator side is identical.

**What that report confirms for us.** Grayscale was as good as RGB; frame skip 4;
~40×30 inputs; reward shaping speeds convergence. **Contrast:** their shaping rewarded
*distance moved*, which is not potential-based, so a policy could farm it by running
in circles (fine for their "keep moving" scenario, wrong for ours). Their scenarios
are single small rooms; full-level navigation like E1M1 is much harder.

**Idea to keep (2.10 candidate): auxiliary tasks.** Lample & Chaplot (2017) improved
Doom agents by also training the network to *predict* game facts (e.g. "is an enemy
visible?") from engine labels. Labels are used only as an extra training loss; at
play time the net still sees only pixels, so D-008 holds. A cheap way to make the
tiny CNN learn to notice monsters.

## Bucket 2.9: reading the first learning curve (smoke1, 3M tics, 13 min)

- **Plateau, then breakout.** Return sat at ~5 from 0.3M to 1.5M tics, then climbed
  to ~20. Long flat stretches followed by a jump are normal in RL: the agent is
  slowly discovering something (a route through a room) before it pays off.
- **Progress 15 → 31 of ~48.** It walks two-thirds of the route.
- **Deaths 0.65 → 0.92, timeouts 0.38 → 0.08.** It stopped wandering until the clock
  ran out and instead pushes deep and dies. That is *rational under our reward*:
  +31 progress − 10 death beats surviving near the start. The −10 only starts to
  "bite" once surviving is the only way to get more progress (or the +50 exit).
  Reward design always encodes trade-offs like this; watch which one the agent picks.
- **The flattening at the end is the learning rate, not convergence:** lr decays
  linearly to 0 by the last update, so learning stops by design.
- **KL ≈ 0.0005-0.001 is very small** (PPO typically runs 0.005-0.02): each update
  barely moves the policy, so a higher learning rate should learn faster. Entropy
  2.30 → ~1.7: becoming more decisive without collapsing.
- **One run is one sample.** RL results vary a lot between seeds; conclusions firm
  up only when they repeat.

**Engineering note: `if __name__ == "__main__":`.** Our parallel games use the
"spawn" start method (each game gets a fresh Python). Spawned children re-import
the main script, so any script that starts games must keep that code under the
`__main__` guard, or every child tries to start games too and Python aborts.

## Bucket 2.9 result: full1 beats E1M1 in simulation (and what that does and doesn't mean)

**Result.** 50M tics (~2.1 h over two chained jobs, resumed from a checkpoint at
45.3M). Last 1,000 episodes: 1,000 exits, 0 deaths, 0 timeouts. Return 97.65 =
progress 47.9 + exit 50 − time 0.23. Every episode is exactly 112 decisions
(448 tics ≈ 12.8 s; E1M1 par is 30 s) and ends within ~10 units of the same spot.

**Entropy collapse = a deterministic policy.** Entropy fell 2.30 → ~0.03, so the
policy puts nearly all probability on one action in every situation. PPO's entropy
bonus (0.01) slows this but doesn't prevent it once one behaviour clearly wins.

**Memorisation vs generalisation.** Identical 112-step runs across 8 differently
seeded games means the agent has likely learned *a route* (an open-loop button
sequence that happens to work) rather than *a skill* (react to what it sees). On
the calculator, monster RNG and timing differ, so a memorised sequence may break
as soon as something deviates. The honest test is evaluation on situations the
agent never trained on: new seeds, small start offsets, brightness jitter. That's
the next bucket. Classic RL lesson: **training return measures how well the agent
exploits the training distribution, not how robust it is.**

**Why it might still be fine.** Memorisation is only a problem if the world
deviates. Skill 1 has few monsters and the run is only 13 s, so maybe little
varies. We measure instead of guessing.

## Bucket 2.10: generalisation, greedy play, domain randomization

**Held-out evaluation.** Training return shows how well the agent exploits the
situations it trained on. To know whether it *generalises*, test on situations it
never saw: new seeds, shifted timing, a slightly different start, altered pixels.
Same idea as a test set in supervised learning, but in RL the "test set" is a set of
environment variations.

**Greedy vs sampled.** Training samples a ~ π(a|o) (that's the exploration). The
calculator will take argmax π(a|o). With entropy ~0.03 they're nearly the same;
with high entropy a greedy policy can behave quite differently from the one whose
returns we logged.

**Perturbations as probes.** A random 0–35 tic wait and a ±10° start knock a
memorised button sequence out of step with the world; brightness/contrast jitter
tests whether it relies on exact pixel values; new seeds change monster behaviour.

**Domain randomization (if needed).** Train on a different variation every episode,
so the policy can't rely on any one of them; the real device becomes "just another
variation". *Sticky actions* (repeat the previous action with probability p) are the
standard trick against open-loop memorisation (Machado et al., 2018, for Atari).
**Fine-tuning** from the trained weights keeps what it knows (the route) and only
adds robustness, much cheaper than training from scratch.

**Pre-registering the pass bar.** D-021 fixes the conditions and thresholds before
any result is seen, so we can't quietly lower the bar after looking.

**Result for full1 (greedy, 20 episodes each).** Training 20/20, new seeds 20/20,
random wait 17/20, ±10° start 20/20, brightness jitter 20/20 (but slower), all
combined 14/20. So it's *mostly* a real policy, not pure memorisation: it recovers
from a different start angle and ignores monster randomness, but timing shifts and
combined changes sometimes leave it stuck (timeouts, not deaths). Failures that end
in timeouts mean "lost", which points at navigation, not combat.

## Bucket 2.11: int8 quantisation (not RL, but it decides whether the agent survives deployment)

**Why.** The calculator has no FPU, so floats would be emulated in software. Integers
are fast. Quantisation stores each real number as scale × small integer.

**Per-channel weight scales.** s_w[c] = max|w[c]|/127 per output filter; one shared
scale would round the small-weight filters to ~0.

**Calibrated activation scales.** Run the float net on real frames, take the 99.99th
percentile of each layer's outputs as "255". The max would let one rare spike waste
precision for everything else; too low a percentile clips real signal. That's the
range-vs-precision trade-off.

**Integer-only layer.** acc = Σ x·w + b (int32) → y = clamp((acc·m + 2²³) >> 24, 0, 255).
The fixed-point multiplier m replaces the float rescale; clamping at 0 is the ReLU.
The actor layer shares one scale, so the action is just argmax of the accumulators.

**Why agreement isn't enough: compounding errors.** In supervised learning, 98%
accuracy means 2% wrong predictions. In RL, one wrong action can move the agent into
states it never visited in training, where it makes more mistakes: errors compound
along the trajectory. So the real test is *playing* the int8 policy (eval.py --int8),
not just counting matching actions.

**Result (full1 → int8).** 44.0 KB, 98.9% of held-out decisions identical to the float
net, and in play: int8 vs float exits per 20 = a 20/20, b 20/20, c 17/17, d 20/20,
e 18/20 (float 20), f 15/14. Equivalent within the noise of 20 episodes (18 vs 20
isn't a significant difference). The ~1% of differing decisions mostly don't
compound into failures, likely because they're near-ties between two similar
actions (e.g. "fwd" vs "fwd+left") where either works.

**Domain randomization worked (full1-dr).** After a 15M-tic fine-tune with random
waits, start angles, brightness and 25% sticky actions: 120/120 exits in int8 across
all conditions (full1: c 17/20, f 15/20). It now reacts instead of replaying a
sequence. Side effects: entropy stayed higher during the fine-tune (0.03 → ~0.3),
runs got ~0.7 s slower (more careful), activation ranges shrank and int8 agreement
rose to 99.5%: a policy with fewer knife-edge decisions also quantises better.


## Methods: how we tested and analysed 2.9–2.11 (for learning)

**The question chain.** Each experiment answered one question and decided the next:
can it learn at all (smoke1) → the whole task (full1) → a skill or a memorised run
(eval) → can we fix fragility (full1-dr) → does it survive integers (int8 eval).
General shape: hypothesis → experiment → measure → diagnose → intervene → re-measure.

**Outcome categories.** Every episode ends as exactly one of *exit* (success),
*death* (combat problem) or *timeout* (navigation problem: lost or stuck). Different
failures have different fixes: full1's perturbed failures were mostly timeouts, which
pointed at timing robustness, not shooting. Also recorded per episode: progress
(how far, even when failing), time to exit (hesitation), reward parts (why it
scored), end position (where it failed).

**Analysis methods used.**
- *Baseline:* random agent ≈ 0, the floor every number is compared to.
- *Learning-curve diagnosis:* plateau→breakout, deaths↑/timeouts↓ trade-off, flattening
  caused by lr decay, KL far below normal → doubled lr (D-020). Diagnostics choose
  interventions instead of guessing.
- *Training vs generalisation:* 1000/1000 training exits plus identical 112-step runs
  and entropy 0.03 = likely memorisation, so the training number wasn't trusted.
- *Perturbation probes (one factor at a time, like an ablation on the environment):*
  seeds (monster RNG), random wait (timing), start angle (recovery), brightness
  (pixel reliance), combined (compounding).
- *Pre-registration:* D-021 fixed conditions and pass bar before any result.
- *Controlled comparison:* every model evaluated on the same seeds and conditions.
- *Statistical caution:* with n = 20, Wilson 95% intervals are wide:
  20/20 → 84–100%, 17/20 → 64–95%, 14/20 → 48–85%; 120/120 → ≥ 97%. So 18 vs 20 is
  noise; 14 vs 20 (full1 vs full1-dr on f) is a real difference.
- *Spatial failure analysis:* end positions on the distance map (`plot_deaths.py`,
  `fail_*.png`), the same tool that found the barrel and door problems in 2.8.
- *Diagnose → intervene → re-measure:* fragile to timing → domain randomization +
  sticky actions → same eval → 20/20 everywhere.
- *Two-level quantisation check:* open-loop agreement (98.9% / 99.5%) and closed-loop
  play (exit rates), because in RL errors compound (covariate shift).

**Findings.** (1) PPO + potential-based shaping learns E1M1 from pixels (12.8 s vs
30 s par). (2) Perfect training scores can hide fragility (full1: 70% combined).
(3) The fragility was timing/navigation, not combat or vision. (4) Domain
randomization fixed it at ~0.7 s per run. (5) int8 costs nothing measurable, and the
robust model quantises better (99.5%, smaller activation ranges). (6) Not yet shown:
the real calculator, which differs in RNG, timing and rendering all at once
(2.13–2.16 measure it).

**Glossary.** Generalisation gap · distribution/covariate shift · robustness probes ·
domain randomization · sticky actions · entropy collapse · open- vs closed-loop
evaluation · calibration (quantisation) · pre-registration · confidence interval.

## Bucket 2.12: deployment artifacts and golden-reference testing

**The model becomes a file the calculator build includes.** `tools/export_c.py`
writes the int8 network as plain C arrays. The calculator never sees PyTorch or numpy
formats, just numbers in a header.

**Verify the artifact, not only the code.** The exporter re-reads the header text it
just wrote and runs the integer network from it: identical actions on all held-out
frames prove nothing was reordered, truncated or mistyped. A checksum printed by both
Python and C closes the loop across languages.

**Golden vectors.** Known inputs with known outputs at *every layer* (activation sums
per layer, the 10 final accumulators, the chosen action). On the calculator there's
no debugger; if the C engine disagrees, the first layer whose sum differs is where
the bug is. This is how DSP and hardware designs are verified against a reference model.

## Bucket 2.13: running the policy on the device (deployment engineering)

**Bit-exact or bust.** The C engine must produce *exactly* the integer network we
evaluated in simulation, not approximately. Because everything is integer, that's
achievable: integer addition is associative, so loop order can't change a sum (unlike
floats, where summation order changes rounding).

**Shrink the feedback loop.** The same agent_net.c is first compiled for the laptop
and checked against the golden vectors in one second; only code that already passes
goes to the calculator, where a build→copy→launch cycle takes minutes.

**Then prove it on the target anyway.** Different compiler (nspire-gcc), CPU (ARM926),
C library and optimisation (-Os) can expose bugs the host hides: char signedness,
64-bit multiply helpers, undefined behaviour. The on-device golden test (T key) is
the only proof. Same principle as sim-to-real: measure on the real thing.

## Bucket 2.14: measuring the real cost on the calculator

**Measure, don't guess.** D-019 estimated 10–15 ms per decision; the laptop timing hinted
20–40 ms. Only the device can say. The budget is 114 ms per decision (4 tics at 35 Hz).

**Timing with a 1-second clock.** The calculator's RTC ticks once per second, so one
20 ms call can't be timed directly. Instead: wait for a tick edge (removes up to 1 s
of start error), then count how many calls finish in the next 2 s;
ms per call = 2000 / count. ~90 calls → about ±1% resolution.

**Per-layer cost by differencing.** Time "layers 1..n" for n = 1..5; each layer's cost
is the difference between consecutive totals. A poor man's profiler that shows where
to optimise (and stops us optimising the wrong layer).

**FPS vs tics per second.** Doom runs game logic at a fixed 35 tics/s and draws frames
whenever it has time. Extra CPU work first lowers FPS (smoothness), which is fine;
only an overloaded CPU lowers tics/s, and then the game itself slows down, which
would change what the agent experiences compared with training.

**First measurement: 60.6 ms/decision** (33 in 2 s): fits the 114 ms window but fails
the ≤ 40 ms bar, and is ~35 CPU cycles per multiply-add, so mostly loop overhead.
**Optimisation 1:** compile only agent_net.c with -O3 -funroll-loops (nDoom stays -Os)
and force-inline the layer functions so kernel size/stride are compile-time constants
(full unrolling, no index multiplies). Arithmetic untouched → still bit-exact
(host PASS 4/4); laptop 502 → 320 us. Rule: change one thing, re-run the self-test,
re-measure.

**Result: 15.6 ms/decision on the calculator** (was 60.6), 14% of the decision window;
game still at full speed (37 tics/s), 9 decisions/s. The same change gave 3.9x on the
ARM926 but only 1.6x on the laptop: compiler optimisation level matters far more on a
small in-order CPU without branch prediction tricks or big caches. Performance, like
behaviour, doesn't transfer between machines; measure on the target.

## Bucket 2.15: closing the loop on the device

**The policy must see the world the way it was trained.** Same decision rate (every
4 tics), same frame spacing in the stack (4 tics apart), same order (oldest first),
same start (4 copies of the first frame), same action held in between. Any mismatch
is a self-inflicted sim-to-real gap; a swapped frame order, for instance, would show
the network motion running backwards. A host test with a stub network checks exactly
these properties before the calculator ever runs it.

**Closed loop for real.** From here the agent's own actions decide what it sees next
on the calculator: the ultimate closed-loop test of everything since Bucket 2.5.
