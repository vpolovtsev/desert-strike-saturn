#ifndef TERRAIN_STORE_H
#define TERRAIN_STORE_H

/* Call before starting music. Returns nonzero only after the full disc file
   is resident; repeated calls return the first result without disc access. */
int terrainStoreInit(void);
/* Returns the resident race record (36 coordinate bytes followed by its LZ
   plate payload), or null for an invalid race or terrain load failure. */
const unsigned char *campaignAtlas(int race);

/* Big-endian CD directory; one changing rectangle per 56x48 building.
   The boot loader installs all 32 poses below the relief staging plane. */
typedef struct {
    unsigned int offset;
    unsigned char x,y,w,h;
} FortClip;
enum { FORT_POSES=32 };
#define FORT_MOTION_DATA ((const unsigned char *)0x00250000)

#endif
