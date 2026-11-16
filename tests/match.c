#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "../battle.h"

static void tickWave(void) {
    game.fighting = 1;
    for (int i = 0; i < 8000 && game.fighting; i++)
        battle();
    assert(!game.fighting);
}
static void economy(void) {
    newMatch(2, 0);
    assert(game.count[0] == 4);
    int before = game.credits[0];
    buy(0, 0, 0, 0);
    assert(game.count[0] == 6 && game.credits[0] == before - 2);
    buy(0, 0, 0, 0);
    assert(game.count[0] == 6 && game.credits[0] == before - 2);
    improve(0, 2);
    assert(game.income[0] == 1);
    before = game.credits[0];
    game.count[0] = game.count[1] = 0;
    tickWave();
    assert(game.wave == 2 && game.credits[0] == before + 8);
}
static void structures(void) {
    for (int owner = 0; owner < 2; owner++) {
        newMatch(0, 0);
        int attacker = 1 - owner;
        game.credits[owner] = 99;
        improve(owner, 0);
        assert(game.fort[owner][0].level == 2);
        for (int tier = 0; tier < 3; tier++) {
            game.count[owner] = 0;
            game.count[attacker] = 2;
            Vehicle *v = &game.field[attacker][0];
            v->position = building(owner, tier);
            v->hp = 10;
            v->cooldown = 0;
            v->kind = 2;
            /* A distant survivor keeps the wave open for accounting checks. */
            game.field[attacker][1].position = building(attacker, 2);
            game.field[attacker][1].hp = 10;
            int before = game.credits[attacker];
            if (tier < 2)
                game.fort[owner][tier].hp = 1;
            else
                game.base[owner] = 1;
            game.fighting = 1;
            battle();
            if (tier < 2) {
                assert(game.fort[owner][tier].hp <= 0 && game.base[owner] == 24);
                assert(game.credits[attacker] ==
                       before + 2 * (tier + 1) + 2 * game.fort[owner][tier].level);
            } else
                assert(game.base[owner] <= 0 && !game.fighting);
        }
    }
}
static unsigned rng = 1;
static unsigned pick(unsigned n) {
    rng = rng * 1664525u + 1013904223u;
    return (rng >> 8) % n;
}
static void skirmish(int a, int b, int *score) {
    newMatch(a, b);
    for (int s = 0; s < 2; s++) {
        game.slots[s] = 0;
        game.credits[s] = 24;
        for (int i = 0; i < 120; i++) {
            int c = pick(COLUMNS), r = pick(ROWS), k = pick(3);
            buy(s, c, r, k);
        }
    }
    Match start = game;
    game.fighting = 1;
    for (int i = 0; i < 220; i++)
        battle();
    Match snapshot = game;
    for (int i = 0; i < 60; i++)
        battle();
    Match expected = game;
    game = snapshot;
    for (int i = 0; i < 60; i++)
        battle();
    assert(!memcmp(&game, &expected, sizeof(game)));
    game = start;
    tickWave();
    int damage[2];
    for (int s = 0; s < 2; s++) {
        damage[s] = start.base[s] - game.base[s];
        for (int t = 0; t < 2; t++)
            damage[s] += start.fort[s][t].hp - game.fort[s][t].hp;
    }
    score[damage[0] == damage[1] ? 2 : damage[0] > damage[1] ? 1 : 0]++;
}
int main(void) {
    economy();
    structures();
    for (int a = 0; a < 3; a++)
        for (int b = a + 1; b < 3; b++) {
            int score[3] = {0};
            for (int i = 0; i < 60; i++)
                skirmish(a, b, score);
            printf("%s / %s: %d / %d / %d tied waves\n", factions[a], factions[b], score[0],
                   score[1], score[2]);
        }
    puts("Economy, defense bounties, HQ outcomes and deterministic combat passed.");
    return 0;
}
