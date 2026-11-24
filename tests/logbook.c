#include <assert.h>
#include "../campaign.h"

void testCampaign(void) {
    Logbook start = logbook;
    for (int r = 0; r < 3; r++) {
        assert(logbook.lastPort[r] == ANCHORAGE && guidance(r));
        assert(portOpen(r, 0) && !portOpen(r, 1) && !portOpen(r, 3));
        assert(rosterKinds(r) == 1 && rosterKits(r) == 0);
        logVictory(r, 0);
        assert(portOpen(r, 1) && portOpen(r, 3) && !portOpen(r, 4));
        assert(rosterKinds(r) == 2 && rosterKits(r) == 0);
        logVictory(r, 1);
        assert(portOpen(r, 2) && portOpen(r, 4) && rosterKinds(r) == 3);
        logVictory(r, 2); /* Neither optional contract is required. */
        assert(!guidance(r) && !rosterKits(r));
        logbook.quiet ^= 1 << r;
        logVictory(r, 2);
        assert(guidance(r)); /* A replay respects explicit re-enabling. */
        logVictory(r, 4);
        assert(rosterKits(r) == 4);
        logVictory(r, 3);
        assert(rosterKits(r) == 7 && logbook.lastPort[r] == 3);
    }
    logbook = start;
}
