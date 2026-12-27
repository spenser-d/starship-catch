"""Extra upper-atmosphere coast; catch geometry keeps its original shape."""
TOWER_OFFSET = 192
CATCH_PIXEL = 272 + TOWER_OFFSET
WORLD_HEIGHT = 384 + TOWER_OFFSET
CAMERA_MAX = WORLD_HEIGHT - 72
MAX_Y_PIXEL = WORLD_HEIGHT - 72

# The ship starts at y=32, just below the roof. The HUD covers the last
# 24 rows. Lowering the wide camera uncovers another two rows of tiles.
DETAIL_X, DETAIL_Y = 20, 20
WIDE_Y = 16
HORIZON = 72
PAD_Y = 120
