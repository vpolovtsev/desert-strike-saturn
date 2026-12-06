#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "../tactics.h"

static int sign(int n) { return (n > 0) - (n < 0); }

static void routeProof(int race, int chapter) {
    tacStart(race, chapter);
    assert(game.mission == -2 && game.fighting && game.count[0] == 3 && game.count[1] == 6);
    for (int i = 0; i < 60; i++) assert(tacStep(0, 0, 0, 0) == 0);
    assert(tac.stage == 0);
    /* Isolate navigation/objectives from combat; separate tests exercise volleys. */
    for (int i = 0; i < 6; i++) {
        game.field[1][i].cooldown = 30000;
        if (race != 0 || chapter != 2 || (i != 0 && i != 2)) game.field[1][i].hp = 0;
    }
    if (race == 0 && chapter == 1) {
        tacStep(0, 0, 1, 0);
        tacStep(0, 0, 1, 0);
        assert(tac.lead == 2);
    }
    for (int ticks = 0; ticks < 8000 && !game.result; ticks++) {
        Point p = game.field[0][tac.lead].position;
        Point order = tacOrderPoint();
        int du = sign(order.u - p.u), dv = sign(order.v - p.v);
        int ability = !tac.pulse && tac.stage < 2 &&
            ((race == 0 && chapter == 0) || (race == 2 && chapter == 2)) &&
            (p.u - tac.site.u) * (p.u - tac.site.u) + (p.v - tac.site.v) * (p.v - tac.site.v) <= 24 * 24;
        tacStep(du, dv, 0, ability);
    }
    assert(game.result == 1 && tac.stage == 2 && !game.fighting);
}

static void combatProof(void) {
    tacStart(0, 0);
    game.count[0] = game.count[1] = 1;
    Vehicle *a = &game.field[0][0], *b = &game.field[1][0];
    a->hp = b->hp = 1;
    a->shield = b->shield = 0;
    a->position.u = 300; a->position.v = 40;
    b->position.u = 310; b->position.v = 40;
    a->cooldown = b->cooldown = 0;
    assert(tacStep(0, 0, 0, 0) == -1);
    assert(a->hp <= 0 && b->hp <= 0);

    tacStart(1, 0);
    game.count[0] = game.count[1] = 1;
    a = &game.field[0][0]; b = &game.field[1][0];
    a->position.u = 100; b->position.u = 300;
    a->position.v = b->position.v = 40;
    a->cooldown = b->cooldown = 0;
    int hp = a->hp;
    tacStep(0, 0, 0, 0);
    assert(a->hp == hp && b->cooldown == 0);

    tacStart(0, 1);
    game.field[0][2].hp = 0;
    assert(tacStep(0, 0, 0, 0) == -1);
    assert(game.field[0][0].hp > 0);

    tacStart(0, 2);
    game.field[0][0].position = game.field[1][2].position;
    int protectedHp = game.field[1][2].hp;
    tacStep(0, 0, 0, 0);
    assert(game.field[1][2].hp == protectedHp && tac.stage == 0);
}

static void escortSupportProof(void) {
    for (int race = 0; race < 3; race++) {
        tacStart(race, 1);
        for (int i = 0; i < 3; i++) {
            Vehicle *v = &game.field[0][i];
            assert(v->hp == fleetRatings(0, v->kind, v->variant).hull + (race == 0 ? (i == 2 ? 8 : 3) : 0));
        }
        assert(game.field[0][2].shield == 0);
    }
    tacStart(2, 1);
    game.count[1] = 0;
    game.field[0][0].hp--;
    game.field[0][2].hp--;
    int ally = game.field[0][0].hp, moth = game.field[0][2].hp;
    game.tick = 59;
    tacStep(0, 0, 0, 0);
    assert(game.field[0][0].hp == ally + 1 && game.field[0][2].hp == moth + 1);
    game.field[0][2].hp--;
    moth = game.field[0][2].hp;
    game.field[0][2].position.u = 300;
    game.tick = 119;
    tacStep(0, 0, 0, 0);
    assert(game.field[0][2].hp == moth);
}

