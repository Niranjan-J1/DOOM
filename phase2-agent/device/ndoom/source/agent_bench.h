// agent_bench.h: Bucket 2.14 (D-027). Calculator-only timing of the int8 network.
#ifndef AGENT_BENCH_H
#define AGENT_BENCH_H

#include <stdint.h>

extern int agent_net_live;          // M key toggles: run the net every 4 tics (no acting)
extern int agent_net_last_action;   // last action chosen in live mode (-1 = none yet)
extern int agent_net_decisions;     // decisions run in live mode

// N key: time the whole net (2 s) and layers 1..5 (1 s each). Blocks ~8 s.
// Writes a one-line result into msg and the breakdown to agentnet_bench.tns.
int agent_net_bench(const uint8_t *screen, char *msg, int msglen);

// Live mode: call once per drawn frame after agent_obs_grab().
void agent_net_live_tick(int tic);
void agent_net_live_reset(void);

#endif
