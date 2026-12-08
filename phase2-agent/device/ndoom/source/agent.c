// agent.c — Bucket 2.3: scripted (non-AI) placeholder policy.
// Later buckets replace agent_act() with neural-net inference.
#include "agent.h"

int agent_mode = 0;

// Doom runs 35 tics per second of game time.
#define SEC(x) ((int)((x) * 35))

// Looping script: forward 2 s, turn right 0.5 s, fire 0.5 s, use 0.2 s.
agent_action_t agent_act(int tic)
{
	const int t_fwd  = SEC(2.0);
	const int t_turn = SEC(0.5);
	const int t_fire = SEC(0.5);
	const int t_use  = SEC(0.2);
	const int period = t_fwd + t_turn + t_fire + t_use;

	int t = tic % period;
	if (t < t_fwd)                    return ACT_FORWARD;
	t -= t_fwd;
	if (t < t_turn)                   return ACT_TURN_R;
	t -= t_turn;
	if (t < t_fire)                   return ACT_FIRE;
	return ACT_USE;
}