static void formationProof(void) {
    tacStart(0, 1);
    game.count[1] = 0;
    for (int i = 0; i < 3; i++) {
        game.field[0][i].position.u = 400;
        game.field[0][i].position.v = 40;
    }
    for (int i = 0; i < 60; i++) tacStep(0, 0, 0, 0);
    /* Screen x is u-v: courier behind left, the other escort right. */
    Point lead = game.field[0][0].position;
    Point courier = game.field[0][2].position;
    Point wing = game.field[0][1].position;
    assert(courier.u - courier.v < lead.u - lead.v - 25);
    assert(wing.u - wing.v > lead.u - lead.v + 24);
    assert(courier.u >= lead.u - 18 && courier.u <= lead.u - 16);
    tacStep(0, 0, 1, 0);
    for (int i = 0; i < 60; i++) tacStep(0, 0, 0, 0);
    lead = game.field[0][1].position;
    courier = game.field[0][2].position;
    wing = game.field[0][0].position;
    assert(courier.u - courier.v < lead.u - lead.v - 25);
    assert(wing.u - wing.v > lead.u - lead.v + 24);
    for (int i = 0; i < 3; i++) game.field[0][i].position.u = game.field[0][i].position.v = 0;
    for (int i = 0; i < 60; i++) tacStep(0, 0, 0, 0);
    courier = game.field[0][2].position;
    wing = game.field[0][0].position;
    assert(courier.u == 0 && courier.v >= 11);
    assert(wing.v == 0 && wing.u >= 11);
}

static void copyProof(void) {
    tacStart(1, 1);
    for (int i = 0; i < 30; i++) tacStep(1, 0, 0, 0);
    Match saved = game;
    struct TacState savedTac = tac;
    for (int i = 0; i < 80; i++) tacStep(1, i < 20, i == 3, i == 4);
    Match expected = game;
    struct TacState expectedTac = tac;
    game = saved; tac = savedTac;
    for (int i = 0; i < 80; i++) tacStep(1, i < 20, i == 3, i == 4);
    assert(!memcmp(&game, &expected, sizeof(game)));
    assert(!memcmp(&tac, &expectedTac, sizeof(tac)));
}

