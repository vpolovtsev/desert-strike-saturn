#ifndef SECTOR_H
#define SECTOR_H
#include "campaign.h"
enum { FLIGHT_FRAMES = 112, CINE_FRAMES = 150 };
enum { SORTIE_RELEASE=42, SORTIE_CLEAR=100, SORTIE_FRAMES=196 };
void sectorBackdrop(void);
void plotRoute(int race, int dock, int target, int travel, unsigned frame);
void fleetShip(int race, unsigned frame);
void cinematic(int race, int scene, unsigned tick);
#endif
