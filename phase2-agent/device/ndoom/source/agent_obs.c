// agent_obs.c — Bucket 2.4 (D-012). Integer-only; no per-frame allocation.
#include "agent_obs.h"

#define SRC_W 320
#define SRC_H 200

// CX II LCD layout used by nDoom's myBlit8CX2: column-major, 240 bytes per
// column, Doom row r lands at index (20 + 199 - r) within its column.
#define LCD_COL     240
#define LCD_YOFF    20

#define RTC_ADDR ((volatile unsigned *)0x90090000)   // seconds counter

uint8_t agent_obs[OBS_H][OBS_W];

static uint8_t pal_luma[256];     // palette index -> luma 0..255
static uint8_t luma_to_idx[256];  // luma -> nearest gray palette index (for display)

unsigned agent_rtc_seconds(void)
{
	return *RTC_ADDR;
}

void agent_obs_init(const unsigned int *rgb24)
{
	int i, l;
	int gray_idx[256], gray_luma[256], ngray = 0;

	for (i = 0; i < 256; i++) {
		unsigned c = rgb24[i];
		int r = (c >> 16) & 0xFF, g = (c >> 8) & 0xFF, b = c & 0xFF;
		pal_luma[i] = (uint8_t)((77 * r + 150 * g + 29 * b) >> 8);  // BT.601
		if (r == g && g == b) {                                      // pure grays
			gray_idx[ngray] = i;
			gray_luma[ngray] = r;
			ngray++;
		}
	}
	for (l = 0; l < 256; l++) {
		int best = 0, bestd = 1 << 30, k;
		for (k = 0; k < ngray; k++) {
			int d = gray_luma[k] - l;
			if (d < 0) d = -d;
			if (d < bestd) { bestd = d; best = gray_idx[k]; }
		}
		luma_to_idx[l] = (uint8_t)best;
	}
}

void agent_obs_grab(const uint8_t *screen)
{
	int oy, ox, dy;
	for (oy = 0; oy < OBS_H; oy++) {
		const uint8_t *row0 = screen + oy * OBS_BLOCK * SRC_W;
		for (ox = 0; ox < OBS_W; ox++) {
			const uint8_t *p = row0 + ox * OBS_BLOCK;
			unsigned sum = 0;
			for (dy = 0; dy < OBS_BLOCK; dy++, p += SRC_W)
				sum += pal_luma[p[0]] + pal_luma[p[1]] + pal_luma[p[2]]
				     + pal_luma[p[3]] + pal_luma[p[4]];
			// sum/25 ~= (sum*41)>>10 ; max 6375*41>>10 = 255
			agent_obs[oy][ox] = (uint8_t)((sum * 41) >> 10);
		}
	}
}

void agent_obs_draw_cx2(uint8_t *lcd)
{
	int oy, ox;
	const int x0 = SRC_W - 2 * OBS_W;   // top-right corner
	for (oy = 0; oy < OBS_H; oy++) {
		for (ox = 0; ox < OBS_W; ox++) {
			uint8_t idx = luma_to_idx[agent_obs[oy][ox]];
			int x = x0 + 2 * ox, r = 2 * oy;
			uint8_t *c0 = lcd + x * LCD_COL + LCD_YOFF + (SRC_H - 1 - r);
			uint8_t *c1 = c0 + LCD_COL;
			c0[0] = idx; c0[-1] = idx;   // rows r, r+1 (row r+1 is one byte lower)
			c1[0] = idx; c1[-1] = idx;
		}
	}
}

int agent_obs_bench_us(const uint8_t *screen)
{
	unsigned t0, t1;
	int iters = 0;
	long spin = 0;
	t0 = agent_rtc_seconds();
	// sync to a second edge; give up (return -1) if the RTC never ticks
	while ((t1 = agent_rtc_seconds()) == t0)
		if (++spin > 200000000L) return -1;
	while (agent_rtc_seconds() == t1) {                  // count calls in 1 s
		agent_obs_grab(screen);
		if (++iters > 100000) return -2;                 // RTC stuck mid-count
	}
	return iters > 0 ? 1000000 / iters : -1;
}