static void missionRules(void) {
    tacStart(0, 0);
    game.count[1] = 0;
    tacStep(0, 0, 0, 1);
    assert(tac.stage == 0);
    game.field[0][0].position = tac.site;
    tacStep(0, 0, 0, 1);
    assert(tac.stage == 0);
    tac.pulse = 0;
    tacStep(0, 0, 0, 1);
    assert(tac.stage == 1);
    tacStart(1, 0);
    game.count[1] = 0;
    game.field[0][0].position = tac.site;
    game.field[0][1].hp = game.field[0][2].hp = 0;
    assert(tacStep(0, 0, 0, 0) == -1);
    assert(tac.stage == 0 && tac.charge == 0 && !game.fighting);
    tacStart(1, 0);
    game.count[1] = 0;
    tac.stage = 1;
    game.field[0][1].hp = game.field[0][2].hp = 0;
    assert(tacStep(0, 0, 0, 0) == -1);
    tacStart(1, 0);
    game.count[1] = 0;
    tac.stage = 2;
    game.field[0][1].hp = game.field[0][2].hp = 0;
    assert(tacStep(0, 0, 0, 0) == 0);
    tacStart(1, 1);
    assert(game.field[0][0].position.u == 1020 && game.field[0][0].facing == 4);
    assert(tac.site.u == 710 && tac.site.v == 58);
    assert(game.field[1][0].position.u == 735 && game.field[1][2].position.u == 385 &&
           game.field[1][4].position.u == 115);
    game.count[1] = 0;
    game.field[0][0].position = tac.site;
    game.tick = 150;
    tacStep(0, 0, 0, 0);
    assert(tac.charge == 0);
    tacStep(0, 0, 0, 1);
    assert(tac.charge == 1);
    tacStart(1, 2);
    game.field[0][0].position = tac.site;
    for (int i = 0; i < 6; i++) game.field[1][i].cooldown = 30000;
    for (int i = 0; i < 3; i++) game.field[0][i].cooldown = 30000;
    game.field[1][2].hp = game.field[1][3].hp = 0;
    for (int i = 0; i < 70; i++) tacStep(0, 0, 0, 0);
    assert(tac.stage == 0);
    assert(game.field[1][0].hp > 0 && game.field[1][1].hp > 0);
    tacStart(2, 0);
    game.count[1] = 0;
    game.field[0][0].position = tac.site;
    for (int i = 0; i < 60; i++) tacStep(0, 0, 0, 0);
    assert(tac.stage == 1 && tac.site.u < 200);
    tacStart(2, 1);
    for (int i = 0; i < 6; i++) game.field[1][i].cooldown = 30000;
    game.field[1][2].hp = game.field[1][3].hp = 0;
    tacStep(0, 0, 0, 0);
    assert(tac.stage == 0);
    tacStart(2, 2);
    game.count[1] = 0;
    tacStep(0, 0, 0, 1);
    assert(tac.stage == 0);
    game.field[0][0].position = tac.site;
    tac.pulse = 0;
    tacStep(0, 0, 0, 1);
    assert(tac.stage == 1);
    for (int race = 0; race < 3; race++) for (int chapter = 0; chapter < 3; chapter++)
        for (int gate = 0; gate < 2; gate++) for (int reverse = 0; reverse < 2; reverse++) {
            const TacGate *g = &tacGates[race][chapter][gate];
            for (int branch = 0; branch < (g->split ? 2 : 1); branch++) {
                int start = reverse ? g->u1 + 1 : g->u0 - 1;
                int end = reverse ? g->u0 - 1 : g->u1 + 1;
                int blocked = g->split ? g->lo : (g->lo ? g->lo - 1 : g->hi + 1);
                tacStart(race, chapter);
                game.count[1] = 0;
                game.field[0][0].position.u = start;
                game.field[0][0].position.v = blocked;
                tacStep(reverse ? -1 : 1, 0, 0, 0);
                assert(game.field[0][0].position.u == start);
                game.field[0][0].position.v = g->split ?
                    (branch ? WIDTH - 1 : 0) : (g->lo + g->hi) / 2;
                for (int i = 0; i < 500 && game.field[0][0].position.u != end; i++) {
                    Point from = game.field[0][0].position, order;
                    tac.site.u = end;
                    tac.site.v = from.v;
                    order = tacOrderPoint();
                    if (g->split) assert(branch ? order.v > g->hi : order.v < g->lo);
                    tacStep(sign(order.u - from.u), sign(order.v - from.v), 0, 0);
                }
                assert(game.field[0][0].position.u == end);
                if (g->split) {
                    game.field[0][0].position.u = start;
                    game.field[0][0].position.v = branch ? WIDTH - 1 : 0;
                    tac.site.u = (g->u0 + g->u1) / 2;
                    tac.site.v = branch ? WIDTH - 1 : 0;
                    assert(tacOrderPoint().v == tac.site.v);
                    tac.site.v = (g->lo + g->hi) / 2;
                    assert(tacOrderPoint().v == (branch ? g->hi + 1 : g->lo - 1));
                }
            }
        }
}

static void aceProof(void) {
    for (int race = 0; race < 3; race++) {
        operation(race, 1, 0, -1, KINDS, ACE_LICENSE | 31);
        Ratings base = ratings(race, 0, 0), elite = fleetRatings(0, 0, 0);
        assert(elite.hull == base.hull + 2 && elite.shot == base.shot + 1);
        assert(game.field[0][0].hp == elite.hull);
        assert(fleetRatings(1, 0, 0).hull == ratings(0, 0, 0).hull);
        assert(fleetRatings(0, 0, 1).hull == ratings(race, 0, 1).hull);
        assert(fleetRatings(0, 1, 0).shot == ratings(race, 1, 0).shot);
        assert(workStats(0, 3, 0, 0).next[0] == elite.hull + 2);
        game.count[0] = game.count[1] = 1;
        Vehicle *a = &game.field[0][0], *b = &game.field[1][0];
        memset(a, 0, sizeof(*a)); memset(b, 0, sizeof(*b));
        a->hp = elite.hull; a->position.u = 280; a->position.v = 40;
        b->hp = 100; b->position.u = 290; b->position.v = 40; b->cooldown = 100;
        game.fighting = 1; battle();
        assert(b->hp == 100 - elite.shot);
        game.kits = 0;
        assert(fleetRatings(0, 0, 0).hull == base.hull);
    }
}

typedef struct {
    int result, ticks, stage1, stage2, survivors, switches, skills;
} RouteResult;

