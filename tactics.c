#include "tactics.h"

struct TacState tac;
/* Recovery, escort and suppression routes for each faction. */
static const Point route[3][3][3] = {
    {{{270,20},{590,60},{810,35}}, {{310,60},{610,20},{820,55}}, {{260,65},{620,35},{810,20}}},
    {{{300,62},{620,18},{820,55}}, {{260,18},{600,60},{800,25}}, {{310,35},{650,65},{840,40}}},
    {{{250,40},{570,18},{800,65}}, {{290,65},{630,35},{820,20}}, {{280,20},{600,60},{830,45}}}
};
static const unsigned char squad[3][3][3] = {
    {{1,2,4}, {2,4,1}, {4,1,2}},
    {{4,1,2}, {1,2,4}, {2,4,1}},
    {{4,1,3}, {1,4,3}, {4,3,1}}
};

static int absval(int n) { return n < 0 ? -n : n; }
static int distance(Point a, Point b) {
    int u = a.u - b.u, v = a.v - b.v;
    return u * u + v * v;
}
/* Escort cargo plating also reinforces the rest of its escort squad. */
static int tacHull(int side, int index) {
    Vehicle *v = &game.field[side][index];
    int hull = fleetRatings(side, v->kind, v->variant).hull;
    if (!side && tac.chapter == 1) hull += index == 2 ? 8 : 3;
    return hull;
}
static int direction(int u, int v) {
    if (absval(u) > 2 * absval(v)) return u > 0 ? 0 : 4;
    if (absval(v) > 2 * absval(u)) return v > 0 ? 2 : 6;
    return u >= 0 ? (v >= 0 ? 1 : 7) : (v >= 0 ? 3 : 5);
}
static void move(Vehicle *v, int du, int dv) {
    if (du || dv) v->facing = direction(du, dv);
    v->position.u += (du > 0) - (du < 0);
    v->position.v += (dv > 0) - (dv < 0);
    if (v->position.u < 0) v->position.u = 0;
    if (v->position.u >= TAC_LENGTH) v->position.u = TAC_LENGTH - 1;
    if (v->position.v < 0) v->position.v = 0;
    if (v->position.v >= WIDTH) v->position.v = WIDTH - 1;
}
static void publish(void) {
    if (tac.stage < 2) tac.site = route[game.race[0]][tac.chapter][tac.stage];
    else { tac.site.u = 950; tac.site.v = 40; }
}
void tacStart(int race, int chapter) {
    struct TacState initial = {0};
    tac = initial;
    tac.chapter = chapter;
    operation(race, (race + chapter) % 3, (race + 1 + chapter % 2) % 3, -2, KINDS, 0);
    game.count[0] = TAC_ALLIES;
    game.count[1] = TAC_ENEMIES;
    game.fighting = 1;
    for (int s = 0; s < 2; s++) {
        for (int i = 0; i < MAX_UNITS; i++) pursuing[s][i] = 0;
        for (int i = 0; i < game.count[s]; i++) {
            Vehicle v = {0};
            v.kind = s ? ((i + chapter) % 2) : squad[race][chapter][i];
            if (s) {
                Point p = route[race][chapter][i / 2];
                v.position.u = p.u + (chapter == 2 && i < 4 && !(i & 1) ? 0 : 25 + (i % 2) * 24);
                v.position.v = p.v + (chapter == 2 && i < 4 && !(i & 1) ? 0 : (i % 2 ? 12 : -12));
                if (v.position.v < 0) v.position.v = 0;
                if (v.position.v >= WIDTH) v.position.v = WIDTH - 1;
                v.facing = 4;
                v.cooldown = 30 + (i % 2) * 20;
            } else {
                v.position.u = 35 - i * 8;
                v.position.v = 40 + (i - 1) * 10;
            }
            game.field[s][i] = v;
            game.field[s][i].hp = tacHull(s, i);
            if (s && chapter == 2 && i < 4 && !(i & 1)) game.field[s][i].hp += 8;
            if (!s && chapter == 1 && i == 2 && race == 1)
                game.field[s][i].shield = 6;
            game.field[s][i].aim = v.position;
        }
    }
    publish();
}
int tacStep(int du, int dv, int switchLead, int burst) {
    int damage[2][TAC_ENEMIES] = {{0}};
    int lead, alive = 0;
    if (game.result || !game.fighting) { publish(); return game.result; }
    /* Expedition fields are bounded independently of the normal-match roster. */
    if (game.count[0] < 1 || game.count[0] > TAC_ALLIES ||
        game.count[1] < 0 || game.count[1] > TAC_ENEMIES ||
        tac.lead < 0 || tac.lead >= game.count[0] ||
        (tac.chapter == 1 && game.count[0] != TAC_ALLIES)) {
        game.result = -1;
        game.fighting = 0;
        publish();
        return -1;
    }
    game.tick++;
    lead = tac.lead;
    if (switchLead || game.field[0][lead].hp <= 0) {
        for (int n = 1; n <= game.count[0]; n++) {
            int i = (lead + n) % game.count[0];
            if (game.field[0][i].hp > 0) { lead = i; break; }
        }
    }
    tac.lead = lead;
    if (tac.pulse > 0) tac.pulse--;
    if (burst && !tac.pulse && game.field[0][lead].hp > 0) {
        Point p = game.field[0][lead].position;
        tac.pulse = 240;
        if (game.race[0] == 2) {
            for (int i = 0; i < game.count[1]; i++)
                if (game.field[1][i].hp > 0 && distance(p, game.field[1][i].position) <= 55 * 55)
                    damage[1][i] += 4;
        } else {
            for (int i = 0; i < game.count[0]; i++) {
                Vehicle *v = &game.field[0][i];
                if (v->hp <= 0 || distance(p, v->position) > 55 * 55) continue;
                if (game.race[0] == 0) {
                    int maxhp = tacHull(0, i);
                    v->hp += 3;
                    if (v->hp > maxhp) v->hp = maxhp;
                } else {
                    v->shield += 4;
                    if (v->shield > 8) v->shield = 8;
                }
            }
        }
    }
    /* All targeting and attacks use the pre-movement, pre-damage positions. */
    for (int s = 0; s < 2; s++) for (int i = 0; i < game.count[s]; i++) {
        Vehicle *v = &game.field[s][i];
        int target = -1, best = 0;
        pursuing[s][i] = 0;
        if (v->flash > 0) v->flash--;
        if (v->hp <= 0) continue;
        if (v->cooldown > 0) v->cooldown--;
        for (int j = 0; j < game.count[1-s]; j++) {
            Vehicle *enemy = &game.field[1-s][j];
            int d;
            if (enemy->hp <= 0) continue;
            d = distance(v->position, enemy->position);
            if (target < 0 || d < best) { target = j; best = d; }
        }
        if (target >= 0) {
            Ratings r = fleetRatings(s, v->kind, v->variant);
            if (best <= r.reach * r.reach && !v->cooldown) {
                Vehicle *enemy = &game.field[1-s][target];
                v->aim = enemy->position;
                v->flash = 6;
                v->volleys++;
                v->cooldown = r.cycle * (s ? 5 : 1);
                damage[1-s][target] += r.shot;
            }
        }
    }
    /* A nearby living escort lets a support craft tend the formation, including
       itself. Isolated support cannot out-heal an undefended attack forever. */
    if (!(game.tick % 60)) for (int i = 0; i < game.count[0]; i++) {
        Vehicle *support = &game.field[0][i];
        int accompanied = 0;
        if (support->hp <= 0 || support->kind != 3) continue;
        for (int j = 0; j < game.count[0]; j++)
            if (j != i && game.field[0][j].hp > 0 &&
                distance(support->position, game.field[0][j].position) <= 32 * 32)
                accompanied = 1;
        if (!accompanied) continue;
        for (int j = 0; j < game.count[0]; j++) {
            Vehicle *ally = &game.field[0][j];
            if (ally->hp > 0 && ally->hp < tacHull(0, j) &&
                distance(support->position, ally->position) <= 32 * 32)
                ally->hp++;
        }
    }
    for (int s = 0; s < 2; s++) for (int i = 0; i < game.count[s]; i++) {
        Vehicle *v = &game.field[s][i];
        int hit, absorbed;
        if (v->hp <= 0) continue;
        hit = damage[s][i];
        if (s == 1 && tac.chapter == 2 && i == 2 && tac.stage == 0) hit = 0;
        absorbed = v->shield < hit ? v->shield : hit;
        v->shield -= absorbed;
        v->hp -= hit - absorbed;
    }
    for (int i = 0; i < game.count[0]; i++) if (game.field[0][i].hp > 0) alive++;
    if (!alive || (tac.chapter == 1 && game.field[0][2].hp <= 0)) {
        game.result = -1; game.fighting = 0; publish(); return -1;
    }
    if (game.field[0][lead].hp <= 0) {
        for (lead = 0; lead < game.count[0] && game.field[0][lead].hp <= 0; lead++);
        tac.lead = lead;
    }
    for (int s = 0; s < 2; s++) for (int i = 0; i < game.count[s]; i++) {
        Vehicle *v = &game.field[s][i], *leader = &game.field[0][lead];
        Point before = v->position;
        if (v->hp <= 0) continue;
        if (!s && i == lead) {
            if (tac.chapter != 1 || i != 2 || !(game.tick & 1)) move(v, du, dv);
            pursuing[s][i] = v->position.u != before.u || v->position.v != before.v;
        } else if (!s && (tac.chapter != 1 || i != 2 || !(game.tick & 1))) {
            int rear = tac.chapter == 1 && lead != 2 ? i == 2 : (i < lead ? i : i - 1) == 0;
            Point goal = leader->position;
            int stepU, stepV;
            goal.u += rear ? -12 : 4;
            goal.v += rear ? 8 : -12;
            if (goal.u < 0) goal.u = 0;
            if (goal.u >= TAC_LENGTH) goal.u = TAC_LENGTH - 1;
            if (goal.v < 0) goal.v = 0;
            if (goal.v >= WIDTH) goal.v = WIDTH - 1;
            stepU = goal.u - v->position.u;
            stepV = goal.v - v->position.v;
            if (absval(stepU) > 1 || absval(stepV) > 1) {
                pursuing[s][i] = 1;
                move(v, stepU, stepV);
            }
        } else if (s && !(tac.chapter == 2 && i < 4 && !(i & 1)) &&
                   !(game.tick & 1) && distance(v->position, leader->position) < 110 * 110) {
            int target = -1, best = 0;
            for (int j = 0; j < game.count[0]; j++) if (game.field[0][j].hp > 0) {
                int d = distance(v->position, game.field[0][j].position);
                if (target < 0 || d < best) { target = j; best = d; }
            }
            if (target >= 0) {
                Ratings r = fleetRatings(s, v->kind, v->variant);
                if (best > r.reach * r.reach) {
                    Point p = game.field[0][target].position;
                    pursuing[s][i] = 1;
                    move(v, p.u - v->position.u, p.v - v->position.v);
                }
            }
        }
        if (v->position.u == before.u && v->position.v == before.v && v->flash == 6) {
            int aimU = v->aim.u - before.u, aimV = v->aim.v - before.v;
            if (aimU || aimV) v->facing = direction(aimU, aimV);
        }
    }
    if (tac.stage < 2) {
        if (tac.chapter == 2) {
            Vehicle *emitter = &game.field[1][tac.stage * 2];
            int maxhp = fleetRatings(1, emitter->kind, emitter->variant).hull + 8;
            if (emitter->hp <= 0) { tac.stage++; tac.charge = 0; }
            else tac.charge = 100 * (maxhp - emitter->hp) / maxhp;
        } else {
            Point p = route[game.race[0]][tac.chapter][tac.stage];
            int subject = tac.chapter == 1 ? 2 : lead;
            if (distance(game.field[0][subject].position, p) <= 20 * 20 &&
                ++tac.charge >= 100) { tac.stage++; tac.charge = 0; }
        }
    } else if (game.field[0][tac.chapter == 1 ? 2 : lead].position.u > 930) {
        game.result = 1;
        game.fighting = 0;
    }
    publish();
    return game.result;
}
