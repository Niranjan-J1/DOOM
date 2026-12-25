// agent.h — Agent action interface (bucket 2.3, decision D-011).
// One action bitmask is applied per game tic. Manual keys and the agent
// both produce this same bitmask, so the game sees identical inputs either way.
#ifndef AGENT_H
#define AGENT_H

#include <stdint.h>

typedef uint16_t agent_action_t;

#define ACT_FORWARD   (1u << 0)
#define ACT_BACK      (1u << 1)
#define ACT_TURN_L    (1u << 2)
#define ACT_TURN_R    (1u << 3)
#define ACT_STRAFE_L  (1u << 4)
#define ACT_STRAFE_R  (1u << 5)
#define ACT_FIRE      (1u << 6)
#define ACT_USE       (1u << 7)
#define ACT_RUN       (1u << 8)

// Returns the agent's action for this tic. Only called while AI mode is on
// and the player is in a level (not in a menu).
agent_action_t agent_act(int tic);

// 1 while AI mode is on (toggled with Z in I_StartTic). Bucket 2.4.
extern int agent_mode;

// Bucket 2.15: clear the frame stack and held action (call when AI mode switches on).
void agent_reset(void);

// Name of the action chosen at the last decision ("fwd", "use", ... or "-").
const char *agent_last_action_name(void);

#endif
