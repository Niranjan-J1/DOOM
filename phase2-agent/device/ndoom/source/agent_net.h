// agent_net.h: Bucket 2.13 (D-026). int8 policy inference, integer-only.
// Bit-exact C version of phase2-agent/train/qnet.py (D-023); weights come from the
// generated agent_net_weights.h (tools/export_c.py, D-025). Host- and device-compilable.
#ifndef AGENT_NET_H
#define AGENT_NET_H

#include <stdint.h>

#define AGENT_NET_STACK 4      // frames per observation (oldest first)
#define AGENT_NET_H_IN  40
#define AGENT_NET_W_IN  64

// Run the network on a 4-frame stack [4][40][64] (oldest frame first).
// Returns the action index 0..9 (see agent_net_buttons()).
int agent_net_act(const uint8_t *frames);

// Run only the first n layers (1 = conv0 ... 5 = whole net), for per-layer timing.
void agent_net_forward_layers(const uint8_t *frames, int n);

// D-011 button bitmask for an action index.
unsigned agent_net_buttons(int action);

// Optional: the actor's 10 int32 accumulators from the last agent_net_act() call.
const int32_t *agent_net_last_acc(void);

#ifdef AGENT_NET_SELFTEST
// Run the golden vectors from agent_net_golden.h. Returns how many of them match at
// every layer; writes a one-line summary (and the first mismatch, if any) into msg.
int agent_net_selftest(char *msg, int msglen);
#endif

#endif
