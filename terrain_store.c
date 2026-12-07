#include <sgl.h>
#include "build/gfs.h"
#include "build/terrain_size.h"
#include "terrain_store.h"

/* Terrain occupies the bottom of low work RAM. GFS retains its manager and
   directory pointers, so its aligned workspace lives in the last 8 KiB of
   this reservation for the rest of the program. Backup RAM begins at
   0x00240000. One open handle is enough for the synchronous GFS_Load. */
enum { TERRAIN_CAPACITY = 0x3e000, DIRECTORY_ENTRIES = 64 };
typedef struct {
    Uint32 manager[(GFS_WORK_SIZE(1) + 3) / 4];
    GfsDirName entries[DIRECTORY_ENTRIES];
    GfsDirTbl directory;
} TerrainGfsWork;
#define TERRAIN_DATA ((void *)0x00200000)
#define TERRAIN_GFS ((TerrainGfsWork *)0x0023e000)
typedef char TerrainWorkBounds[(sizeof(TerrainGfsWork) <= 0x2000) ? 1 : -1];
typedef char TerrainDataBounds[(TERRAIN_BYTES > 0 && TERRAIN_BYTES <= TERRAIN_CAPACITY) ? 1 : -1];

static int atlasDirectoryValid(const volatile Uint32 *directory) {
    Uint32 previous = 0;
    int i;
    if (TERRAIN_ATLAS_BYTES < 12 + 3 * (36 + 512 + 1)) return 0;
    for (i = 0; i < 3; ++i) {
        Uint32 offset = directory[i];
        Uint32 end = i == 2 ? TERRAIN_ATLAS_BYTES : directory[i + 1];
        if ((offset & 3) || offset < 12 ||
            (i == 0 && offset != 12) || (i && offset <= previous) ||
            end < offset || end - offset < 36 + 512 + 1)
            return 0;
        previous = offset;
    }
    return 1;
}

const unsigned char *campaignAtlas(int race) {
    const volatile Uint32 *directory =
        (const volatile Uint32 *)((const unsigned char *)TERRAIN_DATA +
                                  TERRAIN_ATLAS_OFFSET);
    if (race < 0 || race >= 3) return 0;
    return (const unsigned char *)directory + directory[race];
}

int terrainStoreInit(void) {
    static int result; /* 0: not attempted, -1: failed, 1: loaded */
    TerrainGfsWork *work = TERRAIN_GFS;
    GfsDirId info;
    Sint32 count, fid;
    const volatile Uint32 *directory;
    if (result) return result > 0;
    result = -1;
    GFS_DIRTBL_TYPE(&work->directory) = GFS_DIR_NAME;
    GFS_DIRTBL_NDIR(&work->directory) = DIRECTORY_ENTRIES;
    GFS_DIRTBL_DIRNAME(&work->directory) = work->entries;
    count = GFS_Init(1, work->manager, &work->directory);
    if (count < 0 || count >= DIRECTORY_ENTRIES) return 0;
    fid = GFS_NameToId((Sint8 *)"TERRAIN.BIN");
    if (fid < 0 || GFS_GetDirInfo(fid, &info) != GFS_ERR_OK ||
        (GFS_DIR_ATR(&info) & GFS_ATR_DIR) ||
        GFS_DIR_SIZE(&info) != TERRAIN_BYTES) return 0;
    if (GFS_Load(fid, 0, TERRAIN_DATA, TERRAIN_BYTES) != TERRAIN_BYTES) return 0;
    directory = (const volatile Uint32 *)((const unsigned char *)TERRAIN_DATA +
                                         TERRAIN_ATLAS_OFFSET);
    if (!atlasDirectoryValid(directory)) return 0;
    result = 1;
    return 1;
}

