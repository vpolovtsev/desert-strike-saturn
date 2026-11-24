#ifndef CAMPAIGN_H
#define CAMPAIGN_H

enum { STORY_COUNT = 3, PORTS = 5, ANCHORAGE = PORTS };
/* Persistent by faction. Bit positions are the five chart destinations. */
typedef struct {
    unsigned char cleared[3], lastPort[3], quiet;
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
int portOpen(int race, int port);
int rosterKinds(int race);
int rosterKits(int race);
int guidance(int race);
void logVictory(int race, int port);

#endif
