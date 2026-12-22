# RL notes: concepts as they show up in this project

Short notes, one section per bucket, tied to our own code.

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
