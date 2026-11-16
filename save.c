#include <sgl.h>
#include "build/bup.h"
#include "battle.h"

/* Alternate generations so a failed write leaves the previous checkpoint. */
typedef struct {
    Uint32 version, serial, checksum;
    Match match;
} Checkpoint;
static Uint32 library[4096] __attribute__((aligned(16))), work[2078];
static BupConfig devices[3];
static Checkpoint buffer;
static Uint8 names[2][12] = {"DSSTRIKE_A", "DSSTRIKE_B"};
static int ready;
static void init(void) {
    if (ready)
        return;
    slResetDisableWait();
    BUP_Init(library, work, devices);
    slResetEnableWait();
    ready = 1;
}
static Uint32 checksum(void) {
    Uint32 h = 2166136261u;
    Uint8 *p = (Uint8 *)&buffer.match;
    for (unsigned i = 0; i < sizeof(Match); i++)
        h = (h ^ p[i]) * 16777619u;
    return h ^ buffer.serial;
}
static int readSlot(int slot) {
    BupDir entry;
    if (BUP_Dir(0, names[slot], 1, &entry) != 1 || entry.datasize != sizeof(buffer))
        return 0;
    if (BUP_Read(0, names[slot], (Uint8 *)&buffer))
        return 0;
    return buffer.version == 0x44530001 && buffer.checksum == checksum();
}
static int newest(Uint32 *serial) {
    int found = -1;
    *serial = 0;
    for (int i = 0; i < 2; i++)
        if (readSlot(i) && (found < 0 || buffer.serial > *serial)) {
            *serial = buffer.serial;
            found = i;
        }
    return found;
}
char *saveMatch(void) {
    Uint32 serial;
    BupDir entry = {0};
    BupStat stat;
    init();
    if (BUP_Stat(0, sizeof(buffer), &stat))
        return "Backup memory unavailable";
    int slot = newest(&serial) == 0 ? 1 : 0;
    for (int i = 0; i < 11; i++)
        entry.filename[i] = names[slot][i];
    const char label[] = "Frontier";
    for (int i = 0; label[i]; i++)
        entry.comment[i] = label[i];
    entry.datasize = sizeof(buffer);
    entry.language = BUP_ENGLISH;
    buffer.match = game;
    buffer.serial = serial + 1;
    buffer.version = 0x44530001;
    buffer.checksum = checksum();
    slResetDisableWait();
    int err = BUP_Write(0, &entry, (Uint8 *)&buffer, 0);
    slResetEnableWait();
    if (err == BUP_NOT_ENOUGH_MEMORY)
        return "Backup memory full";
    if (err || BUP_Verify(0, names[slot], (Uint8 *)&buffer))
        return "Save failed";
    return "Checkpoint saved";
}
int loadMatch(void) {
    Uint32 serial;
    init();
    int slot = newest(&serial);
    if (slot < 0 || !readSlot(slot))
        return 0;
    game = buffer.match;
    return 1;
}
