#ifndef TERRAIN_STORE_H
#define TERRAIN_STORE_H

/* Call before starting music. Returns nonzero only after the full disc file
   is resident; repeated calls return the first result without disc access. */
int terrainStoreInit(void);

#endif
