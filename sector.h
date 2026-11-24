#ifndef SECTOR_H
#define SECTOR_H
#include "campaign.h"
enum { FLIGHT_FRAMES = 112, CINE_FRAMES = 150 };
void sectorBackdrop(void);
void plotRoute(int race, int dock, int target, int travel, unsigned frame);
void fleetShip(int race, unsigned frame);
void cinematic(int race, int scene, unsigned tick);
#endif
