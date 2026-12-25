// agent_net.c: Bucket 2.13 (D-026). int8 policy inference, integer-only.
//
// Per layer (D-023):  acc = b + sum(x_u8 * w_i8)                     (int32)
//   hidden:  y = clamp((acc * m + 2^(SHIFT-1)) >> SHIFT, 0, 255)      (int64 product;
//            the clamp at 0 is the ReLU)
//   actor:   action = argmax(acc)   (shared scale; first index wins ties, like numpy)
// Activations are stored channel-major: index (c*H + y)*W + x, so the 576 values that
// enter the fc layer are already in PyTorch's (C, H, W) flatten order.
// Direct convolution (no im2col copy). Integer sums are exact, so the summation order
// can't change the result. All buffers are static: no allocation at run time.
#include <stdio.h>
#include "agent_net.h"
#include "agent_net_weights.h"
#ifdef AGENT_NET_SELFTEST
#include "agent_net_golden.h"
#endif

static uint8_t act0[AGENT_NET_C0_OUT * AGENT_NET_C0_OH * AGENT_NET_C0_OW];  // 8x18x30
static uint8_t act1[AGENT_NET_C1_OUT * AGENT_NET_C1_OH * AGENT_NET_C1_OW];  // 16x8x14
static uint8_t act2[AGENT_NET_C2_OUT * AGENT_NET_C2_OH * AGENT_NET_C2_OW];  // 32x3x6
static uint8_t act3[AGENT_NET_FC_OUT];                                      // 64
static int32_t acc4[AGENT_NET_ACTIONS];                                     // 10

static inline uint8_t requant(int32_t acc, int32_t m)
{
	// Right-shifting a negative int64 is implementation-defined in C; GCC on ARM and
	// x86 does an arithmetic shift (same as numpy's >>), and negatives clamp to 0 anyway.
	int64_t p = ((int64_t)acc * m + ((int64_t)1 << (AGENT_NET_SHIFT - 1))) >> AGENT_NET_SHIFT;
	return (uint8_t)(p < 0 ? 0 : p > 255 ? 255 : p);
}

// always_inline (Bucket 2.14): each call gets its own copy with k, s and sizes as
// compile-time constants, so -O3 can fully unroll the kernel loops.
static inline __attribute__((always_inline))
void conv_requant(const uint8_t *in, int ic_n, int h, int w,
                         const int8_t *wt, const int32_t *b, const int32_t *m,
                         int oc_n, int k, int s, uint8_t *out, int oh, int ow)
{
	int oc, oy, ox, ic, ky, kx;
	for (oc = 0; oc < oc_n; oc++) {
		for (oy = 0; oy < oh; oy++) {
			for (ox = 0; ox < ow; ox++) {
				int32_t acc = b[oc];
				for (ic = 0; ic < ic_n; ic++) {
					for (ky = 0; ky < k; ky++) {
						const uint8_t *row = in + (ic * h + oy * s + ky) * w + ox * s;
						const int8_t *wrow = wt + ((oc * ic_n + ic) * k + ky) * k;
						for (kx = 0; kx < k; kx++)
							acc += (int32_t)row[kx] * wrow[kx];
					}
				}
				out[(oc * oh + oy) * ow + ox] = requant(acc, m[oc]);
			}
		}
	}
}

// Fully connected: acc[o] = b[o] + sum_i x[i] * w[o][i]
static inline __attribute__((always_inline))
void fc_acc(const uint8_t *in, int n_in, const int8_t *wt, const int32_t *b,
                   int n_out, int32_t *acc)
{
	int o, i;
	for (o = 0; o < n_out; o++) {
		const int8_t *wrow = wt + o * n_in;
		int32_t a = b[o];
		for (i = 0; i < n_in; i++)
			a += (int32_t)in[i] * wrow[i];
		acc[o] = a;
	}
}

