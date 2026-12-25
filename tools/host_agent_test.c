/* Bucket 2.15: host test of agent.c's timing + frame-stack logic, with a stub network
 * that records what it was given. Build (WSL), from the repo root:
 *   S=phase2-agent/device/ndoom/source
 *   gcc -Wall -Wextra -I$S -Itools/stub tools/host_agent_test.c $S/agent.c -o /tmp/hat && /tmp/hat
 */
#include <stdio.h>
#include <string.h>
#include "agent.h"
#include "agent_obs.h"
#include "agent_net.h"

uint8_t agent_obs[OBS_H][OBS_W];
int agent_obs_seq = 0;
static int calls = 0, seen[4];

int agent_net_act(const uint8_t *frames)          /* stub: record frame ids (pixel 0) */
{
	for (int i = 0; i < 4; i++) seen[i] = frames[i * OBS_H * OBS_W];
	calls++;
	return calls % 10;
}
unsigned agent_net_buttons(int a) { return 100 + a; }

static void grab(int id) { memset(agent_obs, id, sizeof(agent_obs)); agent_obs_seq++; }

int main(void)
{
	int fails = 0, prev = -1;
	grab(99);                         /* stale frame from before AI mode */
	agent_reset();
	if (agent_act(0) != 0) { printf("FAIL: acted before a fresh frame\n"); fails++; }
	for (int tic = 1; tic <= 16; tic++) {
		grab(tic);                    /* frame drawn before this tic */
		int c0 = calls;
		unsigned b = agent_act(tic);
		int decided = calls != c0;
		if (decided != ((tic >> 2) != ((tic - 1) >> 2) || tic == 1)) {
			printf("FAIL: tic %d decided=%d\n", tic, decided); fails++;
		}
		if (!decided && (int)b != prev) { printf("FAIL: tic %d buttons not held\n", tic); fails++; }
		if (decided)
			printf("tic %2d: decision %d, stack (oldest->newest) = %d %d %d %d, buttons %u\n",
			       tic, calls, seen[0], seen[1], seen[2], seen[3], b);
		prev = (int)b;
	}
	/* first decision at tic 1: 4 copies of frame 1; at tic 4: 1 1 1 4; at tic 8: 1 1 4 8 ... */
	printf(fails ? "RESULT: FAIL\n" : "RESULT: PASS\n");
	return fails != 0;
}
