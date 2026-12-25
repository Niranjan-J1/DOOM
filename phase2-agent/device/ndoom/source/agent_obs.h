// agent_obs.h — Bucket 2.4 (D-012): agent observation = 64x40 grayscale
// downsampled from Doom's 320x200 8-bit palette frame (screens[0]).
#ifndef AGENT_OBS_H
#define AGENT_OBS_H

#include <stdint.h>

#define OBS_W 64
#define OBS_H 40
#define OBS_BLOCK 5   // 320/64 == 200/40 == 5

extern uint8_t agent_obs[OBS_H][OBS_W];   // latest observation, 0..255
extern int agent_obs_seq;                 // +1 per agent_obs_grab() (Bucket 2.15: fresh-frame check)

// Build palette->luma and luma->nearest-gray-palette-index tables.
// rgb24: Doom's 256-entry base palette as 0xRRGGBB.
void agent_obs_init(const unsigned int *rgb24);

// Downsample a 320x200 palette-index frame into agent_obs (5x5 block mean).
void agent_obs_grab(const uint8_t *screen);

// Draw agent_obs enlarged x2 into the top-right of the CX II 8-bit LCD buffer.
// lcd: start of the 240x320 column-major LCD buffer (CX II layout).
void agent_obs_draw_cx2(uint8_t *lcd);

// Benchmark agent_obs_grab: blocks ~1-2 s, returns microseconds per call.
int agent_obs_bench_us(const uint8_t *screen);

// Real-time clock (seconds).
unsigned agent_rtc_seconds(void);

// ---- Bucket 2.6: frame dump for the ViZDoom-vs-nDoom comparison ----
// Set to 1 (P key) to dump the next finished frame; agent_obs_dump_pending()
// clears it. File "agentdumpN.tns" next to the WAD, N = 1, 2, ...
// Layout (little-endian, 32-byte header): "ADMP", u32 leveltime, u32 gametic,
//   i32 player x, i32 player y (16.16 fixed), u32 player angle (BAM),
//   u16 320, u16 200, u16 64, u16 40,
//                         320*200 palette indices, 64*40 observation.
extern int agent_dump_req;
// If a dump was requested: grab the observation from screen and write the
// file. Returns the dump number written, 0 if none requested, -1 on error.
int agent_obs_dump_pending(const uint8_t *screen, int leveltime, int gametic,
                           int px, int py, unsigned angle);

#endif