/* Follow the same sign-to-site steering as a plotted order, with no changes to
   enemies or hull. The alternate run switches twice to start with slot 2. */
static RouteResult liveRoute(int race, int chapter, int switchStart, int useSkill) {
    RouteResult r = {0};
    int priorLead, priorStage;
    tacStart(race, chapter);
    priorLead = tac.lead;
    priorStage = tac.stage;
    for (int tick = 1; tick <= 10000 && !game.result; tick++) {
        Vehicle *lead = &game.field[0][tac.lead];
        Point order = tacOrderPoint();
        int du = sign(order.u - lead->position.u);
        int dv = sign(order.v - lead->position.v);
        int threatened = 0, damaged = 0, skill, change = switchStart && tick <= 2;
        for (int i = 0; i < game.count[1]; i++) {
            Vehicle *enemy = &game.field[1][i];
            int u = enemy->position.u - lead->position.u;
            int v = enemy->position.v - lead->position.v;
            if (enemy->hp > 0 && u * u + v * v <= 55 * 55) threatened = 1;
        }
        for (int i = 0; i < game.count[0]; i++) {
            Vehicle *ally = &game.field[0][i];
            int u = ally->position.u - lead->position.u;
            int v = ally->position.v - lead->position.v;
            if (ally->hp > 0 && u * u + v * v <= 55 * 55 &&
                ally->hp < fleetRatings(0, ally->kind, ally->variant).hull +
                    (race == 0 && chapter == 1 ? (i == 2 ? 8 : 3) : 0))
                damaged = 1;
        }
        skill = useSkill && !tac.pulse &&
            ((threatened && (race != 0 || damaged)) ||
             (tac.stage < 2 && ((race == 0 && chapter == 0) || (race == 2 && chapter == 2)) &&
              (lead->position.u - tac.site.u) * (lead->position.u - tac.site.u) +
              (lead->position.v - tac.site.v) * (lead->position.v - tac.site.v) <= 24 * 24));
        if (change) du = dv = 0;
        tacStep(du, dv, change, skill);
        if (skill) r.skills++;
        if (tac.lead != priorLead) { r.switches++; priorLead = tac.lead; }
        if (tac.stage != priorStage) {
            if (tac.stage == 1) r.stage1 = tick;
            if (tac.stage == 2) r.stage2 = tick;
            priorStage = tac.stage;
        }
        r.ticks = tick;
    }
    r.result = game.result;
    for (int i = 0; i < game.count[0]; i++)
        if (game.field[0][i].hp > 0) r.survivors++;
    printf("expedition race=%d chapter=%d lead=%s skill=%s result=%d ticks=%d "
           "stage1=%d stage2=%d survivors=%d switches=%d skills=%d hp=%d,%d,%d\n",
           race, chapter, switchStart ? "slot2" : "slot0", useSkill ? "auto" : "none", r.result, r.ticks,
           r.stage1, r.stage2, r.survivors, r.switches, r.skills,
           game.field[0][0].hp, game.field[0][1].hp, game.field[0][2].hp);
    return r;
}

static void liveRoutes(void) {
    int failures = 0;
    for (int race = 0; race < 3; race++) for (int chapter = 0; chapter < 3; chapter++) {
        RouteResult normal = liveRoute(race, chapter, 0, 1);
        RouteResult switched = liveRoute(race, chapter, 1, 1);
        printf("lead comparison race=%d chapter=%d outcome_changed=%d tick_delta=%d\n",
               race, chapter, normal.result != switched.result, switched.ticks - normal.ticks);
        if (normal.result != 1) failures++;
        if (switched.result != 1) failures++;
        if (race == 0 && chapter == 1) {
            RouteResult noSkill = liveRoute(race, chapter, 0, 0);
            RouteResult courier = liveRoute(race, chapter, 1, 0);
            if (noSkill.result != 1) failures++;
            if (courier.result != 1) failures++;
        }
    }
    fflush(stdout);
    assert(failures == 0);
}

void testTactics(void) {
    for (int race = 0; race < 3; race++)
        for (int chapter = 0; chapter < 3; chapter++) routeProof(race, chapter);
    combatProof();
    escortSupportProof();
    formationProof();
    copyProof();
    missionRules();
    aceProof();
    liveRoutes();
}
