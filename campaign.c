#include "campaign.h"

Logbook logbook = {{0, 0, 0}, {ANCHORAGE, ANCHORAGE, ANCHORAGE}, 0};
char *const campaignName[] = {"The Last Mile", "The Broken Diadem", "A Voice for the Deep"};
char *const fleetName[] = {"Tern survey tender", "Votive prism ark", "Canticle seedship"};
char *const captain[] = {"Pilot Sen", "Cantor Eshe", "The First Voice"};
char *const objective[] = {"Break the outer sentry", "Break the inner battery", "Destroy the command core",
                           "Hold your core for 3 waves", "Breach the battery by wave 5"};
char *const reward[] = {"License / second chassis", "License / third chassis", "Campaign seal / route secured",
                        "Kits / first and second chassis", "Kit / third chassis"};
char *const terrainNote[] = {"North berm cuts ranged damage", "Midline coils cycle fire faster", "South shoals slow heavy frames"};

/* Each dispatch is two radio lines; the reply doubles as optional field instruction. */
const Transmission dispatches[3][PORTS] = {
    {{"Last Light", "Eleven homesteads on one weak signal.", "Kites pair shots. Spread the line.", "Eleven windows light up on the mesa."},
     {"Vacuum Lease", "Their toll gate holds our air tanks.", "Lead with Rigs. Armor buys time.", "The tankers land without a tariff."},
     {"The Open Band", "One relay left. Give the sky back.", "Arrays outrange the line. Screen them.", "No one owns the signal anymore."},
     {"Dead Reckoning", "A survey crew is still out there.", "Hold three waves. Keep the core lit.", "The crew brings its field kits home."},
     {"Night Freight", "We have five tides to board a hulk.", "Invest in a breach, not the relay.", "We salvage a new Array assembly."}},
    {{"The First Shard", "A stolen lens sings from the vault.", "Guards lead. Their shields take point.", "One true note returns to the choir."},
     {"Glass Witness", "Our exiles keep the second fragment.", "Harps arc between clustered targets.", "The exiles give their names again."},
     {"Crownless", "The throne is empty. Break its echo.", "Lances spike on every third volley.", "The empire ends. The Court remains."},
     {"Votive Watch", "Stand vigil over the pilgrim ships.", "Keep your core alive for three waves.", "The pilgrims offer two votive lenses."},
     {"The Ninth Bell", "The last archive falls in five bells.", "Break both walls before time runs out.", "The final lens survives the collapse."}},
    {{"A Thin Note", "The fen has lost its smallest voices.", "Twins hatch in pairs. Fill the gaps.", "The hatcheries begin to answer."},
     {"Borrowed Breath", "Something below the ice is breathing.", "Eels heal. Let the brood screen them.", "A buried voice joins the chorus."},
     {"Unison", "The silent machine eats our song.", "Pods burst once. Aim for a crowd.", "For the first time, the deep sings."},
     {"Nursery Tide", "Guard the eggs until the third tide.", "Your core must survive three waves.", "Two new strains wake in the nursery."},
     {"Molting Moon", "A seed is trapped inside that shell.", "Five waves to shatter the battery.", "The old seed teaches a new shape."}}
};

int theaterFor(int race, int port) {
    static const unsigned char offset[PORTS] = {0, 1, 2, 2, 0};
    return (race + offset[port]) % 3;
}
int defenderFor(int race, int port) {
    static const unsigned char offset[PORTS] = {1, 2, 1, 2, 2};
    return (race + offset[port]) % 3;
}
int portOpen(int race, int port) {
    static const unsigned char need[PORTS] = {0, 1, 2, 1, 2};
    return (logbook.cleared[race] & need[port]) == need[port];
}
int rosterKinds(int race) {
    int mask = logbook.cleared[race];
    return 1 + !!(mask & 1) + !!(mask & 2);
}
int rosterKits(int race) {
    int mask = logbook.cleared[race];
    return ((mask & 8) ? 3 : 0) | ((mask & 16) ? 4 : 0);
}
int guidance(int race) { return !(logbook.quiet & (1 << race)); }
void logVictory(int race, int port) {
    if (port == STORY_COUNT - 1 && !(logbook.cleared[race] & (1 << port)))
        logbook.quiet |= 1 << race;
    logbook.cleared[race] |= 1 << port;
    logbook.lastPort[race] = (unsigned char)port;
}
