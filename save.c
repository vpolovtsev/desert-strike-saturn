#include <sgl.h>
#include "build/bup.h"
#include "battle.h"
#include "campaign.h"

/* Match v1 was a raw image of a different roster/vehicle layout. Reject it;
   a new checkpoint overwrites one generation at a time, never on boot. The
   independent pilot journal must not rewind when an older battle is loaded. */
typedef struct { Uint32 version, serial, checksum; } Header;
static struct { Header h; union { Match match; Logbook book; } body; } record;
typedef struct { Uint32 version, bytes; Uint8 names[2][12]; } Journal;
static Journal checkpoint = {0x44530002, sizeof(Match), {"DSSTRIKE_A", "DSSTRIKE_B"}};
static Journal pilot = {0x53470001, sizeof(Logbook), {"DSS_LOG_A", "DSS_LOG_B"}};
static Uint32 library[4096] __attribute__((aligned(16))), work[2078];
static BupConfig devices[3];
static int ready;
static void init(void) {
    if (ready)
        return;
    slResetDisableWait();
    BUP_Init(library, work, devices);
    slResetEnableWait();
    ready = 1;
}
static Uint32 checksum(const Journal *j) {
    Uint32 h = 2166136261u ^ record.h.version;
    const Uint8 *p = (const Uint8 *)&record.body;
    for (unsigned i = 0; i < j->bytes; i++) h = (h ^ p[i]) * 16777619u;
    return h ^ record.h.serial;
}
static int readSlot(Journal *j, int slot) {
    BupDir entry;
    if (BUP_Dir(0, j->names[slot], 1, &entry) != 1 ||
        entry.datasize != sizeof(Header) + j->bytes ||
        BUP_Read(0, j->names[slot], (Uint8 *)&record)) return 0;
    return record.h.version == j->version && record.h.checksum == checksum(j);
}
static int newest(Journal *j, Uint32 *serial) {
    int found = -1;
    *serial = 0;
    for (int i = 0; i < 2; i++)
        if (readSlot(j, i) && (found < 0 || (Sint32)(record.h.serial - *serial) > 0)) {
            *serial = record.h.serial;
            found = i;
        }
    return found;
}
static char *store(Journal *j) {
    Uint32 serial;
    BupDir entry = {0};
    BupStat stat;
    init();
    entry.datasize = sizeof(Header) + j->bytes;
    if (BUP_Stat(0, entry.datasize, &stat)) return "Backup memory unavailable";
    int slot = newest(j, &serial) == 0 ? 1 : 0;
    for (int i = 0; i < 11; i++) entry.filename[i] = j->names[slot][i];
    const char *label = j == &pilot ? "Pilot log" : "Signal Run";
    for (int i = 0; label[i]; i++) entry.comment[i] = label[i];
    entry.language = BUP_ENGLISH;
    if (j == &pilot) record.body.book = logbook;
    else record.body.match = game;
    record.h.serial = serial + 1;
    record.h.version = j->version;
    record.h.checksum = checksum(j);
    slResetDisableWait();
    int err = BUP_Write(0, &entry, (Uint8 *)&record, 0);
    slResetEnableWait();
    if (err == BUP_NOT_ENOUGH_MEMORY) return "Backup memory full";
    if (err || BUP_Verify(0, j->names[slot], (Uint8 *)&record)) return "Save failed";
    return 0;
}
static int fetch(Journal *j) {
    Uint32 serial;
    init();
    int slot = newest(j, &serial);
    return slot >= 0 && readSlot(j, slot);
}
char *saveLog(void) { return store(&pilot); }
void loadLog(void) {
    if (fetch(&pilot)) logbook = record.body.book;
}
char *saveMatch(void) {
    char *err = store(&checkpoint);
    return err ? err : "Checkpoint saved";
}
int loadMatch(void) {
    if (!fetch(&checkpoint)) return 0;
    game = record.body.match;
    return 1;
}
