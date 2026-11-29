# INAZUMA ELEVEN: Victory Road 7.1.0 (main build ID e97ce4b17ded638d4a02f8414658200e): 60 fps patches, the equivalents of the community's "Dynamic 60 FPS" mod by Fl4sh for 7.0.0
# (which writes main+0x4A2028 <- 21008052 and main+0xCBA478 <- 13000014 in 7.0.0's main; the 7.0.0 offsets are shifted in 7.1.0).
#
# 1. main+0x4A2028: the window wrapper passes the game's present interval (w19; 30 fps: 2) to nvnWindowSetPresentInterval; the mod makes it mov w1, #1. Same offset in 7.1.0.
# 2. The mod's 13000014 is `b +0x4c`. In 7.1.0 the code it replaced is in the engine's frame limiter, main+0xCBEC10 (moved by 0x48d0 since 7.0.0): it reads the time
#    since the last call (nn::os tick), works out the frame time it wants (1/fps; fps is the u16 at settings+0x40, 30 here), and when time is left (b.le not taken) it calls
#    SleepThread for the rest in milliseconds (main+0x49a370) and then spins until the time is up. Making the b.le at main+0xCBED48 an unconditional `b` to the same target
#    (+0x4c, 0xCBED94) skips the wait: the frame is held only by the present (interval 1 = the display) and the work. The time step it stores ([x20+0xc40]) is still measured.
#    Found by the host's sleep trace (DM_SLEEP_BT 20-30 with the thread's stack): the main thread slept 23-26 ms a frame from main+0xCBED64.
# With these the game runs at whatever its frames take; the host's DM_FPS_FREE mode and the pause menu's Frame limit (30 / 60 / 90 / 120) set the limit.
CUTS = {
    'e97ce4b17ded638d4a02f8414658200e': [
        (0x4a2028, 'e103132a', '21008052', 'the window wrapper passes present interval 1 (mov w1, #1) instead of the game\'s interval in w19'),
        (0xcbed48, '6d020054', '13000014', 'the frame limiter skips its SleepThread and spin wait (b.le -> b, +0x4c)'),
    ],
}
