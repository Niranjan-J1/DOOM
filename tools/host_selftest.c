/* Bucket 2.13: run the device inference engine (agent_net.c) on the laptop against
 * the golden vectors, and time it. Build + run in WSL:
 *   S=phase2-agent/device/ndoom/source
 *   gcc -O2 -Wall -Wextra -DAGENT_NET_SELFTEST -I$S $S/agent_net.c tools/host_selftest.c -o /tmp/hst && /tmp/hst
 */
#include <stdio.h>
#include <time.h>
#include "agent_net.h"
#include "agent_net_golden.h"

int main(void)
{
	char msg[160];
	int passed = agent_net_selftest(msg, sizeof(msg));
	printf("%s\n", msg);

	const int n = 2000;
	volatile int sink = 0;
	clock_t t0 = clock();
	for (int i = 0; i < n; i++)
		sink += agent_net_act(agent_net_golden_in0);
	double us = 1e6 * (double)(clock() - t0) / CLOCKS_PER_SEC / n;
	printf("host speed: %.1f us per decision (laptop CPU; the calculator is 2.14)\n", us);
	printf("buttons for golden actions:");
	for (int g = 0; g < AGENT_NET_N_GOLDEN; g++)
		printf(" %d->0x%03x", agent_net_golden_action[g], agent_net_buttons(agent_net_golden_action[g]));
	printf("\n");
	return passed == AGENT_NET_N_GOLDEN ? 0 : 1;
}
