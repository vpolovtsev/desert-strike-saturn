#include <assert.h>
#include "../campaign.h"

void testCampaign(void) {
    Logbook start = logbook;
    for (int r = 0; r < 3; r++) {
        assert(logbook.lastPort[r] == ANCHORAGE && guidance(r));
        assert(portOpen(r, 0) && !portOpen(r, 1) && !portOpen(r, 3));
        assert(rosterKinds(r) == 1 && rosterKits(r) == 0);
        assert(!expeditionRank(r));
        logExpedition(r,2);
        assert(!expeditionRank(r));
        for (int c=0;c<3;c++) {
            logExpedition(r,c); logExpedition(r,c);
            assert(expeditionRank(r)==c+1);
        }
        assert(!logbook.cleared[r] && guidance(r));
        logVictory(r, 0);
        assert(portOpen(r, 1) && portOpen(r, 3) && !portOpen(r, 4));
        assert(rosterKinds(r) == 2 && rosterKits(r) == 0);
        logVictory(r, 1);
        assert(portOpen(r, 2) && portOpen(r, 4) && rosterKinds(r) == 3);
        logVictory(r, 2);
        assert(guidance(r) && rosterKinds(r) == 4 && !rosterKits(r));
        assert(portOpen(r, 5) && !portOpen(r, 6) && !portOpen(r, BLACK_IRIS));
        logVictory(r, 5);
        assert(portOpen(r, 6) && portOpen(r, BLACK_IRIS) && rosterKinds(r) == 5);
        logVictory(r, BLACK_IRIS); /* No side contract required to beat the campaign. */
        assert(!guidance(r));
        logbook.quiet ^= 1 << r;
        logVictory(r, BLACK_IRIS);
        assert(guidance(r)); /* A replay respects explicit re-enabling. */
        logVictory(r, 4);
        assert(rosterKits(r) == 4);
        logVictory(r, 3);
        assert(rosterKits(r) == 7 && logbook.lastPort[r] == 3);
        logVictory(r, 6);
        assert(rosterKits(r) == 31 && logbook.cleared[r] == 255);
    }
    logbook = start;
}
