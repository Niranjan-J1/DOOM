/* Bucket 2.12: compile + sanity check for the generated agent_net headers.
 * Host (WSL):  gcc -Wall -Wextra -DAGENT_NET_SELFTEST -I<dir> tools/check_headers.c -o /tmp/chk && /tmp/chk
 * Device compiler (compile only):  nspire-gcc -Wall -Wextra -DAGENT_NET_SELFTEST -I<dir> -c tools/check_headers.c
 * The checksum must equal the one printed by tools/export_c.py. */
#include <stdio.h>
#include "agent_net_weights.h"
#include "agent_net_golden.h"

#define SUM(a) do { long s_ = 0; for (unsigned i_ = 0; i_ < sizeof(a) / sizeof((a)[0]); i_++) s_ += (a)[i_]; \
                    total += s_; printf("  %-24s %6u elems %7u bytes\n", #a, \
                    (unsigned)(sizeof(a) / sizeof((a)[0])), (unsigned)sizeof(a)); } while (0)

int main(void)
{
	long total = 0;
	unsigned bytes = sizeof(agent_net_w0) + sizeof(agent_net_w1) + sizeof(agent_net_w2) +
	                 sizeof(agent_net_w3) + sizeof(agent_net_w4) +
	                 sizeof(agent_net_b0) + sizeof(agent_net_b1) + sizeof(agent_net_b2) +
	                 sizeof(agent_net_b3) + sizeof(agent_net_b4) +
	                 sizeof(agent_net_m0) + sizeof(agent_net_m1) + sizeof(agent_net_m2) +
	                 sizeof(agent_net_m3);
	printf("weights:\n");
	SUM(agent_net_w0); SUM(agent_net_w1); SUM(agent_net_w2); SUM(agent_net_w3); SUM(agent_net_w4);
	printf("checksum: sum of all int8 weights = %ld\n", total);
	printf("network data: %u bytes = %.1f KB (shift %d, %d actions)\n",
	       bytes, bytes / 1024.0, AGENT_NET_SHIFT, AGENT_NET_ACTIONS);
	printf("golden: %d frame stacks, expected actions", AGENT_NET_N_GOLDEN);
	for (int g = 0; g < AGENT_NET_N_GOLDEN; g++)
		printf(" %d", agent_net_golden_action[g]);
	printf("\nsizeof(int8_t)=%u, signed: %s\n", (unsigned)sizeof(int8_t),
	       (int8_t)-1 < 0 ? "yes" : "NO (check -fsigned-char)");
	return 0;
}
