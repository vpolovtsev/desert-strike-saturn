#ifndef SOUND_H
#define SOUND_H

/* One-shot UI, faction weapon and impact cues. Safe to drop when voices are busy. */
enum {
    SFX_NAV,
    SFX_CONFIRM,
    SFX_JUMP,
    SFX_BUY,
    SFX_UNION,
    SFX_COURT,
    SFX_CHOIR,
    SFX_BREACH
};

void playFx(int cue);

#endif
