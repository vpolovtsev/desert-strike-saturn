#include <sgl.h>
#include "build/bup.h"
#include "battle.h"
#include "campaign.h"
#include <stddef.h>

/* Match v2 ends at the forts; v3 adds doctrines and objective counters;
   v4 preserves the prefix and appends durable field orders. */
typedef struct { Uint32 version, serial, checksum; } Header;
static struct { Header h; union { Match match; Logbook book; } body; } record;
typedef struct { Uint32 version, bytes, prior, oldest; Uint8 names[2][12]; } Journal;
typedef char MatchV2Prefix[(offsetof(Match, tech) == 3208) ? 1 : -1];
typedef char MatchV3Prefix[(offsetof(Match, orderU) == 3232) ? 1 : -1];
static Journal checkpoint = {0x44530004, sizeof(Match), offsetof(Match,orderU), offsetof(Match,tech), {"DSSTRIKE_A", "DSSTRIKE_B"}};
typedef char PilotPrefix[(offsetof(Logbook,sorties)==7)?1:-1];
static Journal pilot = {0x53470003, sizeof(Logbook), offsetof(Logbook,sorties), offsetof(Logbook,sorties), {"DSS_LOG_A", "DSS_LOG_B"}};
/* Cold BIOS storage in the Saturn's other 1 MiB work-RAM bank, not the
   fast executable/VDP1 staging bank. The upper 128 KiB of LWRAM belong
   to SatLink; no program sections or DMA buffers occupy this reservation. */
typedef struct { Uint32 library[4096], work[2078]; } BackupWork;
#define BUP_RAM ((BackupWork *)0x00240000)
typedef char BackupBounds[(0x00240000+sizeof(BackupWork)<=0x002e0000)?1:-1];
static BupConfig devices[3];
static int ready;
static void init(void) {
    if (ready)
        return;
    slResetDisableWait();
    BUP_Init(BUP_RAM->library, BUP_RAM->work, devices);
    slResetEnableWait();
    ready = 1;
}
static Uint32 checksum(Uint32 bytes) {
    Uint32 h = 2166136261u ^ record.h.version;
    const Uint8 *p = (const Uint8 *)&record.body;
    for (unsigned i = 0; i < bytes; i++) h = (h ^ p[i]) * 16777619u;
    return h ^ record.h.serial;
}
static int readSlot(Journal *j, int slot) {
    BupDir entry;
    if (BUP_Dir(0, j->names[slot], 1, &entry) != 1) return 0;
    Uint32 bytes = entry.datasize - sizeof(Header);
    if ((bytes != j->bytes && bytes != j->prior && bytes != j->oldest) ||
        BUP_Read(0, j->names[slot], (Uint8 *)&record)) return 0;
    if (!(record.h.version==j->version && bytes==j->bytes) &&
        !(record.h.version==j->version-1 && bytes==j->prior) &&
        !(record.h.version==j->version-2 && bytes==j->oldest)) return 0;
    return record.h.checksum == checksum(bytes);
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
    record.h.checksum = checksum(j->bytes);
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
    if (fetch(&pilot)) {
        logbook = record.body.book;
        if (record.h.version!=pilot.version)
            for (int i=0;i<3;i++) logbook.sorties[i]=0;
        if (record.h.version==0x53470001)
            for (int i=0;i<3;i++) if (logbook.lastPort[i]==5) logbook.lastPort[i]=ANCHORAGE;
    }
}
char *saveMatch(void) {
    char *err = store(&checkpoint);
    return err ? err : "Checkpoint saved";
}
int loadMatch(void) {
    if (!fetch(&checkpoint)) return 0;
    if (record.h.version != checkpoint.version) {
        Uint8 *bytes=(Uint8 *)&record.body.match;
        unsigned prefix=record.h.version==checkpoint.version-1 ? checkpoint.prior : checkpoint.oldest;
        for (unsigned i=prefix;i<checkpoint.bytes;i++) bytes[i]=0;
        if (record.h.version==checkpoint.version-2 && record.body.match.mission<0) {
            record.body.match.kinds=KINDS;
            record.body.match.kits=(1<<KINDS)-1;
        }
    }
    game = record.body.match;
    if (record.h.version!=checkpoint.version) migrateFormation();
    return 1;
}
