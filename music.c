#include <sgl.h>
#include "build/cdc.h"

/* The score is mixed on disc. Saturn's external audio inputs feed the stereo mixer. */
static int requested = -1, playing = -1, retry;
void musicInit(void) {
    volatile Uint16 *scsp = (volatile Uint16 *)0x25b00000;
    slSoundOffWait();
    volatile Uint16 *ram = (volatile Uint16 *)SoundRAM;
    ram[0] = 7;
    ram[1] = 0xff00;
    ram[2] = 0;
    ram[3] = 8;
    ram[4] = 0x60fe;
    for (int i = 0; i < 32; i++) {
        scsp[i * 16] = 0;
        scsp[i * 16 + 11] = 0;
    }
    scsp[0] = 0x1000;
    scsp[0x400 / 2] = 0x020f;
    scsp[16 * 16 + 11] = (7 << 5) | 31;
    scsp[17 * 16 + 11] = (7 << 5) | 15;
    slSoundOnWait();
}
void musicPlay(int id) {
    requested = id;
    retry = 0;
}
void musicTick(void) {
    if (requested < 0 || playing == requested)
        return;
    if (retry) {
        retry--;
        return;
    }
    CdcPly play = {0};
    int track = requested + 2;
    CDC_PLY_STYPE(&play) = CDC_PTYPE_TNO;
    CDC_PLY_STNO(&play) = track;
    CDC_PLY_SIDX(&play) = 1;
    CDC_PLY_ETYPE(&play) = CDC_PTYPE_TNO;
    CDC_PLY_ETNO(&play) = track;
    CDC_PLY_EIDX(&play) = 0;
    CDC_PLY_PMODE(&play) = requested < 4 ? 15 : 0;
    if (CDC_CdPlay(&play) == 0)
        playing = requested;
    else
        retry = 20;
}