// Run only the first n layers (1 = conv0 ... 5 = whole net). Bucket 2.14: timing
// n = 1..5 and taking differences gives each layer's own cost.
void agent_net_forward_layers(const uint8_t *frames, int n)
{
	int32_t acc3[AGENT_NET_FC_OUT];
	int o;
	if (n < 1) return;
	conv_requant(frames, AGENT_NET_C0_IN, AGENT_NET_IN_H, AGENT_NET_IN_W,
	             agent_net_w0, agent_net_b0, agent_net_m0, AGENT_NET_C0_OUT,
	             AGENT_NET_C0_K, AGENT_NET_C0_S, act0, AGENT_NET_C0_OH, AGENT_NET_C0_OW);
	if (n < 2) return;
	conv_requant(act0, AGENT_NET_C1_IN, AGENT_NET_C0_OH, AGENT_NET_C0_OW,
	             agent_net_w1, agent_net_b1, agent_net_m1, AGENT_NET_C1_OUT,
	             AGENT_NET_C1_K, AGENT_NET_C1_S, act1, AGENT_NET_C1_OH, AGENT_NET_C1_OW);
	if (n < 3) return;
	conv_requant(act1, AGENT_NET_C2_IN, AGENT_NET_C1_OH, AGENT_NET_C1_OW,
	             agent_net_w2, agent_net_b2, agent_net_m2, AGENT_NET_C2_OUT,
	             AGENT_NET_C2_K, AGENT_NET_C2_S, act2, AGENT_NET_C2_OH, AGENT_NET_C2_OW);
	if (n < 4) return;
	fc_acc(act2, AGENT_NET_FC_IN, agent_net_w3, agent_net_b3, AGENT_NET_FC_OUT, acc3);
	for (o = 0; o < AGENT_NET_FC_OUT; o++)
		act3[o] = requant(acc3[o], agent_net_m3[o]);
	if (n < 5) return;
	fc_acc(act3, AGENT_NET_FC_OUT, agent_net_w4, agent_net_b4, AGENT_NET_ACTIONS, acc4);
}

int agent_net_act(const uint8_t *frames)
{
	int a, best = 0;
	agent_net_forward_layers(frames, 5);
	for (a = 1; a < AGENT_NET_ACTIONS; a++)
		if (acc4[a] > acc4[best])
			best = a;                     // strict '>': first index wins ties (numpy argmax)
	return best;
}

unsigned agent_net_buttons(int action)
{
	return (action >= 0 && action < AGENT_NET_ACTIONS) ? agent_net_action_bits[action] : 0;
}

const int32_t *agent_net_last_acc(void)
{
	return acc4;
}

#ifdef AGENT_NET_SELFTEST
static int32_t sum_u8(const uint8_t *p, int n)
{
	int32_t s = 0;
	while (n--)
		s += *p++;
	return s;
}

int agent_net_selftest(char *msg, int msglen)
{
	static const uint8_t *const inputs[AGENT_NET_N_GOLDEN] = {
		agent_net_golden_in0, agent_net_golden_in1, agent_net_golden_in2, agent_net_golden_in3,
	};
	static const char *const names[4] = {"conv0", "conv1", "conv2", "fc"};
	int g, l, a, passed = 0;
	char first[64] = "";
	for (g = 0; g < AGENT_NET_N_GOLDEN; g++) {
		int32_t sums[4];
		int ok = 1, act = agent_net_act(inputs[g]);
		sums[0] = sum_u8(act0, sizeof(act0));
		sums[1] = sum_u8(act1, sizeof(act1));
		sums[2] = sum_u8(act2, sizeof(act2));
		sums[3] = sum_u8(act3, sizeof(act3));
		for (l = 0; l < 4 && ok; l++)
			if (sums[l] != agent_net_golden_sums[g * 4 + l]) {
				ok = 0;
				if (!first[0])
					snprintf(first, sizeof(first), " | g%d %s sum %ld!=%ld", g, names[l],
					         (long)sums[l], (long)agent_net_golden_sums[g * 4 + l]);
			}
		for (a = 0; a < AGENT_NET_ACTIONS && ok; a++)
			if (acc4[a] != agent_net_golden_acc[g * AGENT_NET_ACTIONS + a]) {
				ok = 0;
				if (!first[0])
					snprintf(first, sizeof(first), " | g%d actor acc[%d] %ld!=%ld", g, a,
					         (long)acc4[a], (long)agent_net_golden_acc[g * AGENT_NET_ACTIONS + a]);
			}
		if (ok && act != agent_net_golden_action[g]) {
			ok = 0;
			if (!first[0])
				snprintf(first, sizeof(first), " | g%d action %d!=%d", g, act,
				         agent_net_golden_action[g]);
		}
		passed += ok;
	}
	snprintf(msg, msglen, "NET SELFTEST %s %d/%d%s",
	         passed == AGENT_NET_N_GOLDEN ? "PASS" : "FAIL", passed, AGENT_NET_N_GOLDEN, first);
	return passed;
}
#endif
