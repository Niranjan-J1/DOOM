// agent.c: Bucket 2.15 (D-028). The trained int8 policy plays (AI mode, Z key).
// Replaces the Bucket 2.3 scripted placeholder.
//
// Matches training (D-019) exactly:
//  - one decision per block of 4 tics; the action's buttons are held for the 4 tics
//  - observation = rolling stack of the last 4 64x40 frames, OLDEST FIRST
//  - at the start (agent_reset), the stack is filled with 4 copies of the first frame
// The network itself is agent_net.c (bit-exact with qnet.py, D-026).
#include <string.h>
#include "agent.h"
#include "agent_obs.h"
#include "agent_net.h"

int agent_mode = 0;

static const char *const action_names[10] = {
	"fwd", "fwd+left", "fwd+right", "left", "right",
	"back", "strafe_l", "strafe_r", "fire", "use",
};

static uint8_t stack[AGENT_NET_STACK][AGENT_NET_H_IN][AGENT_NET_W_IN];
static int stack_filled;
static int last_block = -1;
static int seq_at_reset;                 // agent_obs_seq when AI mode switched on
static agent_action_t held;              // buttons held until the next decision
static int last_action = -1;

void agent_reset(void)
{
	stack_filled = 0;
	last_block = -1;
	held = 0;
	last_action = -1;
	seq_at_reset = agent_obs_seq;
}

static void push_obs(void)
{
	int i;
	if (!stack_filled) {                 // first decision: 4 copies (like reset() in training)
		for (i = 0; i < AGENT_NET_STACK; i++)
			memcpy(stack[i], agent_obs, sizeof(stack[0]));
		stack_filled = 1;
		return;
	}
	memmove(stack[0], stack[1], sizeof(stack[0]) * (AGENT_NET_STACK - 1));   // drop oldest
	memcpy(stack[AGENT_NET_STACK - 1], agent_obs, sizeof(stack[0]));        // newest last
}

agent_action_t agent_act(int tic)
{
	if (agent_obs_seq == seq_at_reset)  // no frame grabbed since AI mode started yet
		return 0;
	if ((tic >> 2) != last_block) {      // new 4-tic block: decide (skip-proof, see 2.14)
		last_block = tic >> 2;
		push_obs();
		last_action = agent_net_act(&stack[0][0][0]);
		held = (agent_action_t)agent_net_buttons(last_action);
	}
	return held;
}

const char *agent_last_action_name(void)
{
	return last_action >= 0 ? action_names[last_action] : "-";
}
