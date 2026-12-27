#include <stdint.h>
#include "data/game_globals.h"
#define BANKED
#define FALSE 0
#define CAMERA_UNLOCKED 0
#define ACTOR_FLAG_HIDDEN 2
#define ACTOR_FLAG_ACTIVE 32
#define ACTOR_FLAG_DISABLED 64
typedef int16_t INT16;
typedef uint16_t UWORD;
typedef uint8_t UBYTE;
typedef struct { uint16_t x, y; } upoint16_t;
typedef struct { UBYTE flags; upoint16_t pos; UBYTE frame, frame_start, anim_tick; } actor_t;
uint16_t script_memory[128];
actor_t actors[21];
uint16_t camera_x, camera_y;
int8_t camera_offset_x, camera_offset_y, camera_deadzone_x, camera_deadzone_y;
UBYTE camera_settings, player_moving, host_input;
#define INPUT_LEFT (host_input & 1)
#define INPUT_RIGHT (host_input & 2)
#define INPUT_A (host_input & 4)
#define INPUT_B (host_input & 8)
static void activate_actor(actor_t *actor) { actor->flags |= ACTOR_FLAG_ACTIVE; }
static void deactivate_actor(actor_t *actor) { actor->flags &= ~ACTOR_FLAG_ACTIVE; }
