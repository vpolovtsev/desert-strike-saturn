#ifndef CAMPAIGN_H
#define CAMPAIGN_H

enum { PORTS = 8, ANCHORAGE = PORTS, BLACK_IRIS = 7 };
/* Pilot v2 keeps the five original clear bits. v1 anchorage 5 maps to 8. */
typedef struct {
    unsigned char cleared[3], lastPort[3], quiet, sorties[3];
} Logbook;
extern Logbook logbook;
typedef struct {
    char *call, *dispatch, *reply, *debrief;
} Transmission;
extern const Transmission dispatches[3][PORTS];
extern char *const fleetName[3], *const campaignName[3], *const captain[3];
extern char *const objective[PORTS], *const reward[PORTS], *const terrainNote[3];
int theaterFor(int race, int port);
int defenderFor(int race, int port);
int branchPort(int port);
int sideContract(int port);
int portOpen(int race, int port);
int rosterKinds(int race);
int rosterKits(int race);
int guidance(int race);
void logVictory(int race, int port);
/* Highest completed expedition chapter count, independently for each fleet. */
int expeditionRank(int race);
void logExpedition(int race, int chapter);
extern const char *const aceName[3];

#endif
