// agent_bench.c: Bucket 2.14 (D-027). Calculator-only timing of the int8 network.
//
// N key -> agent_net_bench(): whole network counted over 2 s, then layers 1..5
//          cumulatively over 1 s each; per-layer cost = differences. The RTC ticks
//          once per second, so we count calls in a window that starts on a tick edge.
// M key -> live mode: every 4 game tics, grab the observation, push it into a rolling
//          4-frame stack (oldest first, as in training) and run the network without
//          acting on it. The overlay reports FPS, game tics/s and the chosen action.
#include <os.h>
#include <string.h>
#include "agent_obs.h"
#include "agent_net.h"
#include "agent_bench.h"

extern char doomwad[64];

int agent_net_live = 0;                 // toggled by M (i_system.c)
int agent_net_last_action = -1;
int agent_net_decisions = 0;            // decisions run in live mode (for decisions/s)

static uint8_t stack[AGENT_NET_STACK][AGENT_NET_H_IN][AGENT_NET_W_IN];
static int stack_filled = 0;

static void push_obs(void)
{
	int i;
	if (!stack_filled) {                // first frame: fill all 4 slots (like reset())
		for (i = 0; i < AGENT_NET_STACK; i++)
			memcpy(stack[i], agent_obs, sizeof(stack[0]));
		stack_filled = 1;
		return;
	}
	memmove(stack[0], stack[1], sizeof(stack[0]) * (AGENT_NET_STACK - 1));
	memcpy(stack[AGENT_NET_STACK - 1], agent_obs, sizeof(stack[0]));
}

// Count how many forward passes of depth n fit in `secs` RTC seconds (synced to a tick).
static int count_calls(int n, int secs)
{
	unsigned t0, t1;
	int calls = 0;
	long spin = 0;
	t0 = agent_rtc_seconds();
	while ((t1 = agent_rtc_seconds()) == t0)
		if (++spin > 200000000L) return -1;        // RTC not ticking
	while (agent_rtc_seconds() - t1 < (unsigned)secs) {
		agent_net_forward_layers(&stack[0][0][0], n);
		if (++calls > 1000000) return -2;
	}
	return calls;
}

int agent_net_bench(const uint8_t *screen, char *msg, int msglen)
{
	static const char *const names[5] = {"conv0", "conv1", "conv2", "fc", "actor"};
	int full, cum[6], l;
	char path[96], *slash;
	FILE *f;

	agent_obs_grab(screen);
	stack_filled = 0;
	push_obs();

	full = count_calls(5, 2);
	cum[0] = 0;
	for (l = 1; l <= 5; l++)
		cum[l] = count_calls(l, 1);
	if (full <= 0) {
		snprintf(msg, msglen, "NET BENCH FAILED (%d)", full);
		return -1;
	}
	// ms per call = 1000 * seconds / calls; show one decimal using integer maths
	snprintf(msg, msglen, "NET %d.%dMS/DEC (%d IN 2S)",
	         2000 / full, (20000 / full) % 10, full);

	strncpy(path, doomwad, sizeof(path) - 32);
	path[sizeof(path) - 32] = 0;
	slash = strrchr(path, '/');
	strcpy(slash ? slash + 1 : path, "agentnet_bench.tns");
	f = fopen(path, "w");
	if (f) {
		fprintf(f, "%s\n", msg);
		fprintf(f, "whole net: %d calls in 2 s = %d us/decision\n", full, 2000000 / full);
		for (l = 1; l <= 5; l++) {
			int us_cum = cum[l] > 0 ? 1000000 / cum[l] : -1;
			int us_prev = (l > 1 && cum[l - 1] > 0) ? 1000000 / cum[l - 1] : 0;
			fprintf(f, "layers 1..%d: %d calls/s = %d us cumulative; %s alone ~%d us\n",
			        l, cum[l], us_cum, names[l - 1], us_cum - us_prev);
		}
		fprintf(f, "decision interval (4 tics at 35 Hz) = 114286 us\n");
		fclose(f);
	}
	return full;
}

// Live mode: call once per drawn frame, after agent_obs_grab(). Runs the network
// every 4 game tics (the D-019 frame skip).
void agent_net_live_tick(int tic)
{
	static int last_block = -1;
	// Decide once per block of 4 tics. (tic & 3) == 0 could be skipped when the game
	// runs two tics in one frame; tic >> 2 changing can't be.
	if ((tic >> 2) == last_block)
		return;
	last_block = tic >> 2;
	push_obs();
	agent_net_last_action = agent_net_act(&stack[0][0][0]);
	agent_net_decisions++;
}

void agent_net_live_reset(void)
{
	stack_filled = 0;
	agent_net_last_action = -1;
	agent_net_decisions = 0;
}
